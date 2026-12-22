"""Unit tests for FPV Doctor & Auto-Fixer."""

import unittest

from fpv_toolkit.doctor import analyze_diff, decode_arming_flags, parse_betaflight_diff
from fpv_toolkit.doctor.windows_usb import evaluate_pnp_records

SAMPLE_DIFF_PROBLEM = """
# Betaflight / STM32F405 (S405) 2026.12.0 Dec 14 2026 / 10:00:00
# gyro_to_use = FIRST (MPU6500)
board_name SPEEDYBEEF405V4

feature -OSD
feature GPS
feature -TELEMETRY

serial 0 131072 115200 57600 0 115200
serial 2 64 115200 57600 0 115200

set serialrx_provider = CRSF
set osd_displayport_device = MAX7456
set vcd_video_system = AUTO
set osd_canvas_width = 30
set osd_canvas_height = 13
set voltage_meter_source = MSP
set vbat_scale = 25
set vtx_pit_mode = ON
set vtx_power = 1
set vtx_low_power_disarm = OFF

# Arming disable flags: RXLOSS CLI MSP
"""


class TestDoctor(unittest.TestCase):
    def test_parse_diff_extracts_metadata_and_ports(self) -> None:
        parsed = parse_betaflight_diff(SAMPLE_DIFF_PROBLEM)
        self.assertEqual(parsed.firmware_version, "2026.12.0")
        self.assertEqual(parsed.board_name, "SPEEDYBEEF405V4")
        self.assertIn("GPS", parsed.features_enabled)
        self.assertIn("OSD", parsed.features_disabled)
        self.assertTrue(any(p.has_vtx_msp for p in parsed.serial_ports))
        self.assertEqual(parsed.arming_disable_flags_raw, "RXLOSS CLI MSP")

    def test_analyze_diff_detects_all_critical_2026_bugs(self) -> None:
        report = analyze_diff(
            SAMPLE_DIFF_PROBLEM,
            avatar_firmware="39.44.18",
            is_2s_build=True,
        )
        ids = {issue.id for issue in report.issues}
        self.assertIn("BF-2026-12-GPS-CRASH", ids)
        self.assertIn("BF-LEGACY-MPU6500", ids)
        self.assertIn("WS-AVATAR-MSP-OSD", ids)
        self.assertIn("WS-AVATAR-2S-VOLT", ids)
        self.assertIn("VTX-THERMAL-PIT-GUARD", ids)
        self.assertIn("RX-ELRS-TELEMETRY-OFF", ids)

        # Verify generated CLI patch fixes OSD, 2S voltage, and VTX thermal guard
        self.assertIn("set osd_displayport_device = MSP", report.safe_cli_patch)
        self.assertIn("set vcd_video_system = HD", report.safe_cli_patch)
        self.assertIn("set voltage_meter_source = ADC", report.safe_cli_patch)
        self.assertIn("set vtx_low_power_disarm = ON", report.safe_cli_patch)
        self.assertIn("set vtx_pit_mode = OFF", report.safe_cli_patch)
        self.assertEqual(len(report.arming_flags), 3)

    def test_decode_arming_flags_names_and_bitmask(self) -> None:
        by_name = decode_arming_flags("RXLOSS THROTTLE RPMFILTER")
        self.assertEqual([f.code for f in by_name], ["RXLOSS", "THROTTLE", "RPMFILTER"])
        # Bit 2 (RXLOSS=4) + Bit 7 (THROTTLE=128) = 132 (0x84)
        by_mask = decode_arming_flags("0x84")
        self.assertEqual({f.code for f in by_mask}, {"RXLOSS", "THROTTLE"})

    def test_windows_pnp_evaluation_flags_non_winusb_dfu(self) -> None:
        findings = evaluate_pnp_records(
            [
                {
                    "FriendlyName": "STM32 BOOTLOADER",
                    "Status": "OK",
                    "InstanceId": "USB\\VID_0483&PID_DF11\\1234",
                    "Service": "STTub30",
                },
                {
                    "FriendlyName": "STM32 Virtual COM Port",
                    "Status": "OK",
                    "InstanceId": "USB\\VID_0483&PID_5740\\5678",
                    "Service": "usbser",
                },
            ]
        )
        self.assertEqual(len(findings), 2)
        dfu = next(f for f in findings if f.pid == "DF11")
        vcp = next(f for f in findings if f.pid == "5740")
        self.assertFalse(dfu.healthy)
        self.assertTrue(vcp.healthy)


if __name__ == "__main__":
    unittest.main()
