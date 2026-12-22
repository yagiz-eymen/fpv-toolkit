"""Unit tests for ELRS 4 & EdgeTX Safe Migration Assistant."""

import tempfile
import unittest
import zipfile
from pathlib import Path

from fpv_toolkit.migrator import (
    audit_edgetx_sd,
    backup_edgetx_sd,
    check_hardware_compatibility,
    inspect_elrs_lua,
    sync_elrs_lua,
)


def _create_mock_sd(root: Path) -> None:
    (root / "MODELS").mkdir(parents=True, exist_ok=True)
    (root / "RADIO").mkdir(parents=True, exist_ok=True)
    (root / "SCRIPTS" / "TOOLS").mkdir(parents=True, exist_ok=True)

    (root / "RADIO" / "radio.yml").write_text(
        "stickMode: 2\ndefaultChannelOrder: AETR\n",
        encoding="utf-8",
    )
    (root / "MODELS" / "model1.yml").write_text(
        """
header:
  name: "Meteor75 Pro O4"
  modelId: 3
internalModule:
  type: TYPE_CROSSFIRE
  modelId: 3
  tlmRatio: OFF
channelOrder: TAER
mixData:
  - destCh: 4
    srcRaw: SA
""",
        encoding="utf-8",
    )
    (root / "MODELS" / "model2.yml").write_text(
        """
header:
  name: "Apex 5in Freestyle"
  modelId: 3
externalModule:
  type: TYPE_CROSSFIRE
  modelId: 3
  tlmRatio: 1:16
telemetryProtocol: CRSF
telemetrySensors:
  - name: RxBt
channelOrder: AETR
mixData:
  - destCh: 4
    srcRaw: SF
""",
        encoding="utf-8",
    )
    (root / "SCRIPTS" / "TOOLS" / "elrsV3.lua").write_text(
        '-- version = "3.5.2"\nlocal function init() end\n',
        encoding="utf-8",
    )


class TestMigrator(unittest.TestCase):
    def test_sd_audit_detects_model_id_collision_tlm_and_channel_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sd = Path(tmp) / "SD"
            _create_mock_sd(sd)

            report = audit_edgetx_sd(sd)
            self.assertFalse(report.safe_to_migrate)
            ids = {i.id for i in report.issues}
            self.assertIn("ELRS-MODEL-ID-COLLISION", ids)
            self.assertIn("ELRS-BNF-TELEMETRY-OFF", ids)
            self.assertIn("EDGETX-CHANNEL-ORDER", ids)
            self.assertEqual(report.model_id_map[3], ["Meteor75 Pro O4", "Apex 5in Freestyle"])

    def test_backup_creates_valid_timestamped_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sd = Path(tmp) / "SD"
            _create_mock_sd(sd)

            zip_path = backup_edgetx_sd(sd)
            self.assertTrue(zip_path.exists())
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("MODELS/model1.yml", names)
                self.assertIn("RADIO/radio.yml", names)
                self.assertIn("SCRIPTS/TOOLS/elrsV3.lua", names)
                self.assertIn("fpv-toolkit-backup-manifest.json", names)

    def test_lua_mismatch_and_offline_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sd = Path(tmp) / "SD"
            _create_mock_sd(sd)

            res_before = inspect_elrs_lua(sd, target_elrs_version="4.2.0")
            self.assertEqual(res_before.status, "MISMATCH")

            local_lua = Path(tmp) / "elrsV4_src.lua"
            local_lua.write_text('-- version = "4.2.0"\nreturn {}\n', encoding="utf-8")

            sync_info = sync_elrs_lua(sd, target_elrs_version="4.2.0", source_lua_path=local_lua)
            self.assertEqual(sync_info["filename"], "elrsV4.lua")

            res_after = inspect_elrs_lua(sd, target_elrs_version="4.2.0")
            self.assertEqual(res_after.status, "OK")

    def test_hardware_compatibility_db(self) -> None:
        spi = check_hardware_compatibility("SPI 1MB")
        self.assertTrue(any(item.elrs4_status == "INCOMPATIBLE" for item in spi))
        pocket = check_hardware_compatibility("Pocket")
        self.assertTrue(any(item.elrs4_status == "SUPPORTED" for item in pocket))
        lite = check_hardware_compatibility("LiteRadio 3 Pro")
        self.assertTrue(any(item.elrs4_status == "CAUTION" for item in lite))


if __name__ == "__main__":
    unittest.main()
