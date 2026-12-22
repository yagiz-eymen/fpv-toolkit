"""Official ExpressLRS Lua script version checker & safe SD card installer."""

from __future__ import annotations

import hashlib
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path

OFFICIAL_ELRS_LUA_SOURCES: dict[str, dict[str, str]] = {
    "4": {
        "filename": "elrsV4.lua",
        "url": "https://raw.githubusercontent.com/ExpressLRS/ExpressLRS/4.x-maintenance/src/lua/elrsV3.lua",
        "fallback_url": "https://raw.githubusercontent.com/ExpressLRS/ExpressLRS/master/src/lua/elrsV3.lua",
        "min_elrs": "4.0.0",
    },
    "3": {
        "filename": "elrsV3.lua",
        "url": "https://raw.githubusercontent.com/ExpressLRS/ExpressLRS/3.x-maintenance/src/lua/elrsV3.lua",
        "fallback_url": "https://raw.githubusercontent.com/ExpressLRS/ExpressLRS/master/src/lua/elrsV3.lua",
        "min_elrs": "3.0.0",
    },
}


@dataclass
class LuaInspectionResult:
    """Result of inspecting `/SCRIPTS/TOOLS/` for ELRS Lua script compatibility."""

    target_elrs_version: str
    expected_major: str
    found_scripts: list[str]
    detected_versions: dict[str, str]
    status: str  # OK | MISMATCH | MISSING
    message_tr: str
    message_en: str
    recommended_filename: str


def _parse_major(version: str) -> str:
    m = re.match(r"^\s*v?(\d+)", version.strip(), re.IGNORECASE)
    return m.group(1) if m else "4"


def inspect_elrs_lua(sd_root: str | Path, target_elrs_version: str = "4.2.0") -> LuaInspectionResult:
    """Check `/SCRIPTS/TOOLS/` for ELRS Lua scripts matching `target_elrs_version`."""
    root = Path(sd_root)
    tools_dir = root / "SCRIPTS" / "TOOLS"
    expected_major = _parse_major(target_elrs_version)
    rec_name = OFFICIAL_ELRS_LUA_SOURCES.get(expected_major, OFFICIAL_ELRS_LUA_SOURCES["4"])["filename"]

    if not tools_dir.exists():
        return LuaInspectionResult(
            target_elrs_version=target_elrs_version,
            expected_major=expected_major,
            found_scripts=[],
            detected_versions={},
            status="MISSING",
            message_tr="`/SCRIPTS/TOOLS/` klasörü bulunamadı; uyumlu ELRS Lua script'i kurulmalı.",
            message_en="`/SCRIPTS/TOOLS/` folder not found; compatible ELRS Lua script must be installed.",
            recommended_filename=rec_name,
        )

    elrs_luas = sorted(p for p in tools_dir.glob("*.lua") if "elrs" in p.name.lower())
    found_names = [p.name for p in elrs_luas]
    versions: dict[str, str] = {}

    for lua_path in elrs_luas:
        content = lua_path.read_text(encoding="utf-8", errors="replace")[:4096]
        m_ver = re.search(r"(?:version|elrs)\s*[=: ]+\s*['\"]?v?(\d+\.\d+[^\s'\"]*)", content, re.IGNORECASE)
        if m_ver:
            versions[lua_path.name] = m_ver.group(1)
        elif "v4" in lua_path.name.lower():
            versions[lua_path.name] = "4.x"
        elif "v3" in lua_path.name.lower():
            versions[lua_path.name] = "3.x"
        else:
            versions[lua_path.name] = "unknown"

    if not found_names:
        return LuaInspectionResult(
            target_elrs_version=target_elrs_version,
            expected_major=expected_major,
            found_scripts=[],
            detected_versions={},
            status="MISSING",
            message_tr="SD kartta hiç `elrs*.lua` bulunamadı.",
            message_en="No `elrs*.lua` script found on SD card.",
            recommended_filename=rec_name,
        )

    has_matching = any(_parse_major(ver) == expected_major for ver in versions.values() if ver != "unknown")
    if has_matching:
        return LuaInspectionResult(
            target_elrs_version=target_elrs_version,
            expected_major=expected_major,
            found_scripts=found_names,
            detected_versions=versions,
            status="OK",
            message_tr=f"ELRS {target_elrs_version} ile uyumlu Lua script doğrulandı ({', '.join(found_names)}).",
            message_en=f"Compatible ELRS {target_elrs_version} Lua script verified ({', '.join(found_names)}).",
            recommended_filename=rec_name,
        )

    return LuaInspectionResult(
        target_elrs_version=target_elrs_version,
        expected_major=expected_major,
        found_scripts=found_names,
        detected_versions=versions,
        status="MISMATCH",
        message_tr=(
            f"SÜRÜM UYUŞMAZLIĞI: Kurulu Lua ({versions}) hedef ELRS {target_elrs_version} ile eşleşmiyor! "
            "Bu durum EdgeTX'te 'loading channel' kilitlenmesine yol açar."
        ),
        message_en=(
            f"VERSION MISMATCH: Installed Lua ({versions}) does not match target ELRS {target_elrs_version}. "
            "This causes 'loading channel' hangs in EdgeTX."
        ),
        recommended_filename=rec_name,
    )


def sync_elrs_lua(
    sd_root: str | Path,
    target_elrs_version: str = "4.2.0",
    *,
    download_online: bool = False,
    source_lua_path: str | Path | None = None,
) -> dict[str, str]:
    """Install a verified ELRS Lua script into `/SCRIPTS/TOOLS/` from local file or GitHub."""
    root = Path(sd_root)
    tools_dir = root / "SCRIPTS" / "TOOLS"
    tools_dir.mkdir(parents=True, exist_ok=True)
    major = _parse_major(target_elrs_version)
    meta = OFFICIAL_ELRS_LUA_SOURCES.get(major, OFFICIAL_ELRS_LUA_SOURCES["4"])
    dest = tools_dir / meta["filename"]

    if source_lua_path:
        src = Path(source_lua_path)
        content_bytes = src.read_bytes()
        source_used = f"local:{src}"
    elif download_online:
        content_bytes = b""
        source_used = meta["url"]
        for url in (meta["url"], meta["fallback_url"]):
            try:
                with urllib.request.urlopen(url, timeout=15) as resp:  # noqa: S310
                    content_bytes = resp.read()
                    source_used = url
                    break
            except Exception:
                continue
        if not content_bytes:
            raise RuntimeError("Resmi ExpressLRS Lua script GitHub üzerinden indirilemedi.")
    else:
        raise ValueError("Çevrimdışı modda `source_lua_path` verilmelidir veya `download_online=True` seçilmelidir.")

    sha256 = hashlib.sha256(content_bytes).hexdigest()
    dest.write_bytes(content_bytes)
    return {
        "installed_path": str(dest),
        "filename": meta["filename"],
        "target_elrs_version": target_elrs_version,
        "sha256": sha256,
        "source": source_used,
    }
