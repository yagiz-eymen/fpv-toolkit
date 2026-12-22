"""Blackbox CSV & BBL/BFL parser plus synthetic benchmark log generator."""

from __future__ import annotations

import csv
import io
import math
import random
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class BlackboxLog:
    """Normalized time-series representation of a Blackbox flight log."""

    source_format: str  # csv | bbl_header | bbl_decoded
    headers: dict[str, str] = field(default_factory=dict)
    sample_rate_hz: float = 2000.0
    time_s: list[float] = field(default_factory=list)
    gyro_roll: list[float] = field(default_factory=list)
    gyro_pitch: list[float] = field(default_factory=list)
    gyro_yaw: list[float] = field(default_factory=list)
    dterm_roll: list[float] = field(default_factory=list)
    dterm_pitch: list[float] = field(default_factory=list)
    setpoint_roll: list[float] = field(default_factory=list)
    throttle: list[float] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def sample_count(self) -> int:
        return len(self.gyro_roll)


def _pick_col(fieldnames: list[str], candidates: list[str]) -> str | None:
    lowered = {name.strip().lower(): name for name in fieldnames}
    for cand in candidates:
        if cand.lower() in lowered:
            return lowered[cand.lower()]
    return None


def _parse_csv_text(text: str, headers: dict[str, str] | None = None) -> BlackboxLog:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    meta = dict(headers or {})
    csv_start = 0
    for idx, ln in enumerate(lines):
        if ln.startswith("H "):
            kv = ln[2:].split(":", 1)
            if len(kv) == 2:
                meta[kv[0].strip()] = kv[1].strip()
            csv_start = idx + 1
        elif "," in ln and not ln.startswith("#"):
            csv_start = idx
            break

    csv_body = "\n".join(lines[csv_start:])
    reader = csv.DictReader(io.StringIO(csv_body))
    if not reader.fieldnames:
        raise ValueError("Blackbox CSV başlık satırı bulunamadı.")

    fnames = list(reader.fieldnames)
    t_col = _pick_col(fnames, ["time (us)", "time", "time_us"])
    gr_col = _pick_col(fnames, ["gyroADC[0]", "gyroUnfilt[0]", "gyro_roll"])
    gp_col = _pick_col(fnames, ["gyroADC[1]", "gyroUnfilt[1]", "gyro_pitch"])
    gy_col = _pick_col(fnames, ["gyroADC[2]", "gyroUnfilt[2]", "gyro_yaw"])
    dr_col = _pick_col(fnames, ["axisD[0]", "dterm_roll"])
    dp_col = _pick_col(fnames, ["axisD[1]", "dterm_pitch"])
    sp_col = _pick_col(fnames, ["setpoint[0]", "rcCommand[0]", "setpoint_roll"])
    th_col = _pick_col(fnames, ["rcCommand[3]", "setpoint[3]", "throttle"])

    if not gr_col:
        raise ValueError("Blackbox CSV içinde `gyroADC[0]` veya `gyro_roll` sütunu eksik.")

    time_s: list[float] = []
    gr: list[float] = []
    gp: list[float] = []
    gy: list[float] = []
    dr: list[float] = []
    dp: list[float] = []
    sp: list[float] = []
    th: list[float] = []

    def fnum(row: dict[str, str], col: str | None) -> float:
        if not col:
            return 0.0
        raw = row.get(col, "")
        try:
            return float(raw)
        except (TypeError, ValueError):
            return 0.0

    for idx, row in enumerate(reader):
        t_us = fnum(row, t_col) if t_col else idx * 500.0
        time_s.append(t_us / 1_000_000.0)
        gr.append(fnum(row, gr_col))
        gp.append(fnum(row, gp_col) if gp_col else 0.0)
        gy.append(fnum(row, gy_col) if gy_col else 0.0)
        dr.append(fnum(row, dr_col))
        dp.append(fnum(row, dp_col))
        sp.append(fnum(row, sp_col))
        th.append(fnum(row, th_col) if th_col else 1500.0)

    sample_rate = 2000.0
    if len(time_s) >= 2:
        deltas = [
            time_s[i] - time_s[i - 1]
            for i in range(1, min(len(time_s), 500))
            if time_s[i] > time_s[i - 1]
        ]
        if deltas:
            avg_dt = sum(deltas) / len(deltas)
            if avg_dt > 0:
                sample_rate = round(1.0 / avg_dt, 1)

    return BlackboxLog(
        source_format="csv",
        headers=meta,
        sample_rate_hz=sample_rate,
        time_s=time_s,
        gyro_roll=gr,
        gyro_pitch=gp,
        gyro_yaw=gy,
        dterm_roll=dr,
        dterm_pitch=dp,
        setpoint_roll=sp,
        throttle=th,
    )


def _extract_bbl_headers(raw_bytes: bytes) -> dict[str, str]:
    headers: dict[str, str] = {}
    for line in raw_bytes.splitlines():
        if line.startswith(b"H "):
            try:
                txt = line[2:].decode("utf-8", errors="replace")
            except Exception:
                continue
            if ":" in txt:
                k, v = txt.split(":", 1)
                headers[k.strip()] = v.strip()
        elif headers and not line.startswith(b"H "):
            break
    return headers


def parse_blackbox_text(text: str) -> BlackboxLog:
    """Parse Blackbox CSV text (with optional `H ` header lines)."""
    return _parse_csv_text(text)


