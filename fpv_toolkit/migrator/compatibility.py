"""ELRS 4.x hardware compatibility database."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HardwareCompatibility:
    """ELRS 4.x compatibility entry for a transmitter, module, or receiver."""

    key: str
    name: str
    category: str  # transmitter | receiver | aio | module
    mcu_or_link: str
    elrs4_status: str  # SUPPORTED | INCOMPATIBLE | CAUTION
    recommended_lua: str
    notes_tr: str
    notes_en: str


ELRS4_HARDWARE_DB: list[HardwareCompatibility] = [
    HardwareCompatibility(
        key="radiomaster-pocket",
        name="RadioMaster Pocket (Internal ELRS 2.4GHz)",
        category="transmitter",
        mcu_or_link="ESP32 + SX1280",
        elrs4_status="SUPPORTED",
        recommended_lua="elrsV4.lua (ELRS 4.x) / elrsV3.lua (ELRS 3.x)",
        notes_tr="ELRS 4.x tam destekli. Geçiş öncesi EdgeTX `MODELS/*.yml` ve `model_id` haritasını yedekleyin; eski Lua V3 kalırsa 'loading channel' ekranında donar.",
        notes_en="Fully supported on ELRS 4.x. Back up `MODELS/*.yml` & `model_id` map first and replace `elrsV3.lua` with `elrsV4.lua`.",
    ),
    HardwareCompatibility(
        key="radiomaster-gx10",
        name="RadioMaster GX10",
        category="transmitter",
        mcu_or_link="Dual-band / ESP32",
        elrs4_status="SUPPORTED",
        recommended_lua="elrsV4.lua",
        notes_tr="Yeni EdgeTX renkli dokunmatik arayüz; `AETR` kanal sırası ve CH5 Arm mikseri doğrulaması önerilir.",
        notes_en="EdgeTX touchscreen radio; verify `AETR` channel order and CH5 arm switch setup.",
    ),
    HardwareCompatibility(
        key="radiomaster-gx12",
        name="RadioMaster GX12 (Gemini Xrossband)",
        category="transmitter",
        mcu_or_link="LR1121 Dual-Band 2.4GHz + 900MHz",
        elrs4_status="SUPPORTED",
        recommended_lua="elrsV4.lua",
        notes_tr="Gemini Xrossband için alıcı ve kumandada uyumlu ELRS 3.5+/4.x sürümü ve güncel `elrsV4.lua` kullanın.",
        notes_en="Requires matching ELRS 3.5+/4.x and `elrsV4.lua` for Gemini Xrossband dual-band operation.",
    ),
    HardwareCompatibility(
        key="radiomaster-tx15-max",
        name="RadioMaster TX15 / TX15 Max",
        category="transmitter",
        mcu_or_link="ESP32 Internal ELRS",
        elrs4_status="SUPPORTED",
        recommended_lua="elrsV4.lua",
        notes_tr="Yazılımsal olarak ELRS 4 tam destekli. Donanım QA notu: erken seri güç tuşunda takılı kalma/bootloop şikâyetleri görüldüğü için güç tuşunu fiziksel test edin.",
        notes_en="Software fully supports ELRS 4. Hardware QA note: inspect power button tactile return on early batches.",
    ),
    HardwareCompatibility(
        key="jumper-t15",
        name="Jumper T15",
        category="transmitter",
        mcu_or_link="ESP32 Internal ELRS",
        elrs4_status="SUPPORTED",
        recommended_lua="elrsV4.lua",
        notes_tr="ELRS 4 destekli. PC'ye bağlanmıyorsa veri hatlı USB-C kablosu kullanın ve EdgeTX ekranından 'USB Serial / Storage' modunu seçin.",
        notes_en="ELRS 4 supported. If PC does not detect the radio, verify data USB-C cable and EdgeTX USB mode selection.",
    ),
    HardwareCompatibility(
        key="betafpv-literadio-3-pro",
        name="BetaFPV LiteRadio 3 Pro (Built-in ELRS / CC2500)",
        category="transmitter",
        mcu_or_link="Custom STM32/ESP / 1MB Flash or SPI",
        elrs4_status="CAUTION",
        recommended_lua="LiteRadio Configurator / ELRS 3.x",
        notes_tr="DİKKAT: LiteRadio 3 Pro üretici özel firmware'i veya eski SPI/1MB flash sınırına takılabilir. ELRS 4.x doğrudan flashlamadan önce donanım revizyonunu doğrulayın.",
        notes_en="CAUTION: LiteRadio 3 Pro may use custom/1MB-limited hardware. Verify exact UART target support before attempting ELRS 4.x.",
    ),
    HardwareCompatibility(
        key="spi-1mb-flash-rx",
        name="SPI ELRS / 1MB Flash AIO Flight Controllers (e.g. F411 SPI)",
        category="aio",
        mcu_or_link="Betaflight SPI SX1280 / 1MB Flash",
        elrs4_status="INCOMPATIBLE",
        recommended_lua="elrsV3.lua (ELRS 3.x TX uyumluluk modu)",
        notes_tr="UYUMSUZ: Betaflight dahili SPI ELRS alıcıları ve 1MB flash hedefleri ELRS 4.x çalıştırmaz. TX modülü ELRS 4'e geçerse SPI whoop ile bağlantı kesilebilir; harici UART ELRS alıcıya geçin veya 3.x'te kalın.",
        notes_en="INCOMPATIBLE: Betaflight SPI ELRS and 1MB flash targets cannot run ELRS 4.x. Keep TX on 3.x or add an external UART ELRS receiver.",
    ),
    HardwareCompatibility(
        key="betafpv-matrix-1s-5in1-ii",
        name="BetaFPV Matrix 1S 5in1 II AIO (Serial ELRS)",
        category="aio",
        mcu_or_link="Serial UART ELRS (ESP8285/ESP32)",
        elrs4_status="SUPPORTED",
        recommended_lua="elrsV4.lua",
        notes_tr="Serial UART tabanlı Matrix 1S 5in1 II ELRS 4.x ile uyumludur; Betaflight `serialrx_provider = CRSF` ve `feature TELEMETRY` doğrulayın.",
        notes_en="Serial UART ELRS on Matrix 1S 5in1 II supports ELRS 4.x; verify `serialrx_provider = CRSF` and `feature TELEMETRY`.",
    ),
    HardwareCompatibility(
        key="happymodel-ep-rp-uart",
        name="Happymodel EP1/EP2 & RadioMaster RP1/RP2/RP3 UART RX",
        category="receiver",
        mcu_or_link="ESP8285 / ESP32 UART CRSF",
        elrs4_status="SUPPORTED",
        recommended_lua="elrsV4.lua",
        notes_tr="Tüm harici UART CRSF ELRS alıcıları ELRS 4.x'i destekler; TX ve RX ana sürümünü (4.x ↔ 4.x) eşleştirin.",
        notes_en="External UART CRSF receivers support ELRS 4.x; keep TX and RX on matching major versions (4.x <-> 4.x).",
    ),
]


def check_hardware_compatibility(query: str) -> list[HardwareCompatibility]:
    """Search ELRS 4 hardware compatibility database by keyword or device name."""
    q = query.strip().lower()
    if not q:
        return list(ELRS4_HARDWARE_DB)
    tokens = [t for t in q.replace("-", " ").split() if t]
    matches: list[HardwareCompatibility] = []
    for item in ELRS4_HARDWARE_DB:
        haystack = f"{item.key} {item.name} {item.category} {item.mcu_or_link} {item.notes_en} {item.notes_tr}".lower()
        if all(tok in haystack for tok in tokens):
            matches.append(item)
    if not matches:
        for item in ELRS4_HARDWARE_DB:
            haystack = f"{item.key} {item.name} {item.mcu_or_link}".lower()
            if any(tok in haystack for tok in tokens):
                matches.append(item)
    return matches
