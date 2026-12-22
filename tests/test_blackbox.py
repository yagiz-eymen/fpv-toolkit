"""Unit tests for Explainable Blackbox & O4 Lite Jello Tuner."""

import math
import tempfile
import unittest
from pathlib import Path

from fpv_toolkit.blackbox import (
    analyze_blackbox_log,
    build_tuning_report,
    compute_psd,
    generate_synthetic_blackbox_csv,
    parse_blackbox_file,
    parse_blackbox_text,
)
from fpv_toolkit.blackbox.tuner import GUARDRAILS


class TestBlackboxTuner(unittest.TestCase):
    def test_fft_identifies_pure_tone_frequency(self) -> None:
        fs = 2000.0
        n = 2048
        sig = [20.0 * math.sin(2.0 * math.pi * 200.0 * (i / fs)) for i in range(n)]
        psd = compute_psd(sig, fs, nfft=512)
        peak_idx = max(range(len(psd.magnitudes)), key=lambda idx: psd.magnitudes[idx])
        self.assertAlmostEqual(psd.freqs_hz[peak_idx], 200.0, delta=6.0)

    def test_o4_lite_jello_detection_and_guardrails(self) -> None:
        csv_text = generate_synthetic_blackbox_csv(profile="o4_jello", duration_s=1.5)
        log = parse_blackbox_text(csv_text)
        analysis = analyze_blackbox_log(log)
        self.assertEqual(analysis.o4_jello_level, "HIGH")
        self.assertGreaterEqual(analysis.o4_jello_peak_hz, 165.0)
        self.assertLessEqual(analysis.o4_jello_peak_hz, 210.0)

        report = build_tuning_report(analysis)
        self.assertIn("dyn_notch_min_hz", report.cli_params)
        self.assertIn("simplified_tuning apply", report.safe_cli_diff)
        for key, (lo, hi) in GUARDRAILS.items():
            val = int(report.cli_params[key])
            self.assertGreaterEqual(val, lo)
            self.assertLessEqual(val, hi)

    def test_propwash_dterm_hot_and_bounceback_profiles(self) -> None:
        prop_analysis = analyze_blackbox_log(
            parse_blackbox_text(generate_synthetic_blackbox_csv(profile="propwash", duration_s=1.5))
        )
        self.assertIn(prop_analysis.propwash_level, ("MODERATE", "HIGH"))

        d_analysis = analyze_blackbox_log(
            parse_blackbox_text(generate_synthetic_blackbox_csv(profile="dterm_hot", duration_s=1.5))
        )
        self.assertEqual(d_analysis.dterm_heat_risk, "HIGH")

        bb_analysis = analyze_blackbox_log(
            parse_blackbox_text(generate_synthetic_blackbox_csv(profile="bounceback", duration_s=1.5))
        )
        self.assertIn(bb_analysis.bounceback_level, ("MODERATE", "HIGH"))

    def test_bbl_header_parsing_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bbl_path = Path(tmp) / "LOG00001.BBL"
            bbl_path.write_bytes(
                b"H Product:Blackbox flight data recorder by Nicholas Sherlock\n"
                b"H Firmware revision:Betaflight 4.5.1\n"
                b"H looptime:125\n"
                b"H P interval:1/2\n"
                b"\x00\xff\xaa\x55"
            )
            log = parse_blackbox_file(bbl_path)
            self.assertEqual(log.source_format, "bbl_header")
            self.assertEqual(log.headers["Firmware revision"], "Betaflight 4.5.1")
            self.assertGreater(log.sample_rate_hz, 0)


if __name__ == "__main__":
    unittest.main()
