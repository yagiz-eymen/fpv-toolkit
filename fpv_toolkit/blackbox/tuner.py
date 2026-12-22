"""Explainable TR/EN Blackbox diagnosis and guardrailed Betaflight CLI PID/Filter generator."""

from __future__ import annotations

from dataclasses import dataclass, field

from .analyzer import BlackboxAnalysis

# Safety guardrails so automated recommendations never output unsafe PID/filter extremes
GUARDRAILS = {
    "dyn_notch_min_hz": (70, 180),
    "dyn_notch_max_hz": (350, 650),
    "dyn_notch_count": (2, 5),
    "dyn_notch_q": (250, 500),
    "gyro_lpf1_dyn_min_hz": (175, 300),
    "dterm_lpf1_dyn_min_hz": (60, 110),
    "simplified_dterm_filter_multiplier": (80, 130),
    "simplified_pi_gain": (80, 120),
    "simplified_d_gain": (75, 120),
}


def clamp_cli_value(name: str, value: int) -> int:
    """Clamp a Betaflight CLI parameter within safe flight-tested guardrails."""
    low, high = GUARDRAILS[name]
    return max(low, min(high, int(value)))


@dataclass
class TuningReport:
    """Explainable tuning report + guardrailed CLI diff."""

    analysis: BlackboxAnalysis
    findings_tr: list[str]
    findings_en: list[str]
    hardware_tips_tr: list[str]
    hardware_tips_en: list[str]
    cli_params: dict[str, int | str] = field(default_factory=dict)
    safe_cli_diff: str = ""


