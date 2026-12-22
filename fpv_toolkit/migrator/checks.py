"""EdgeTX + ELRS model_id collision, BNF telemetry (tlm_ratio), and channel order audit."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from .edgetx import EdgeTXScanResult, scan_edgetx_sd


@dataclass
class MigrationIssue:
    """Diagnostic finding during EdgeTX / ELRS 4 pre-migration audit."""

    id: str
    severity: str  # CRITICAL | WARNING | INFO
    model_name: str
    title_tr: str
    title_en: str
    detail_tr: str
    detail_en: str
    fix_tr: str
    fix_en: str


@dataclass
class MigrationReport:
    """Structured audit report for an EdgeTX SD card."""

    scan: EdgeTXScanResult
    issues: list[MigrationIssue] = field(default_factory=list)
    model_id_map: dict[int, list[str]] = field(default_factory=dict)

    @property
    def safe_to_migrate(self) -> bool:
        return not any(i.severity == "CRITICAL" for i in self.issues)


def audit_edgetx_sd(sd_root: str | Path) -> MigrationReport:
    """Audit EdgeTX SD card models for model_id collisions, tlm_ratio, and channel order."""
    scan = scan_edgetx_sd(sd_root)
    issues: list[MigrationIssue] = []
    id_buckets: dict[int, list[str]] = defaultdict(list)

    for model in scan.models:
        if model.model_id is not None:
            id_buckets[model.model_id].append(model.name)
        else:
            issues.append(
                MigrationIssue(
                    id="EDGETX-MISSING-MODEL-ID",
                    severity="WARNING",
                    model_name=model.name,
                    title_tr="Model ID Tanımsız",
                    title_en="Missing Model ID",
                    detail_tr=f"`{model.filename}` içinde `modelId` bulunamadı; ELRS Model Match devre dışı olabilir.",
                    detail_en=f"`modelId` not found in `{model.filename}`; ELRS Model Match may be disabled.",
                    fix_tr="EdgeTX Model Setup -> Internal/External RF -> Receiver ID değerini benzersiz bir sayı (1..63) yapın.",
                    fix_en="Set a unique Receiver ID (1..63) in EdgeTX Model Setup -> RF module.",
                )
            )

        # BNF telemetry & tlm_ratio check
        if model.tlm_ratio.upper() == "OFF" or not model.telemetry_enabled:
            issues.append(
                MigrationIssue(
                    id="ELRS-BNF-TELEMETRY-OFF",
                    severity="WARNING",
                    model_name=model.name,
                    title_tr="BNF Telemetri Eksik / `tlm_ratio = OFF` Riski",
                    title_en="Missing BNF Telemetry / `tlm_ratio = OFF` Risk",
                    detail_tr=(
                        f"`{model.name}` modelinde `tlm_ratio={model.tlm_ratio}` veya telemetri sensörü görünmüyor. "
                        "Meteor75 II gibi BNF whoop'larda telemetri kaybının en sık nedeni budur."
                    ),
                    detail_en=(
                        f"`{model.name}` has `tlm_ratio={model.tlm_ratio}` or no telemetry sensors. "
                        "Common cause of missing telemetry on BNF quads (e.g. Meteor75 II)."
                    ),
                    fix_tr="ELRS Lua script içinde `Telem Ratio` değerini `Std` veya `1:16` yapın, Betaflight'ta `feature TELEMETRY` açın.",
                    fix_en="Set `Telem Ratio` to `Std` or `1:16` in ELRS Lua, and enable `feature TELEMETRY` in Betaflight.",
                )
            )

        # Channel order check
        if model.channel_order != "AETR":
            issues.append(
                MigrationIssue(
                    id="EDGETX-CHANNEL-ORDER",
                    severity="WARNING",
                    model_name=model.name,
                    title_tr=f"Kanal Sırası AETR Değil ({model.channel_order})",
                    title_en=f"Non-AETR Channel Order ({model.channel_order})",
                    detail_tr=(
                        f"`{model.name}` kanal sırası `{model.channel_order}`. Betaflight varsayılanı `AETR1234`tür; "
                        "uyumsuzluk kumanda çubuklarının yanlış ekseni sürmesine yol açar."
                    ),
                    detail_en=(
                        f"`{model.name}` uses `{model.channel_order}`. Betaflight expects `AETR1234` by default."
                    ),
                    fix_tr="EdgeTX'te AETR seçin veya Betaflight CLI'da `map TAER1234` ile eşleştirin.",
                    fix_en="Switch EdgeTX default channel order to AETR or align Betaflight `map`.",
                )
            )

        if not model.has_arm_mix:
            issues.append(
                MigrationIssue(
                    id="EDGETX-NO-AUX-ARM",
                    severity="INFO",
                    model_name=model.name,
                    title_tr="CH5+ Arming Mikseri Doğrulanamadı",
                    title_en="No CH5+ Arm Switch Mix Detected",
                    detail_tr=f"`{model.name}` içinde CH5 (Aux1) veya üzeri bir mikser bulunamadı; ELRS CH5 her zaman Arm için önerilir.",
                    detail_en=f"No CH5+ mixer detected in `{model.name}`; ELRS requires CH5 for arming state.",
                    fix_tr="EdgeTX Mixes sekmesinde CH5'i Arm switch'inize (SA/SF) atayın.",
                    fix_en="Assign your Arm switch (SA/SF) to CH5 in EdgeTX Mixes.",
                )
            )

    # Check model_id collisions across all models
    for mid, names in sorted(id_buckets.items()):
        if len(names) > 1:
            issues.append(
                MigrationIssue(
                    id="ELRS-MODEL-ID-COLLISION",
                    severity="CRITICAL",
                    model_name=", ".join(names),
                    title_tr=f"KRİTİK: `model_id = {mid}` Çakışması ({len(names)} model)",
                    title_en=f"CRITICAL: `model_id = {mid}` Collision ({len(names)} models)",
                    detail_tr=(
                        f"Şu modeller aynı `model_id={mid}` kullanıyor: {', '.join(names)}. "
                        "ELRS 4 geçişinde Model Match aktifken yanlış model seçimi veya bind/kanal kilitlenmesi yaşanır."
                    ),
                    detail_en=(
                        f"Multiple models share `model_id={mid}`: {', '.join(names)}. "
                        "This causes Model Match mismatches and lost-model behavior during ELRS 4 migration."
                    ),
                    fix_tr="Her modele EdgeTX RF ayarından benzersiz bir Receiver/Model ID (1, 2, 3...) atayın.",
                    fix_en="Assign a unique Receiver/Model ID to each model in EdgeTX Model Setup.",
                )
            )

    return MigrationReport(
        scan=scan,
        issues=issues,
        model_id_map=dict(id_buckets),
    )
