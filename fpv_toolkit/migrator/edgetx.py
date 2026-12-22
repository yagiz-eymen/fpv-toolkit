"""EdgeTX SD card scanner (MODELS/*.yml, RADIO/radio.yml) and timestamped ZIP backup."""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _coerce_scalar(raw: str) -> Any:
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    try:
        return int(val)
    except ValueError:
        pass
    try:
        return float(val)
    except ValueError:
        pass
    return val


def parse_edgetx_yaml(text: str) -> dict[str, Any]:
    """Lightweight pure-Python parser for EdgeTX YAML files (`MODELS/*.yml`, `RADIO/radio.yml`)."""
    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]

    raw_lines = text.splitlines()
    for idx, raw_line in enumerate(raw_lines):
        # Strip full-line comments
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if stripped.startswith("- "):
            item_str = stripped[2:].strip()
            if not isinstance(parent, list):
                continue
            if ":" in item_str and not item_str.startswith('"'):
                k, v = item_str.split(":", 1)
                entry: dict[str, Any] = {k.strip(): _coerce_scalar(v)}
                parent.append(entry)
                stack.append((indent + 2, entry))
            else:
                parent.append(_coerce_scalar(item_str))
            continue

        if ":" not in stripped:
            continue

        key, rest = stripped.split(":", 1)
        key = key.strip().strip('"').strip("'")
        rest = rest.strip()

        if rest == "":
            # Peek next non-empty line to decide list vs dict
            next_is_list = False
            for nxt in raw_lines[idx + 1 :]:
                ns = nxt.strip()
                if not ns or ns.startswith("#"):
                    continue
                next_is_list = ns.startswith("- ")
                break
            container: Any = [] if next_is_list else {}
            if isinstance(parent, dict):
                parent[key] = container
                stack.append((indent, container))
        else:
            if isinstance(parent, dict):
                parent[key] = _coerce_scalar(rest)

    return root


@dataclass
class EdgeTXModel:
    """Parsed EdgeTX model summary."""

    filename: str
    name: str
    model_id: int | None
    internal_module_type: str
    external_module_type: str
    telemetry_enabled: bool
    tlm_ratio: str
    channel_order: str
    has_arm_mix: bool
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class EdgeTXScanResult:
    """Full scan result for an EdgeTX SD card root."""

    sd_root: str
    radio_channel_order: str
    radio_stick_mode: str
    models: list[EdgeTXModel]
    lua_files: list[str]
    warnings: list[str] = field(default_factory=list)


def _extract_module_info(data: dict[str, Any], key: str) -> tuple[str, int | None, str]:
    mod = data.get(key)
    if not isinstance(mod, dict):
        return ("NONE", None, "")
    mtype = str(mod.get("type") or mod.get("subType") or "NONE")
    mid_raw = mod.get("modelId", data.get("header", {}).get("modelId") if isinstance(data.get("header"), dict) else None)
    mid: int | None = None
    if isinstance(mid_raw, int):
        mid = mid_raw
    elif isinstance(mid_raw, str) and mid_raw.isdigit():
        mid = int(mid_raw)
    tlm = str(mod.get("tlmRatio") or mod.get("tlm_ratio") or "")
    return (mtype, mid, tlm)


