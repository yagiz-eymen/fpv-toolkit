# FPV Toolkit (`fpv-doctor` • `blackbox-tuner` • `elrs-edgetx-migrator`)

[![CI](https://github.com/yagiz-eymen/fpv-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/yagiz-eymen/fpv-toolkit/actions/workflows/ci.yml)
[![Deploy GitHub Pages](https://github.com/yagiz-eymen/fpv-toolkit/actions/workflows/pages.yml/badge.svg)](https://github.com/yagiz-eymen/fpv-toolkit/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Canlı Web Arayüzü (GitHub Pages):** https://yagiz-eymen.github.io/fpv-toolkit/

2026 FPV saha sorunlarını deterministik kurallar, tarayıcı içi sinyal işleme (Radix-2 FFT) ve sıfır-bağımlılık Python CLI ile çözen modüler açık kaynak araç paketi. Tüm veriler yerelde işlenir; hiçbir log veya yapılandırma dosyası sunucuya gönderilmez.

---

## İçerdiği 3 Araç

### 1. FPV Doctor & Auto-Fixer (`fpv-doctor`)
- **Betaflight `diff all` / `dump` Ayrıştırıcı + WebSerial Canlı Bağlantı:** Tarayıcıdan (`navigator.serial`) veya CLI üzerinden uçuş kontrolcüsü ayarlarını analiz eder.
- **Betaflight `2026.12.x` GPS Çökme Bug'ı & Legacy Gyro (`MPU6500`) Denetimi:** Bilinen GPS crash PSA uyarısını yakalar, `MPU6500` için güvenli dinamik LPF sınırlarını önerir.
- **Walksnail / Fat Shark Avatar HD (`39.44.18+`) OSD & 2S `~4.8V` Yaması:** Eksik MSP DisplayPort OSD (`osd_displayport_device = MSP`, `vcd_video_system = HD`, `53x20` canvas) ve 2S sabit ~4.8V voltaj okuma hatası (`voltage_meter_source = ADC`) için güvenli CLI yaması üretir.
- **Analog & Dijital VTX Termal / PitMode Denetimi:** `vtx_pit_mode = ON`, `25mW` kilitleri ve masaüstü ısınmasına karşı `vtx_low_power_disarm = ON` yaması uygular.
- **`arming_disable_flags` Türkçe/İngilizce Çözümleyici & 60 sn Kalkışta Takla Kontrolü:** İsim veya hex/bitmask flag'lerini çözer, interaktif 4 adımlı takla önleme kontrol listesi sunar.
- **Windows Zero-Zadig STM32 / VCP / DFU Teşhisi:** Salt-okunur PowerShell (`scripts/windows_zero_zadig_diag.ps1`) ve Python tarayıcısıyla `VID_0483&PID_DF11` (`WinUSB` vs `STTub30`) çakışmalarını güvenli şekilde raporlar.

### 2. Explainable Blackbox & O4 Lite Jello Tuning Asistanı (`blackbox-tuner`)
- **`.csv` / `.bbl` / `.bfl` Analiz Motoru:** Saf Python ve tarayıcı içi JS Cooley-Tukey Radix-2 FFT + Welch PSD.
- **DJI O4 Lite 100–350 Hz Jello Bandı Dedektörü:** Rolling-shutter jello rezonans bandını propwash (`20–100 Hz`), D-term ısınma riski (`>150 Hz`) ve stick bounceback aşımından ayırır.
- **Sınırlandırılmış (Guardrailed) CLI Üretici:** Üretilen tüm `dyn_notch_*`, `gyro_lpf1_*`, `dterm_lpf1_*` ve `simplified_*` parametrelerini güvenli uçuş sınırları içinde tutar.

### 3. ELRS 4 & EdgeTX Güvenli Göç Asistanı (`elrs-edgetx-migrator`)
- **EdgeTX SD Kart (`MODELS/*.yml`) Tarayıcı & Zaman Damgalı `.zip` Tam Yedekleyici:** İşlem öncesi `MODELS/`, `RADIO/` ve `SCRIPTS/TOOLS/` klasörlerini tek tıkla yedekler.
- **`model_id` (Model Match) Çakışma & BNF `tlm_ratio` / Kanal Sırası Denetimi:** Aynı `modelId` kullanan modelleri, `tlm_ratio = OFF` kaynaklı telemetri kayıplarını ve `AETR`/`TAER` uyumsuzluklarını yakalar.
- **ELRS 4 Donanım Uyumluluk Veritabanı:** `LiteRadio 3 Pro`, `SPI / 1MB Flash`, `RadioMaster Pocket`, `GX10`, `GX12`, `TX15 Max`, `Jumper T15`, `BetaFPV Matrix 1S 5in1 II` vb.
- **ELRS Lua Sürüm Denetleyici:** `elrsV3.lua` vs `elrsV4.lua` uyuşmazlığını (`'loading channel'` donması) tespit eder ve uyumlu resmi Lua script'ini kurar.

---

## Kurulum & CLI Kullanımı

Python 3.10+ ile harici bağımlılık gerekmeden çalışır:

```bash
git clone https://github.com/yagiz-eymen/fpv-toolkit.git
cd fpv-toolkit
pip install -e .
```

### Örnek Komutlar

```bash
# 1) FPV Doctor: diff all analizi + arming flags + Windows Zero-Zadig USB taraması
python -m fpv_toolkit.cli doctor --diff-file my_diff.txt --avatar-fw 39.44.18 --is-2s
python -m fpv_toolkit.cli doctor --arming-flags "RXLOSS THROTTLE MSP"
python -m fpv_toolkit.cli doctor --windows-usb

# 2) Blackbox & O4 Lite Jello Tuner: gerçek log veya sentetik demo analizi
python -m fpv_toolkit.cli blackbox --log-file flight.csv
python -m fpv_toolkit.cli blackbox --synthetic o4_jello

# 3) ELRS 4 & EdgeTX Migrator: tam ZIP yedek + denetim + donanım sorgusu
python -m fpv_toolkit.cli migrator --sd-root E:\ --backup --target-elrs 4.2.0
python -m fpv_toolkit.cli migrator --check-hw "LiteRadio 3 Pro"
```

---

## Testler

```bash
# Python birim + CLI testleri
python -m unittest discover -s tests -v

# Tarayıcı JS motorları (Node.js 22+)
node --test tests/web_engines.test.mjs
```

---

## Bulut Otomasyonu & Google Drive Senkronizasyonu (Bilgisayar Kapalıyken Çalışır)

- **GitHub Actions Günlük Tarayıcı (`.github/workflows/daily-fpv-scout.yml`):** Her gün `07:00 UTC` (`10:00 Europe/Istanbul`) tarihinde IntoFPV RSS, Oscar Liang RSS, Betaflight/ExpressLRS sürümleri & açık issue'ları ve (erişilebilirse) Reddit akışını düşük kota sınırlarıyla (`max-items=5`) tarar. Eşleşen vakaları `reports/latest.md`, `reports/latest.json` ve `reports/daily/YYYY-MM-DD.md` dosyalarına yazar ve GitHub Actions Summary sekmesinde yayınlar.
- **Google Drive Yedeği & Apps Script Senkronu:** `scripts/google_apps_script_drive_sync.gs` betiği, GitHub'daki `reports/latest.md` çıktısını her sabah bilgisayar kapalıyken bile doğrudan Google Drive klasörünüze (`FPV-Toolkit-Cloud-Automation`) aktarır (GitHub'a hiçbir OAuth sırrı koymaya gerek kalmaz).
- **Yerel Komut:**
```bash
python -m fpv_toolkit.cli scout --out-dir reports --max-items 5
```
- **Opsiyonel Düşük Kotalı AI Notu:** `GEMINI_API_KEY` tanımlanırsa `--use-gemini` ile en fazla 3 vakaya kısa Türkçe not eklenir (`gemini-2.5-flash-lite`, `maxOutputTokens: 220`); anahtar yoksa tamamen deterministik/ücretsiz çalışır.

---

## Güvenlik Notu
Bu araç yalnızca teşhis ve öneri amaçlıdır. Üretilen Betaflight CLI yamalarını uygulamadan önce daima `diff all` yedeği alın, tezgah/USB testlerinde pervaneleri sökün ve değişiklik sonrası kısa bir hover testiyle motor sıcaklıklarını doğrulayın.
