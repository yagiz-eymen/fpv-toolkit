"""Pure-Python Radix-2 Cooley-Tukey FFT and Welch Power Spectral Density."""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class PsdResult:
    """Power spectral density bins in Hz and linear/dB amplitude."""

    freqs_hz: list[float]
    magnitudes: list[float]


def _next_power_of_two(n: int) -> int:
    p = 1
    while p < n:
        p <<= 1
    return p


def _fft_radix2(samples: list[complex]) -> list[complex]:
    """Iterative in-place Cooley-Tukey FFT; `len(samples)` must be power of 2."""
    n = len(samples)
    if n <= 1:
        return list(samples)

    a = list(samples)
    # Bit-reversal permutation
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]

    length = 2
    while length <= n:
        angle = -2.0 * math.pi / length
        wlen = cmath.exp(1j * angle)
        half = length // 2
        for i in range(0, n, length):
            w = 1.0 + 0.0j
            for k in range(half):
                u = a[i + k]
                v = a[i + k + half] * w
                a[i + k] = u + v
                a[i + k + half] = u - v
                w *= wlen
        length <<= 1
    return a


def compute_psd(
    signal: list[float],
    sample_rate_hz: float,
    nfft: int = 512,
) -> PsdResult:
    """Compute Welch-averaged single-sided amplitude spectrum with Hann window."""
    if not signal or sample_rate_hz <= 0:
        return PsdResult([], [])

    seg_len = min(nfft, _next_power_of_two(len(signal)))
    if seg_len < 16:
        seg_len = _next_power_of_two(max(16, len(signal)))

    step = max(1, seg_len // 2)
    window = [
        0.5 * (1.0 - math.cos(2.0 * math.pi * idx / max(1, seg_len - 1)))
        for idx in range(seg_len)
    ]
    win_sum = sum(window) or 1.0

    # Remove DC offset across the signal
    mean_val = sum(signal) / len(signal)
    centered = [x - mean_val for x in signal]

    half_bins = seg_len // 2 + 1
    acc = [0.0] * half_bins
    segments = 0

    if len(centered) < seg_len:
        padded = centered + [0.0] * (seg_len - len(centered))
        windowed = [complex(padded[i] * window[i], 0.0) for i in range(seg_len)]
        spec = _fft_radix2(windowed)
        for k in range(half_bins):
            scale = 2.0 if 0 < k < seg_len // 2 else 1.0
            acc[k] += (abs(spec[k]) * scale) / win_sum
        segments = 1
    else:
        for start in range(0, len(centered) - seg_len + 1, step):
            seg = centered[start : start + seg_len]
            windowed = [complex(seg[i] * window[i], 0.0) for i in range(seg_len)]
            spec = _fft_radix2(windowed)
            for k in range(half_bins):
                scale = 2.0 if 0 < k < seg_len // 2 else 1.0
                acc[k] += (abs(spec[k]) * scale) / win_sum
            segments += 1

    mags = [v / max(1, segments) for v in acc]
    freqs = [(k * sample_rate_hz) / seg_len for k in range(half_bins)]
    return PsdResult(freqs_hz=freqs, magnitudes=mags)


def band_metrics(psd: PsdResult, low_hz: float, high_hz: float) -> dict[str, float]:
    """Return peak frequency, peak amplitude, and RMS spectral energy within [low_hz, high_hz]."""
    selected = [
        (f, m)
        for f, m in zip(psd.freqs_hz, psd.magnitudes)
        if low_hz <= f <= high_hz
    ]
    if not selected:
        return {"peak_hz": 0.0, "peak_amp": 0.0, "band_rms": 0.0, "mean_amp": 0.0}

    peak_hz, peak_amp = max(selected, key=lambda item: item[1])
    mean_amp = sum(m for _, m in selected) / len(selected)
    band_rms = math.sqrt(sum(m * m for _, m in selected) / len(selected))
    return {
        "peak_hz": round(peak_hz, 1),
        "peak_amp": round(peak_amp, 4),
        "band_rms": round(band_rms, 4),
        "mean_amp": round(mean_amp, 4),
    }