def scan_edgetx_sd(sd_root: str | Path) -> EdgeTXScanResult:
    """Scan an EdgeTX SD card directory for models, radio config, and ELRS Lua scripts."""
    root = Path(sd_root)
    if not root.exists():
        raise FileNotFoundError(f"EdgeTX SD kart dizini bulunamadı: {root}")

    warnings: list[str] = []
    radio_order = "AETR"
    stick_mode = "2"

    radio_yml = root / "RADIO" / "radio.yml"
    if radio_yml.exists():
        rdata = parse_edgetx_yaml(radio_yml.read_text(encoding="utf-8", errors="replace"))
        order_raw = rdata.get("templateSetup") or rdata.get("defaultChannelOrder") or rdata.get("channelOrder")
        if isinstance(order_raw, str) and order_raw.strip():
            radio_order = order_raw.strip().upper()
        elif isinstance(order_raw, int):
            order_map = {0: "AETR", 1: "AERT", 2: "ARET", 3: "ARTE", 4: "ATRE", 5: "ATER", 6: "TAER"}
            radio_order = order_map.get(order_raw, "AETR")
        if "stickMode" in rdata:
            stick_mode = str(rdata["stickMode"])
    else:
        warnings.append("RADIO/radio.yml bulunamadı; varsayılan AETR kanal sırası varsayıldı.")

    models_dir = root / "MODELS"
    models: list[EdgeTXModel] = []
    if models_dir.exists():
        for yml_path in sorted(models_dir.glob("*.yml")):
            if yml_path.name.lower() == "models.yml":
                continue
            data = parse_edgetx_yaml(yml_path.read_text(encoding="utf-8", errors="replace"))
            header = data.get("header") if isinstance(data.get("header"), dict) else {}
            name = str(header.get("name") or data.get("name") or yml_path.stem)

            int_type, int_id, int_tlm = _extract_module_info(data, "internalModule")
            ext_type, ext_id, ext_tlm = _extract_module_info(data, "externalModule")

            # Also check nested moduleData (EdgeTX 2.9+/2.10+ format)
            mod_data = data.get("moduleData")
            if isinstance(mod_data, dict):
                if "0" in mod_data and isinstance(mod_data["0"], dict):
                    m0 = mod_data["0"]
                    int_type = str(m0.get("type", int_type))
                    int_id = m0.get("modelId", int_id)
                if "1" in mod_data and isinstance(mod_data["1"], dict):
                    m1 = mod_data["1"]
                    ext_type = str(m1.get("type", ext_type))
                    ext_id = m1.get("modelId", ext_id)

            model_id = ext_id if ext_id is not None else int_id
            if model_id is None and isinstance(header.get("modelId"), int):
                model_id = header["modelId"]

            tlm_ratio = str(data.get("tlm_ratio") or ext_tlm or int_tlm or "")
            telem_enabled = bool(
                data.get("telemetrySensors")
                or str(data.get("telemetryProtocol", "")).upper() not in ("", "NONE", "OFF")
                or (tlm_ratio and tlm_ratio.upper() != "OFF")
            )
            ch_order = str(data.get("channelOrder") or radio_order).upper()

            mixes = data.get("mixData")
            has_arm = False
            if isinstance(mixes, list):
                for mx in mixes:
                    if isinstance(mx, dict) and int(mx.get("destCh", -1) or -1) >= 4:
                        has_arm = True
                        break
            elif "arm" in yml_path.read_text(encoding="utf-8", errors="replace").lower():
                has_arm = True

            models.append(
                EdgeTXModel(
                    filename=yml_path.name,
                    name=name,
                    model_id=model_id,
                    internal_module_type=int_type,
                    external_module_type=ext_type,
                    telemetry_enabled=telem_enabled,
                    tlm_ratio=tlm_ratio or "UNSPECIFIED",
                    channel_order=ch_order,
                    has_arm_mix=has_arm,
                    raw_data=data,
                )
            )
    else:
        warnings.append("MODELS/ klasörü bulunamadı.")

    scripts_dir = root / "SCRIPTS" / "TOOLS"
    lua_files = (
        sorted(p.name for p in scripts_dir.glob("*.lua"))
        if scripts_dir.exists()
        else []
    )

    return EdgeTXScanResult(
        sd_root=str(root),
        radio_channel_order=radio_order,
        radio_stick_mode=stick_mode,
        models=models,
        lua_files=lua_files,
        warnings=warnings,
    )


def backup_edgetx_sd(sd_root: str | Path, output_zip: str | Path | None = None) -> Path:
    """Create a timestamped `.zip` backup of MODELS/, RADIO/, and SCRIPTS/TOOLS/."""
    root = Path(sd_root)
    if not root.exists():
        raise FileNotFoundError(f"EdgeTX SD kart dizini bulunamadı: {root}")

    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    dest = Path(output_zip) if output_zip else root.parent / f"edgetx-backup-{ts}.zip"
    dest.parent.mkdir(parents=True, exist_ok=True)

    backed_up_files: list[str] = []
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for folder_name in ("MODELS", "RADIO", "SCRIPTS/TOOLS"):
            folder = root / folder_name
            if not folder.exists():
                continue
            for file_path in sorted(folder.rglob("*")):
                if file_path.is_file():
                    rel = file_path.relative_to(root).as_posix()
                    zf.write(file_path, arcname=rel)
                    backed_up_files.append(rel)
        manifest = {
            "created_utc": ts,
            "sd_root": str(root),
            "file_count": len(backed_up_files),
            "files": backed_up_files,
        }
        zf.writestr("fpv-toolkit-backup-manifest.json", json.dumps(manifest, indent=2))

    return dest
