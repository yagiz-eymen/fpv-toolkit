"""Betaflight `arming_disable_flags` TR/EN decoder & 60-second flip-over checklist."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ArmingFlagInfo:
    """Explanation and remediation for a Betaflight arming disable flag."""

    code: str
    bit_index: int
    severity: str
    title_tr: str
    title_en: str
    fix_tr: str
    fix_en: str


ARMING_FLAG_DB: dict[str, ArmingFlagInfo] = {
    "NOGYRO": ArmingFlagInfo(
        "NOGYRO",
        0,
        "CRITICAL",
        "Gyro Algılanmadı",
        "No Gyro Detected",
        "FC üzerindeki gyro donanımı yanıt vermiyor. `gyro_to_use` ayarını ve hedef (target) firmware uyumunu kontrol edin.",
        "FC gyro did not respond. Verify `gyro_to_use` and ensure the correct Betaflight target is flashed.",
    ),
    "FAILSAFE": ArmingFlagInfo(
        "FAILSAFE",
        1,
        "CRITICAL",
        "Failsafe Aktif",
        "Failsafe Active",
        "Alıcı kumandadan sinyal almıyor veya failsafe eşiği tetiklendi. Kumandayı açın, alıcı bağlantısını (bind) doğrulayın.",
        "Receiver is in failsafe. Power on the radio, verify bind, and check RX UART wiring.",
    ),
    "RXLOSS": ArmingFlagInfo(
        "RXLOSS",
        2,
        "CRITICAL",
        "Alıcı Sinyali Yok (RXLOSS)",
        "No Valid Receiver Signal",
        "Kumanda açık değil, alıcı bind olmadı veya `serialrx_provider` / UART RX portu yanlış.",
        "No valid RX frames. Check radio power, ELRS binding phrase, UART RX pad, and `serialrx_provider`.",
    ),
    "BADRX": ArmingFlagInfo(
        "BADRX",
        3,
        "WARNING",
        "Bozuk Alıcı Kurtarma",
        "Bad RX Recovery",
        "Alıcı sinyali kısa süre önce koptu; throttle'ı sıfıra indirip arm switch'i kapatıp yeniden deneyin.",
        "Receiver recovering from signal loss. Lower throttle to zero and cycle the arm switch.",
    ),
    "BOXFAILSAFE": ArmingFlagInfo(
        "BOXFAILSAFE",
        4,
        "CRITICAL",
        "Failsafe Switch Aktif",
        "Failsafe Switch Engaged",
        "Modes sekmesindeki Failsafe anahtarı açık konumda. Kumanda switch'ini kapatın.",
        "Failsafe mode switch is active in Modes tab. Turn off the failsafe switch on your radio.",
    ),
    "RUNAWAY": ArmingFlagInfo(
        "RUNAWAY",
        5,
        "CRITICAL",
        "Runaway Takeoff Koruması",
        "Runaway Takeoff Prevention",
        "Kalkışta anormal kontrolsüz dönüş algılandı (genelde ters pervane veya yanlış FC yönü). 60 sn takla kontrol listesini uygulayın.",
        "Abnormal uncontrolled spin detected (usually wrong prop/motor direction or board alignment). Run the 60s flip checklist.",
    ),
    "CRASH": ArmingFlagInfo(
        "CRASH",
        6,
        "WARNING",
        "Çarpma Algılandı",
        "Crash Detected",
        "FC sert darbe algıladı. Pili çıkarıp takın veya arm switch'i sıfırlayın.",
        "Crash detected by FC. Disarm, inspect props/frame, and power-cycle if needed.",
    ),
    "THROTTLE": ArmingFlagInfo(
        "THROTTLE",
        7,
        "CRITICAL",
        "Gaz (Throttle) Sıfırda Değil",
        "Throttle Not Low",
        "Gaz çubuğu `min_check` (varsayılan 1050) üzerinde. Gazı en alta indirin veya Receiver sekmesinde endpoint kalibre edin.",
        "Throttle is above `min_check` (default 1050). Lower throttle stick or calibrate radio endpoints.",
    ),
    "ANGLE": ArmingFlagInfo(
        "ANGLE",
        8,
        "WARNING",
        "Drone Eğimli (Açı Limiti)",
        "Craft Not Level (Angle Limit)",
        "Drone `small_angle` (varsayılan 25°) üzerinde eğik duruyor. Düz zemine koyun veya ivmeölçeri (ACC) kalibre edin.",
        "Craft tilt exceeds `small_angle` (default 25°). Place on level ground or calibrate accelerometer.",
    ),
    "BOOTGRACE": ArmingFlagInfo(
        "BOOTGRACE",
        9,
        "INFO",
        "Açılış Bekleme Süresi",
        "Boot Grace Period",
        "FC açıldıktan sonraki ilk birkaç saniye güvenlik beklemesindedir; 3 saniye bekleyin.",
        "FC is still in boot grace period. Wait 2-3 seconds after power-up.",
    ),
    "NOPREARM": ArmingFlagInfo(
        "NOPREARM",
        10,
        "WARNING",
        "Prearm Anahtarı Basılı Değil",
        "Prearm Switch Not Active",
        "Modes sekmesinde PREARM tanımlı. Arm etmeden önce Prearm switch'ini aktif konuma getirin.",
        "PREARM mode is configured. Hold/enable the Prearm switch before arming.",
    ),
    "LOAD": ArmingFlagInfo(
        "LOAD",
        11,
        "CRITICAL",
        "Yüksek CPU Yükü",
        "System CPU Load Too High",
        "FC işlemci yükü %100'e yakın. PID loop frekansını düşürün (8kHz → 4kHz) veya gereksiz özellikleri kapatın.",
        "CPU load is too high. Lower PID loop frequency (e.g., 8kHz -> 4kHz) or disable unused features.",
    ),
    "CALIB": ArmingFlagInfo(
        "CALIB",
        12,
        "INFO",
        "Gyro Kalibrasyonu Sürüyor",
        "Gyro Calibrating",
        "Gyro kalibre edilirken drone'u tamamen sabit tutun.",
        "Keep the drone completely still while gyro calibration finishes.",
    ),
    "CLI": ArmingFlagInfo(
        "CLI",
        13,
        "INFO",
        "CLI Sekmesi Açık",
        "CLI Active",
        "Betaflight CLI açıkken güvenlik gereği arm engellenir. `exit` yazın veya USB'yi çıkarın.",
        "Arming is disabled while CLI is active. Type `exit` or disconnect USB.",
    ),
    "CMS": ArmingFlagInfo(
        "CMS",
        14,
        "INFO",
        "OSD Menüsü (CMS) Açık",
        "OSD Menu Active",
        "Gözlük OSD menüsü açık. Stick komutuyla CMS menüsünden çıkın.",
        "OSD CMS menu is open. Save and exit the OSD menu.",
    ),
    "BST": ArmingFlagInfo(
        "BST",
        15,
        "INFO",
        "BST Meşgul",
        "Blackbox / BST Busy",
        "Blackbox veya TBS BST veri yolu işlemi bitene kadar bekleyin.",
        "Wait for BST/Blackbox operation to complete.",
    ),
    "MSP": ArmingFlagInfo(
        "MSP",
        16,
        "INFO",
        "USB / Configurator Bağlı (MSP)",
        "MSP Connection Active",
        "Bilgisayara USB veya Configurator bağlıyken güvenlik için motorlar arm olmaz. USB kablosunu çıkarın.",
        "Configurator/USB MSP session is active. Unplug USB before arming.",
    ),
    "PARALYZE": ArmingFlagInfo(
        "PARALYZE",
        17,
        "CRITICAL",
        "Paralyze Modu Aktif",
        "Paralyze Mode Active",
        "Paralyze switch'i tetiklendi. Temizlemek için pili çıkarıp yeniden takın.",
        "Paralyze mode triggered. Power-cycle the aircraft to reset.",
    ),
    "GPS": ArmingFlagInfo(
        "GPS",
        18,
        "WARNING",
        "GPS Uydu Kilidi Bekleniyor",
        "Waiting for GPS Fix",
        "GPS Rescue aktif ve yeterli uydu kilidi yok (`gps_rescue_min_sats`). Açık alanda bekleyin.",
        "GPS Rescue requires satellite lock. Wait outdoors for GPS fix or check `gps_rescue_min_sats`.",
    ),
    "RESC": ArmingFlagInfo(
        "RESC",
        19,
        "WARNING",
        "GPS Rescue Anahtarı Açık",
        "GPS Rescue Switch Active",
        "Kumandada GPS Rescue switch'i aktif bırakılmış; normal uçuş konumuna alın.",
        "GPS Rescue mode switch is enabled. Turn off Rescue switch before arming.",
    ),
    "RPMFILTER": ArmingFlagInfo(
        "RPMFILTER",
        20,
        "CRITICAL",
        "Bidirectional DShot / RPM Filtre Hatası",
        "RPM Filter / ESC Telemetry Error",
        "Pil takılı değilse normaldir; pil takılıyken de görünüyorsa ESC Bluejay/BLHeli32 değil veya `dshot_bidir` desteklenmiyor.",
        "Normal without LiPo; if present with LiPo plugged in, verify ESC supports Bidirectional DShot or disable `dshot_bidir`.",
    ),
    "REBOOT_REQ": ArmingFlagInfo(
        "REBOOT_REQ",
        21,
        "WARNING",
        "Yeniden Başlatma Gerekli",
        "Reboot Required",
        "Değişikliklerin geçerli olması için pili çıkarıp takın veya CLI'da `save` çalıştırın.",
        "Power-cycle the FC or run `save` in CLI to complete configuration changes.",
    ),
    "DSHOT_BBANG": ArmingFlagInfo(
        "DSHOT_BBANG",
        22,
        "CRITICAL",
        "DShot Bitbang DMA Çakışması",
        "DShot Bitbang Failed",
        "`dshot_bitbang = AUTO` veya `OFF` deneyin; motor pinlerinde DMA çakışması var.",
        "DShot bitbang timer/DMA conflict. Try `set dshot_bitbang = AUTO` or `OFF`.",
    ),
    "ACC_CAL": ArmingFlagInfo(
        "ACC_CAL",
        23,
        "WARNING",
        "İvmeölçer Kalibre Edilmemiş",
        "Accelerometer Not Calibrated",
        "Setup sekmesinde 'Calibrate Accelerometer' çalıştırın (veya acro uçuyorsanız ACC kapatmayın ama kalibre edin).",
        "Run 'Calibrate Accelerometer' in Setup tab on a level surface.",
    ),
    "MOTOR_PROTO": ArmingFlagInfo(
        "MOTOR_PROTO",
        24,
        "CRITICAL",
        "Motor Protokolü Seçilmemiş",
        "Motor Protocol Disabled",
        "Motors sekmesinde ESC protokolü (örn. `DSHOT300` veya `DSHOT600`) seçili değil.",
        "No motor protocol selected. Set `motor_pwm_protocol = DSHOT300` or `DSHOT600`.",
    ),
    "ARM_SWITCH": ArmingFlagInfo(
        "ARM_SWITCH",
        25,
        "WARNING",
        "Arm Switch Açık Bırakılmış",
        "Arm Switch Engaged at Boot/Disarm",
        "Güvenlik gereği kumandadaki Arm anahtarı kapalı konumdayken tekrar açılmalıdır.",
        "Move the Arm switch to the DISARMED position, then arm again.",
    ),
}

_ALIASES: dict[str, str] = {
    "NO_GYRO": "NOGYRO",
    "BAD_RX_RECOVERY": "BADRX",
    "RUNAWAY_TAKEOFF": "RUNAWAY",
    "CRASH_DETECTED": "CRASH",
    "REBOOT_REQUIRED": "REBOOT_REQ",
    "DSHOT_BITBANG": "DSHOT_BBANG",
    "ACC_CALIBRATION": "ACC_CAL",
    "MOTOR_PROTOCOL": "MOTOR_PROTO",
}


FLIP_OVER_CHECKLIST: list[dict[str, str]] = [
    {
        "step": "1",
        "title_tr": "FC Kart Yönü Doğrulaması (Setup Sekmesi 3D Model)",
        "title_en": "FC Board Alignment Check (Setup Tab 3D Model)",
        "detail_tr": "Drone'u öne, sağa ve saat yönünde eğin; Betaflight Setup sekmesindeki 3D model birebir aynı yöne dönmelidir. Ters ise `board_align_yaw` (90/180/270) veya `board_align_roll/pitch` düzeltin.",
        "detail_en": "Tilt the quad forward, right, and yaw CW; the Setup tab 3D model must match exactly. Fix via `board_align_yaw` / `board_align_roll` if mismatched.",
    },
    {
        "step": "2",
        "title_tr": "Motor Sıralaması (Pervaneler SÖKÜLÜ!)",
        "title_en": "Motor Order Mapping (PROPS OFF!)",
        "detail_tr": "Pervaneler sökülüyken Motors sekmesinde 1-2-3-4 numaralı motorları tek tek döndürün. Sağ arka=1, Sağ ön=2, Sol arka=3, Sol ön=4 olmalıdır.",
        "detail_en": "With props REMOVED, spin motors 1-2-3-4 one by one in Motors tab: Rear-Right=1, Front-Right=2, Rear-Left=3, Front-Left=4.",
    },
    {
        "step": "3",
        "title_tr": "Motor Dönüş Yönü & `yaw_motors_reversed`",
        "title_en": "Motor Spin Direction & `yaw_motors_reversed`",
        "detail_tr": "Betaflight ayarı (Props In = `OFF`, Props Out = `ON`) ile fiziksel motor dönüş yönü birebir eşleşmelidir. Ters dönen motoru ESC Configurator (BLHeli/Bluejay) veya Motor Direction sihirbazıyla çevirin.",
        "detail_en": "Verify `yaw_motors_reversed` (`OFF`=Props In, `ON`=Props Out) matches actual physical motor spin direction.",
    },
    {
        "step": "4",
        "title_tr": "Pervane Kanat Yönü (Yüksek Kenar İçeri/Dışarı)",
        "title_en": "Propeller Blade Orientation (Leading Edge Check)",
        "detail_tr": "Her pervanenin yüksek (kalın/keskin) hücum kenarı motorun dönüş yönüne bakmalıdır. Çapraz iki motor aynı yönlü (CW/CCW) olmalıdır.",
        "detail_en": "Ensure the raised leading edge of each prop faces its motor's rotation direction, matching CW/CCW pairs diagonally.",
    },
]


def decode_arming_flags(raw_flags: str) -> list[ArmingFlagInfo]:
    """Decode space-separated Betaflight flag names or an integer/hex bitmask."""
    text = raw_flags.strip()
    if not text:
        return []

    results: list[ArmingFlagInfo] = []
    seen: set[str] = set()

    # Check if purely numeric (decimal or 0x hex bitmask)
    if text.lower().startswith("0x") or text.isdigit():
        try:
            mask = int(text, 16) if text.lower().startswith("0x") else int(text, 10)
            for info in ARMING_FLAG_DB.values():
                if mask & (1 << info.bit_index):
                    results.append(info)
                    seen.add(info.code)
            return results
        except ValueError:
            pass

    tokens = [tok.strip().upper() for tok in text.replace(",", " ").split() if tok.strip()]
    for tok in tokens:
        canonical = _ALIASES.get(tok, tok)
        if canonical in ARMING_FLAG_DB and canonical not in seen:
            results.append(ARMING_FLAG_DB[canonical])
            seen.add(canonical)
        elif canonical not in seen:
            results.append(
                ArmingFlagInfo(
                    canonical,
                    -1,
                    "INFO",
                    f"Bilinmeyen Arming Flag: {canonical}",
                    f"Unknown Arming Flag: {canonical}",
                    "Betaflight CLI `status` çıktısını ve Modes sekmesini kontrol edin.",
                    "Check Betaflight CLI `status` output and Modes tab.",
                )
            )
            seen.add(canonical)
    return results