def parse_blackbox_file(path: str | Path) -> BlackboxLog:
    """Parse a `.csv`, `.bbl`, or `.bfl` Blackbox file."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Blackbox dosyası bulunamadı: {p}")

    raw = p.read_bytes()
    if p.suffix.lower() == ".csv" or b"gyroADC[0]" in raw[:4096]:
        return _parse_csv_text(raw.decode("utf-8", errors="replace"))

    headers = _extract_bbl_headers(raw)
    if not headers:
        raise ValueError("Geçerli Blackbox BBL/BFL başlığı (`H Product:...`) bulunamadı.")

    # Try external blackbox_decode if installed on PATH
    decoder = shutil.which("blackbox_decode")
    if decoder:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_bbl = Path(tmpdir) / p.name
            tmp_bbl.write_bytes(raw)
            subprocess.run(
                [decoder, str(tmp_bbl)],
                cwd=tmpdir,
                capture_output=True,
                timeout=30,
                check=False,
            )
            csv_files = sorted(Path(tmpdir).glob("*.csv"))
            if csv_files:
                log = _parse_csv_text(csv_files[0].read_text(encoding="utf-8", errors="replace"), headers)
                log.source_format = "bbl_decoded"
                return log

    # Binary BBL header-only fallback when blackbox_decode CLI is not installed
    looptime_us = 125.0
    try:
        looptime_us = float(headers.get("looptime", "125"))
    except ValueError:
        pass
    p_interval = 1.0
    if "P interval" in headers and "/" in headers["P interval"]:
        try:
            num, den = headers["P interval"].split("/", 1)
            p_interval = max(1.0, float(den) / max(1.0, float(num)))
        except ValueError:
            pass
    sample_rate = round(1_000_000.0 / max(1.0, looptime_us * p_interval), 1)
    return BlackboxLog(
        source_format="bbl_header",
        headers=headers,
        sample_rate_hz=sample_rate,
        notes=[
            "İkili .bbl/.bfl başlıkları okundu; tam FFT analizi için Betaflight `blackbox_decode` ile .csv dışa aktarımı veya Web/CLI sentetik testi kullanın.",
        ],
    )


def generate_synthetic_blackbox_csv(
    profile: str = "o4_jello",
    duration_s: float = 2.0,
    sample_rate_hz: float = 2000.0,
    seed: int = 42,
) -> str:
    """Generate a deterministic realistic Blackbox CSV log for testing and demos."""
    rng = random.Random(seed)
    n_samples = int(duration_s * sample_rate_hz)
    out = io.StringIO()
    out.write("H Product:Blackbox flight data recorder by Nicholas Sherlock\n")
    out.write("H Firmware revision:Betaflight 4.5.1\n")
    out.write(f"H looptime:{int(1_000_000 / sample_rate_hz)}\n")
    out.write("loopIteration,time (us),rcCommand[3],setpoint[0],gyroADC[0],gyroADC[1],gyroADC[2],axisD[0],axisD[1]\n")

    for i in range(n_samples):
        t = i / sample_rate_hz
        t_us = int(t * 1_000_000)

        # Base flight maneuver (step at t=0.8s for bounceback visibility)
        setpoint = 320.0 if 0.55 <= t <= 0.80 else 0.0
        throttle = 1480.0 + 180.0 * math.sin(2.0 * math.pi * 0.7 * t)
        if 0.80 < t < 1.15:
            throttle = 1120.0  # rapid throttle drop -> propwash window

        base_noise = rng.gauss(0.0, 2.5)
        gyro_r = setpoint * 0.96 + base_noise
        gyro_p = rng.gauss(0.0, 2.2)
        gyro_y = rng.gauss(0.0, 1.8)
        d_r = rng.gauss(0.0, 4.0)
        d_p = rng.gauss(0.0, 3.5)

        if profile == "o4_jello":
            # Strong 185 Hz & 245 Hz DJI O4 Lite rolling-shutter jello band
            gyro_r += 24.0 * math.sin(2.0 * math.pi * 185.0 * t) + 14.0 * math.sin(2.0 * math.pi * 245.0 * t)
            gyro_p += 18.0 * math.sin(2.0 * math.pi * 185.0 * t + 0.6)
            d_r += 16.0 * math.sin(2.0 * math.pi * 185.0 * t)
        elif profile == "propwash":
            if 0.80 <= t <= 1.25:
                gyro_r += 28.0 * math.sin(2.0 * math.pi * 52.0 * t)
                gyro_p += 22.0 * math.sin(2.0 * math.pi * 48.0 * t)
        elif profile == "dterm_hot":
            d_r += 34.0 * math.sin(2.0 * math.pi * 290.0 * t) + rng.gauss(0.0, 18.0)
            d_p += 28.0 * math.sin(2.0 * math.pi * 310.0 * t) + rng.gauss(0.0, 15.0)
            gyro_r += 12.0 * math.sin(2.0 * math.pi * 290.0 * t)
        elif profile == "bounceback":
            if 0.80 < t < 1.05:
                decay = math.exp(-12.0 * (t - 0.80))
                gyro_r += 85.0 * decay * math.sin(2.0 * math.pi * 14.0 * (t - 0.80))

        out.write(
            f"{i},{t_us},{throttle:.1f},{setpoint:.2f},"
            f"{gyro_r:.3f},{gyro_p:.3f},{gyro_y:.3f},{d_r:.3f},{d_p:.3f}\n"
        )

    return out.getvalue()
