"""Deterministic rule engine for FPV Doctor & Auto-Fixer."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .arming import ArmingFlagInfo, decode_arming_flags
from .parser import ParsedDiff, parse_betaflight_diff


@dataclass
class DiagnosticIssue:
    """Single deterministic finding from Betaflight configuration analysis."""

    id: str
    severity: str  # CRITICAL | WARNING | INFO
    category: str
    title_tr: str
    title_en: str
    explanation_tr: str
    explanation_en: str
    fix_cli: list[str] = field(default_factory=list)
    verify_steps_tr: list[str] = field(default_factory=list)
    verify_steps_en: list[str] = field(default_factory=list)


@dataclass
class DiagnosisReport:
    """Complete FPV Doctor diagnosis output."""

    parsed: ParsedDiff
    issues: list[DiagnosticIssue]
    arming_flags: list[ArmingFlagInfo]
    safe_cli_patch: str
    summary_tr: str
    summary_en: str


def _detect_msp_vtx_uart(parsed: ParsedDiff) -> int | None:
    """Return UART port_id configured for VTX_MSP (131072) or secondary MSP."""
    for sp in parsed.serial_ports:
        if sp.has_vtx_msp:
            return sp.port_id
    # Fallback: non-USB MSP port (port_id >= 0 and not USB VCP 20)
    for sp in parsed.serial_ports:
        if sp.has_msp and sp.port_id not in (20, -1):
            return sp.port_id
    return None


def _is_bf_2026_12(version: str) -> bool:
    return bool(re.match(r"^2026\.12(\.|$)", version.strip()))


def analyze_diff(
    diff_text: str,
    *,
    avatar_firmware: str = "",
    is_2s_build: bool = False,
    symptom_no_osd: bool = False,
    symptom_48v_bug: bool = False,
    symptom_vtx_range_or_heat: bool = False,
    arming_flags_override: str = "",
) -> DiagnosisReport:
    """Analyze a Betaflight `diff all` / `dump` text and produce safe CLI patches."""
    parsed = parse_betaflight_diff(diff_text)
    issues: list[DiagnosticIssue] = []
    patch_lines: list[str] = []

    def add_patch(lines: list[str]) -> None:
        for ln in lines:
            if ln not in patch_lines:
                patch_lines.append(ln)

    # 1. Betaflight 2026.12.x GPS Crash Bug PSA
    gps_enabled = (
        "GPS" in parsed.features_enabled
        or any(sp.has_gps for sp in parsed.serial_ports)
        or any("RESCUE" in ax.upper() or " 46 " in f" {ax} " for ax in parsed.aux_rules)
        or parsed.get_setting("gps_provider") is not None
    )
    if _is_bf_2026_12(parsed.firmware_version) and gps_enabled:
        fix = [
            "# UYARI: GPS kullanıyorsanız 2026.12.x GPS çökme bug'ı yamalı sürüme güncelleyin",
            "# Geçici test için GPS devre dışı bırakma (opsiyonel):",
            "# feature -GPS",
        ]
        issues.append(
            DiagnosticIssue(
                id="BF-2026-12-GPS-CRASH",
                severity="CRITICAL",
                category="firmware",
                title_tr="Betaflight 2026.12.x GPS Çökme Bug'ı Riski",
                title_en="Betaflight 2026.12.x GPS Crash Bug Risk",
                explanation_tr=(
                    f"Firmware sürümü {parsed.firmware_version} ve GPS/GPS Rescue aktif görünüyor. "
                    "Aralık 2026 Betaflight 2026.12.x sürümlerinde GPS veri işleme sırasında FC kilitlenmesi/çökmesi "
                    "(PSA) bildirilmiştir. Uçuş öncesi mutlaka yamalı bugfix sürümüne güncelleyin veya GPS özelliğini kapatıp doğrulayın."
                ),
                explanation_en=(
                    f"Firmware {parsed.firmware_version} detected with GPS/GPS Rescue enabled. "
                    "Betaflight 2026.12.x has a known PSA bug where GPS handling can crash the flight controller. "
                    "Flash the patched point release or disable GPS for bench verification before flight."
                ),
                fix_cli=fix,
                verify_steps_tr=[
                    "Betaflight resmi release notlarından 2026.12.x GPS hotfix sürümünü doğrulayın.",
                    "Güncelleme öncesi `diff all` yedeğini saklayın.",
                ],
                verify_steps_en=[
                    "Upgrade to the patched Betaflight point release for the 2026.12.x GPS crash PSA.",
                    "Keep a full `diff all` backup prior to flashing.",
                ],
            )
        )

    # 2. Legacy MPU6500 Gyro Detection
    if "MPU6500" in parsed.gyro_hardware or "MPU6500" in diff_text.upper():
        fix = [
            "set gyro_lpf1_dyn_min_hz = 200",
            "set gyro_lpf1_dyn_max_hz = 450",
            "set dterm_lpf1_dyn_min_hz = 70",
        ]
        issues.append(
            DiagnosticIssue(
                id="BF-LEGACY-MPU6500",
                severity="WARNING",
                category="hardware",
                title_tr="Legacy Gyro (MPU6500) Gürültü & Filtre Uyarısı",
                title_en="Legacy Gyro (MPU6500) Filter Guidance",
                explanation_tr=(
                    "Kartta MPU6500 gyro tespit edildi. Yeni Betaflight sürümleri MPU6500'ü 'legacy' olarak işaretler "
                    "çünkü ICM-42688-P / LSM6DSK320X'e göre yüksek frekanslı gürültü tabanı daha yüksektir. "
                    "Filtreleri tamamen kapatmak yerine güvenli dinamik LPF sınırlarında kalmanız gerekir."
                ),
                explanation_en=(
                    "MPU6500 gyro detected. Recent Betaflight releases mark MPU6500 as legacy due to higher noise floor "
                    "compared to ICM-42688-P / LSM6DSK320X. Keep conservative dynamic low-pass filter limits."
                ),
                fix_cli=fix,
                verify_steps_tr=[
                    "İlk hover uçuşundan sonra motor sıcaklıklarını el ile kontrol edin.",
                ],
                verify_steps_en=[
                    "Check motor temperatures after a brief hover flight.",
                ],
            )
        )

    # 3. Walksnail / Fat Shark Avatar HD (39.44.18+) Missing MSP DisplayPort OSD & Canvas
    msp_vtx_uart = _detect_msp_vtx_uart(parsed)
    vcd_sys = (parsed.get_setting("vcd_video_system") or "").upper()
    osd_dev = (parsed.get_setting("osd_displayport_device") or "").upper()
    canvas_w = parsed.get_setting("osd_canvas_width")
    canvas_h = parsed.get_setting("osd_canvas_height")
    avatar_context = (
        bool(avatar_firmware)
        or symptom_no_osd
        or vcd_sys == "HD"
        or osd_dev == "MSP"
        or msp_vtx_uart is not None
    )

    if avatar_context:
        osd_issues: list[str] = []
        fix_osd: list[str] = []

        if "OSD" not in parsed.features_enabled:
            osd_issues.append("feature OSD kapalı")
            fix_osd.append("feature OSD")
        if osd_dev != "MSP":
            osd_issues.append(f"osd_displayport_device={osd_dev or 'varsayılan (MAX7456/AUTO)'}")
            fix_osd.append("set osd_displayport_device = MSP")
        if vcd_sys != "HD":
            osd_issues.append(f"vcd_video_system={vcd_sys or 'AUTO/PAL/NTSC'}")
            fix_osd.append("set vcd_video_system = HD")
        if canvas_w != "53" or canvas_h != "20":
            osd_issues.append(
                f"HD canvas boyutu ({canvas_w or '?'}x{canvas_h or '?'}) Avatar HD 53x20 ile eşleşmiyor"
            )
            fix_osd.extend(["set osd_canvas_width = 53", "set osd_canvas_height = 20"])
        if parsed.get_setting("displayport_msp_serial") in (None, "-1") and msp_vtx_uart is not None:
            osd_issues.append(f"displayport_msp_serial UART {msp_vtx_uart} ile eşlenmemiş")
            fix_osd.append(f"set displayport_msp_serial = {msp_vtx_uart}")

        if osd_issues or symptom_no_osd:
            if not fix_osd:
                fix_osd = [
                    "feature OSD",
                    "set osd_displayport_device = MSP",
                    "set vcd_video_system = HD",
                    "set osd_canvas_width = 53",
                    "set osd_canvas_height = 20",
                ]
            add_patch(fix_osd)
            issues.append(
                DiagnosticIssue(
                    id="WS-AVATAR-MSP-OSD",
                    severity="CRITICAL" if (symptom_no_osd or osd_dev != "MSP" or vcd_sys != "HD") else "WARNING",
                    category="video-osd",
                    title_tr="Walksnail / Avatar HD (39.44.18+) MSP OSD & Canvas Yaması",
                    title_en="Walksnail / Avatar HD (39.44.18+) MSP OSD & Canvas Fix",
                    explanation_tr=(
                        "Avatar HD 39.44.18+ güncellemeleri sonrası eksik Betaflight OSD ve kayıp canvas seçeneği "
                        f"tespit edildi: {', '.join(osd_issues) if osd_issues else 'Avatar OSD doğrulama yaması önerilir'}. "
                        "Ayrıca Ports sekmesinde VTX bağlı UART üzerinde 'MSP' + Peripherals 'VTX (MSP + Displayport)' aktif olmalıdır."
                    ),
                    explanation_en=(
                        "Detected missing or mismatched MSP DisplayPort OSD settings for Avatar HD 39.44.18+: "
                        f"{', '.join(osd_issues) if osd_issues else 'Avatar OSD baseline patch recommended'}. "
                        "Verify the VTX UART has MSP enabled and Peripherals set to VTX (MSP + Displayport)."
                    ),
                    fix_cli=fix_osd,
                    verify_steps_tr=[
                        "Ports sekmesinde VTX UART'ının `131073` (MSP + VTX_MSP) olduğunu doğrulayın.",
                        "Avatar HD gözlük menüsünden Canvas Mode'u HD (53x20) olarak seçin.",
                    ],
                    verify_steps_en=[
                        "Confirm VTX UART uses MSP + VTX (MSP + Displayport) in Ports tab.",
                        "Select HD (53x20) Canvas Mode inside Avatar HD goggles menu.",
                    ],
                )
            )

    # 4. Walksnail / Avatar HD 2S ~4.8V Constant Voltage Bug
    vbat_src = (parsed.get_setting("voltage_meter_source") or "ADC").upper()
    vbat_scale = parsed.get_setting("vbat_scale")
    scale_bad = False
    if vbat_scale is not None:
        try:
            scale_val = int(vbat_scale)
            scale_bad = scale_val < 50 or scale_val > 200
        except ValueError:
            scale_bad = True

    if symptom_48v_bug or vbat_src != "ADC" or scale_bad or (is_2s_build and avatar_context):
        fix_volt = [
            "set voltage_meter_source = ADC",
            "set vbat_scale = 110",
            "set vbat_max_cell_voltage = 435",
            "set vbat_min_cell_voltage = 330",
            "set vbat_warning_cell_voltage = 350",
        ]
        add_patch(fix_volt)
        issues.append(
            DiagnosticIssue(
                id="WS-AVATAR-2S-VOLT",
                severity="CRITICAL" if (symptom_48v_bug or vbat_src != "ADC") else "WARNING",
                category="power",
                title_tr="2S Avatar HD ~4.8V Sabit Voltaj Okuma Hatası",
                title_en="2S Avatar HD Constant ~4.8V Voltage Bug",
                explanation_tr=(
                    f"Voltaj kaynağı `{vbat_src}` (vbat_scale={vbat_scale or 'varsayılan'}). "
                    "2S Avatar HD VTX'ler 5V regüle hattan beslendiğinde VTX kendi beslemesini (~4.8V) OSD'ye yansıtabilir "
                    "veya FC `voltage_meter_source = ESC/MSP` iken gerçek LiPo voltajını okuyamaz. FC ADC voltaj kaynağını zorlayın "
                    "ve VBAT pininin doğrudan pil artısına bağlı olduğunu doğrulayın."
                ),
                explanation_en=(
                    f"Voltage source is `{vbat_src}` (vbat_scale={vbat_scale or 'default'}). "
                    "On 2S builds, 5V-regulated Avatar HD VTXs can report ~4.8V instead of true LiPo voltage if MSP/ESC meter is used. "
                    "Force FC `ADC` voltage sensing and calibrate `vbat_scale` against a multimeter."
                ),
                fix_cli=fix_volt,
                verify_steps_tr=[
                    "Multimetre ile pil voltajını ölçüp Power & Battery sekmesinde `vbat_scale` değerini kalibre edin.",
                ],
                verify_steps_en=[
                    "Measure true pack voltage with a multimeter and fine-tune `vbat_scale`.",
                ],
            )
        )

    # 5. VTX PitMode / 25mW Lock / Thermal Protection (`vtx_low_power_disarm`)
    vtx_pit = (parsed.get_setting("vtx_pit_mode") or "").upper()
    vtx_pwr = parsed.get_setting("vtx_power")
    vtx_lpd = (
        parsed.get_setting("vtx_low_power_disarm")
        or parsed.get_setting("tx_low_power_disarm")
        or ""
    ).upper()

    vtx_findings: list[str] = []
    fix_vtx: list[str] = []
    if vtx_pit == "ON":
        vtx_findings.append("vtx_pit_mode = ON (5m menzil / görüntü yok sebebi!)")
        fix_vtx.append("set vtx_pit_mode = OFF")
    if vtx_pwr == "1":
        vtx_findings.append("vtx_power = 1 (25mW kilitli olabilir)")
        fix_vtx.append("set vtx_power = 3")
    if vtx_lpd in ("", "OFF"):
        vtx_findings.append("vtx_low_power_disarm = OFF (masaüstünde VTX aşırı ısınma riski)")
        fix_vtx.append("set vtx_low_power_disarm = ON")
    if not parsed.vtxtable_lines and any(
        sp.has_smartaudio or sp.has_tramp for sp in parsed.serial_ports
    ):
        vtx_findings.append("SmartAudio/Tramp UART aktif ancak VTXTable satırı bulunamadı")

    if vtx_findings or symptom_vtx_range_or_heat:
        if not fix_vtx:
            fix_vtx = ["set vtx_low_power_disarm = ON", "set vtx_pit_mode = OFF"]
        add_patch(fix_vtx)
        issues.append(
            DiagnosticIssue(
                id="VTX-THERMAL-PIT-GUARD",
                severity="CRITICAL" if vtx_pit == "ON" or symptom_vtx_range_or_heat else "WARNING",
                category="vtx-rf",
                title_tr="VTX PitMode / 25mW Kilit & Termal Koruma Denetimi",
                title_en="VTX PitMode / 25mW Lock & Thermal Guard",
                explanation_tr=(
                    "VTX denetim bulguları: "
                    + ("; ".join(vtx_findings) if vtx_findings else "Termal ve menzil koruma profili önerildi.")
                    + " Masaüstünde `vtx_low_power_disarm = ON` ayarı Walksnail/Analog VTX'in yanmasını önler; anten takılı olmadan asla güç vermeyin."
                ),
                explanation_en=(
                    "VTX checks: "
                    + ("; ".join(vtx_findings) if vtx_findings else "Thermal and range safety guard recommended.")
                    + " Enabling `vtx_low_power_disarm = ON` protects the VTX from overheating while disarmed on the bench."
                ),
                fix_cli=fix_vtx,
                verify_steps_tr=[
                    "Anten konnektörünü (U.FL / SMA / RHCP-LHCP uyumu) fiziksel olarak kontrol edin.",
                    "Gözlük ile VTX kanal/band eşleşmesini doğrulayın (otomatik taramaya güvenmeyin).",
                ],
                verify_steps_en=[
                    "Inspect antenna seating (U.FL / SMA / RHCP-LHCP match).",
                    "Verify VTX band/channel matches goggles manually (do not rely solely on auto-scan).",
                ],
            )
        )

    # 6. Receiver & BNF Telemetry Check
    rx_provider = (parsed.get_setting("serialrx_provider") or "").upper()
    if rx_provider == "CRSF" and "TELEMETRY" not in parsed.features_enabled:
        fix_tel = ["feature TELEMETRY"]
        add_patch(fix_tel)
        issues.append(
            DiagnosticIssue(
                id="RX-ELRS-TELEMETRY-OFF",
                severity="WARNING",
                category="radio",
                title_tr="ELRS / CRSF Telemetri Özelliği Kapalı",
                title_en="ELRS / CRSF Telemetry Feature Disabled",
                explanation_tr=(
                    "`serialrx_provider = CRSF` ancak `feature TELEMETRY` kapalı. "
                    "Kumandada pil voltajı ve RSSI/LQ telemetrisinin görünmesi için `feature TELEMETRY` açık olmalıdır."
                ),
                explanation_en=(
                    "`serialrx_provider = CRSF` is set but `feature TELEMETRY` is off. "
                    "Enable `feature TELEMETRY` so EdgeTX receives battery/LQ telemetry."
                ),
                fix_cli=fix_tel,
                verify_steps_tr=["EdgeTX Model Setup -> Discover new sensors çalıştırın."],
                verify_steps_en=["Run 'Discover new sensors' on your EdgeTX radio."],
            )
        )

    # 7. Arming Disable Flags Decode
    raw_flags = arming_flags_override.strip() or parsed.arming_disable_flags_raw
    arming_flags = decode_arming_flags(raw_flags) if raw_flags else []

    if patch_lines:
        safe_patch = "\n".join(
            [
                "# === FPV Doctor Güvenli CLI Yaması (Uygulamadan önce `diff all` yedeği alın!) ===",
                *patch_lines,
                "# Değişiklikleri kalıcı yapmak için hazır olduğunuzda: save",
            ]
        )
    else:
        safe_patch = "# Kritik otomatik CLI yaması gerekmiyor. Temiz yapılandırma!"

    crit_count = sum(1 for i in issues if i.severity == "CRITICAL")
    warn_count = sum(1 for i in issues if i.severity == "WARNING")
    summary_tr = (
        f"Tarama tamamlandı: {crit_count} kritik, {warn_count} uyarı bulgusu"
        + (f", {len(arming_flags)} arming flag çözümlendi." if arming_flags else ".")
    )
    summary_en = (
        f"Scan complete: {crit_count} critical, {warn_count} warnings"
        + (f", {len(arming_flags)} arming flags decoded." if arming_flags else ".")
    )

    return DiagnosisReport(
        parsed=parsed,
        issues=issues,
        arming_flags=arming_flags,
        safe_cli_patch=safe_patch,
        summary_tr=summary_tr,
        summary_en=summary_en,
    )
