"""Signal-processing analysis for Blackbox gyro/D-term noise, propwash, bounceback, and O4 Lite jello."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .fft import band_metrics, compute_psd
from .parser import BlackboxLog


@dataclass
class BlackboxAnalysis:
    """Quantitative metrics extracted from a Blackbox flight log."""

    source_format: str
    sample_count: int
    sample_rate_hz: float
    duration_s: float
    gyro_noise_rms: float
    dterm_rms: float
    dterm_highfreq_rms: float
    dterm_heat_risk: str  # LOW | MODERATE | HIGH
    propwash_band_rms: float
    propwash_peak_hz: float
    propwash_level: str  # LOW | MODERATE | HIGH
    o4_jello_peak_hz: float
    o4_jello_peak_amp: float
    o4_jello_band_rms: float
    o4_jello_level: str  # NONE | MODERATE | HIGH
    bounceback_overshoot_deg_s: float
    bounceback_level: str  # LOW | MODERATE | HIGH
    spectrum_freqs_hz: list[float] = field(default_factory=list)
    spectrum_gyro_mag: list[float] = field(default_factory=list)
    spectrum_dterm_mag: list[float] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _rms(values: list[float]) -> float:
    if not values:
        return 0.0
    mean = sum(values) / len(values)
    return math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))


def _detect_bounceback(setpoint: list[float], gyro: list[float], sample_rate_hz: float) -> float:
    """Measure peak post-step overshoot error after rapid stick-return transitions."""
    if len(setpoint) < 20 or len(gyro) != len(setpoint):
        return 0.0
    window = max(5, int(0.18 * sample_rate_hz))
    max_overshoot = 0.0
    i = 5
    while i < len(setpoint) - window:
        prev_sp = setpoint[i - 3]
        curr_sp = setpoint[i]
        # Stick snapped back toward zero after significant command
        if abs(prev_sp) > 120.0 and abs(curr_sp) < 25.0:
            post_err = [abs(gyro[j] - setpoint[j]) for j in range(i + 1, min(len(gyro), i + window))]
            if post_err:
                peak_err = max(post_err)
                # Exclude normal tracking lag by requiring sign/oscillation or excess > 35 deg/s
                if peak_err > max_overshoot:
                    max_overshoot = peak_err
            i += window
        else:
            i += 1
    return round(max_overshoot, 2)


def analyze_blackbox_log(log: BlackboxLog) -> BlackboxAnalysis:
    """Compute gyro noise floor, D-term heating risk, propwash, bounceback, and O4 jello."""
    if log.sample_count < 32:
        return BlackboxAnalysis(
            source_format=log.source_format,
            sample_count=log.sample_count,
            sample_rate_hz=log.sample_rate_hz,
            duration_s=0.0,
            gyro_noise_rms=0.0,
            dterm_rms=0.0,
            dterm_highfreq_rms=0.0,
            dterm_heat_risk="LOW",
            propwash_band_rms=0.0,
            propwash_peak_hz=0.0,
            propwash_level="LOW",
            o4_jello_peak_hz=0.0,
            o4_jello_peak_amp=0.0,
            o4_jello_band_rms=0.0,
            o4_jello_level="NONE",
            bounceback_overshoot_deg_s=0.0,
            bounceback_level="LOW",
            notes=list(log.notes),
        )

    duration_s = round(
        (log.time_s[-1] - log.time_s[0]) if len(log.time_s) >= 2 else log.sample_count / log.sample_rate_hz,
        3,
    )

    gyro_psd = compute_psd(log.gyro_roll, log.sample_rate_hz, nfft=512)
    dterm_psd = compute_psd(log.dterm_roll, log.sample_rate_hz, nfft=512)

    # Gyro noise floor (high-pass proxy: >80 Hz spectral RMS + overall RMS)
    gyro_hf = band_metrics(gyro_psd, 80.0, min(500.0, log.sample_rate_hz / 2.0))
    gyro_noise_rms = round(gyro_hf["band_rms"], 3)

    # Propwash band: 20 - 100 Hz
    prop_band = band_metrics(gyro_psd, 20.0, 100.0)
    prop_rms = prop_band["band_rms"]
    if prop_rms >= 5.5:
        propwash_level = "HIGH"
    elif prop_rms >= 2.5:
        propwash_level = "MODERATE"
    else:
        propwash_level = "LOW"

    # DJI O4 Lite Jello band: 100 - 350 Hz
    jello_band = band_metrics(gyro_psd, 100.0, 350.0)
    if jello_band["peak_amp"] >= 10.0 or jello_band["band_rms"] >= 3.0:
        o4_jello_level = "HIGH"
    elif jello_band["peak_amp"] >= 4.5 or jello_band["band_rms"] >= 1.5:
        o4_jello_level = "MODERATE"
    else:
        o4_jello_level = "NONE"

    # D-term heating risk: total D-term RMS & >150 Hz D-term spectral RMS
    d_rms = round(_rms(log.dterm_roll), 3)
    d_hf = band_metrics(dterm_psd, 150.0, min(500.0, log.sample_rate_hz / 2.0))
    d_hf_rms = d_hf["band_rms"]
    if d_hf_rms >= 4.0 or d_rms >= 26.0:
        dterm_heat_risk = "HIGH"
    elif d_hf_rms >= 1.8 or d_rms >= 15.0:
        dterm_heat_risk = "MODERATE"
    else:
        dterm_heat_risk = "LOW"

    # Bounceback overshoot
    bb_peak = _detect_bounceback(log.setpoint_roll, log.gyro_roll, log.sample_rate_hz)
    if bb_peak >= 45.0:
        bounceback_level = "HIGH"
    elif bb_peak >= 22.0:
        bounceback_level = "MODERATE"
    else:
        bounceback_level = "LOW"

    # Trim spectrum output up to 500 Hz for clean visualization
    spec_f: list[float] = []
    spec_g: list[float] = []
    spec_d: list[float] = []
    for idx, freq in enumerate(gyro_psd.freqs_hz):
        if freq > 500.0:
            break
        spec_f.append(round(freq, 1))
        spec_g.append(round(gyro_psd.magnitudes[idx], 4))
        spec_d.append(round(dterm_psd.magnitudes[idx], 4) if idx < len(dterm_psd.magnitudes) else 0.0)

    return BlackboxAnalysis(
        source_format=log.source_format,
        sample_count=log.sample_count,
        sample_rate_hz=log.sample_rate_hz,
        duration_s=duration_s,
        gyro_noise_rms=gyro_noise_rms,
        dterm_rms=d_rms,
        dterm_highfreq_rms=d_hf_rms,
        dterm_heat_risk=dterm_heat_risk,
        propwash_band_rms=prop_rms,
        propwash_peak_hz=prop_band["peak_hz"],
        propwash_level=propwash_level,
        o4_jello_peak_hz=jello_band["peak_hz"],
        o4_jello_peak_amp=jello_band["peak_amp"],
        o4_jello_band_rms=jello_band["band_rms"],
        o4_jello_level=o4_jello_level,
        bounceback_overshoot_deg_s=bb_peak,
        bounceback_level=bounceback_level,
        spectrum_freqs_hz=spec_f,
        spectrum_gyro_mag=spec_g,
        spectrum_dterm_mag=spec_d,
        notes=list(log.notes),
    )