def build_tuning_report(analysis: BlackboxAnalysis) -> TuningReport:
    """Translate BlackboxAnalysis metrics into plain-language Turkish/English advice & safe CLI."""
    findings_tr: list[str] = []
    findings_en: list[str] = []
    hw_tr: list[str] = []
    hw_en: list[str] = []

    dyn_notch_min = 100
    dyn_notch_max = 450
    dyn_notch_count = 3
    dyn_notch_q = 350
    gyro_lpf_min = 250
    dterm_lpf_min = 75
    dterm_filt_mult = 100
    pi_gain = 100
    d_gain = 100

    if analysis.source_format == "bbl_header":
        findings_tr.append(
            "İkili .bbl/.bfl başlıkları doğrulandı ancak ham zaman serisi için CSV dönüşümü (`blackbox_decode`) gereklidir."
        )
        findings_en.append(
            "Binary .bbl/.bfl headers verified; convert to CSV via `blackbox_decode` for full FFT time-series scoring."
        )

    # 1. DJI O4 Lite 100-350 Hz Jello Band
    if analysis.o4_jello_level in ("MODERATE", "HIGH"):
        peak_hz = int(round(analysis.o4_jello_peak_hz))
        dyn_notch_min = clamp_cli_value("dyn_notch_min_hz", max(85, min(140, peak_hz - 40)))
        dyn_notch_max = clamp_cli_value("dyn_notch_max_hz", max(400, peak_hz + 150))
        dyn_notch_count = clamp_cli_value("dyn_notch_count", 4 if analysis.o4_jello_level == "HIGH" else 3)
        dyn_notch_q = clamp_cli_value("dyn_notch_q", 300)
        findings_tr.append(
            f"[O4 Lite Jello - {analysis.o4_jello_level}] 100–350 Hz bandında {analysis.o4_jello_peak_hz} Hz'de "
            f"belirgin rezonans (genlik {analysis.o4_jello_peak_amp}) tespit edildi. Bu bant rolling-shutter jello üretir."
        )
        findings_en.append(
            f"[O4 Lite Jello - {analysis.o4_jello_level}] Strong resonance at {analysis.o4_jello_peak_hz} Hz "
            f"(amp {analysis.o4_jello_peak_amp}) inside the 100–350 Hz O4 Lite jello band."
        )
        hw_tr.append(
            "O4 Lite kamerayı TPU/silikon izolatörlerle yumuşatın, vidaları aşırı sıkmayın ve ND8/ND16 filtre ile 1/100–1/120 shutter hedefleyin."
        )
        hw_en.append(
            "Soft-mount the O4 Lite camera with TPU/silicone grommets, avoid over-tightening canopy screws, and use ND8/ND16 (1/100–1/120 shutter)."
        )
    else:
        findings_tr.append("[O4 Lite Jello - TEMİZ] 100–350 Hz bandında kritik jello rezonansı görülmedi.")
        findings_en.append("[O4 Lite Jello - CLEAN] No critical resonance spike in the 100–350 Hz band.")

    # 2. D-Term Heating Risk
    if analysis.dterm_heat_risk in ("MODERATE", "HIGH"):
        dterm_filt_mult = clamp_cli_value(
            "simplified_dterm_filter_multiplier",
            85 if analysis.dterm_heat_risk == "HIGH" else 95,
        )
        dterm_lpf_min = clamp_cli_value("dterm_lpf1_dyn_min_hz", 65 if analysis.dterm_heat_risk == "HIGH" else 70)
        d_gain = clamp_cli_value("simplified_d_gain", 90 if analysis.dterm_heat_risk == "HIGH" else 95)
        findings_tr.append(
            f"[D-Term Isınma Riski - {analysis.dterm_heat_risk}] Yüksek frekanslı D-term gürültüsü ({analysis.dterm_highfreq_rms}) motorları ısıtabilir; D-term filtresi güvenli şekilde güçlendirildi."
        )
        findings_en.append(
            f"[D-Term Heat Risk - {analysis.dterm_heat_risk}] Elevated high-frequency D-term noise ({analysis.dterm_highfreq_rms}); D-term low-pass filtering safely increased."
        )
    else:
        findings_tr.append("[D-Term Isınma Riski - DÜŞÜK] D-term gürültüsü güvenli termal aralıkta.")
        findings_en.append("[D-Term Heat Risk - LOW] D-term noise is within safe thermal limits.")

    # 3. Propwash (20-100 Hz)
    if analysis.propwash_level in ("MODERATE", "HIGH"):
        pi_gain = clamp_cli_value("simplified_pi_gain", 110 if analysis.propwash_level == "HIGH" else 105)
        d_gain = clamp_cli_value("simplified_d_gain", max(d_gain, 105))
        findings_tr.append(
            f"[Propwash - {analysis.propwash_level}] 20–100 Hz bandında ({analysis.propwash_peak_hz} Hz tepe, RMS {analysis.propwash_band_rms}) propwash salınımı var. P/D dengesi ve RPM filtresi optimize edildi."
        )
        findings_en.append(
            f"[Propwash - {analysis.propwash_level}] Mid-low oscillation at {analysis.propwash_peak_hz} Hz (RMS {analysis.propwash_band_rms}). PI/D tracking adjusted within guardrails."
        )
    else:
        findings_tr.append("[Propwash - DÜŞÜK] Sert gaz düşüşlerinde belirgin propwash tespit edilmedi.")
        findings_en.append("[Propwash - LOW] No significant 20–100 Hz propwash detected.")

    # 4. Bounceback
    if analysis.bounceback_level in ("MODERATE", "HIGH"):
        d_gain = clamp_cli_value("simplified_d_gain", min(115, d_gain + 10))
        findings_tr.append(
            f"[Bounceback - {analysis.bounceback_level}] Ani stick bırakmada {analysis.bounceback_overshoot_deg_s} deg/s geri sekme tespit edildi. D-gain hafif artırılıp `feedforward_averaging = 2_POINT` önerildi."
        )
        findings_en.append(
            f"[Bounceback - {analysis.bounceback_level}] Stick-stop overshoot of {analysis.bounceback_overshoot_deg_s} deg/s detected. Slightly increased D-gain and recommended `feedforward_averaging = 2_POINT`."
        )
    else:
        findings_tr.append("[Bounceback - DÜŞÜK] Stick duruşlarında aşırı geri sekme yok.")
        findings_en.append("[Bounceback - LOW] Crisp stick stops without excessive overshoot.")

    # 5. Gyro Noise Floor
    if analysis.gyro_noise_rms >= 4.0:
        gyro_lpf_min = clamp_cli_value("gyro_lpf1_dyn_min_hz", 200)
        findings_tr.append(
            f"[Gyro Gürültü Tabanı - YÜKSEK] >80 Hz gyro gürültü RMS={analysis.gyro_noise_rms}. Çerçeve vidalarını, gevşek kapasitörü veya yıpranmış pervaneleri kontrol edin."
        )
        findings_en.append(
            f"[Gyro Noise Floor - HIGH] >80 Hz gyro noise RMS={analysis.gyro_noise_rms}. Inspect frame screws, loose capacitor, or chipped props."
        )
        hw_tr.append("Çatlak/eğik pervane, gevşek FC somunu ve motor çanı sürtünmesini kontrol edin.")
        hw_en.append("Inspect bent/chipped props, FC stack gummies, and motor bell rubbing.")
    else:
        findings_tr.append(f"[Gyro Gürültü Tabanı - İYİ] >80 Hz gyro gürültü RMS={analysis.gyro_noise_rms}.")
        findings_en.append(f"[Gyro Noise Floor - GOOD] >80 Hz gyro noise RMS={analysis.gyro_noise_rms}.")

    cli_params: dict[str, int | str] = {
        "dyn_notch_min_hz": clamp_cli_value("dyn_notch_min_hz", dyn_notch_min),
        "dyn_notch_max_hz": clamp_cli_value("dyn_notch_max_hz", dyn_notch_max),
        "dyn_notch_count": clamp_cli_value("dyn_notch_count", dyn_notch_count),
        "dyn_notch_q": clamp_cli_value("dyn_notch_q", dyn_notch_q),
        "gyro_lpf1_dyn_min_hz": clamp_cli_value("gyro_lpf1_dyn_min_hz", gyro_lpf_min),
        "dterm_lpf1_dyn_min_hz": clamp_cli_value("dterm_lpf1_dyn_min_hz", dterm_lpf_min),
        "simplified_dterm_filter_multiplier": clamp_cli_value(
            "simplified_dterm_filter_multiplier", dterm_filt_mult
        ),
        "simplified_pi_gain": clamp_cli_value("simplified_pi_gain", pi_gain),
        "simplified_d_gain": clamp_cli_value("simplified_d_gain", d_gain),
        "feedforward_averaging": "2_POINT" if analysis.bounceback_level != "LOW" else "OFF",
    }

    cli_lines = [
        "# === Explainable Blackbox Tuner (Guardrailed Betaflight CLI Diff) ===",
        f"# Kaynak: {analysis.source_format} | Orneklem: {analysis.sample_rate_hz} Hz | Sure: {analysis.duration_s} s",
        *(f"set {k} = {v}" for k, v in cli_params.items()),
        "simplified_tuning apply",
        "# Ilk ucustan sonra 30 sn hover yapip motor sicakligini kontrol edin; hazirsaniz: save",
    ]

    return TuningReport(
        analysis=analysis,
        findings_tr=findings_tr,
        findings_en=findings_en,
        hardware_tips_tr=hw_tr,
        hardware_tips_en=hw_en,
        cli_params=cli_params,
        safe_cli_diff="\n".join(cli_lines),
    )
