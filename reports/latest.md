# Günlük FPV Sorun & Çözüm Raporu (2027-01-02)

- **Üretim zamanı (UTC):** `2027-01-02T07:45:28Z`
- **Taranan toplam öğe:** `43`
- **Çözüm eşleşen vaka sayısı:** `5`
- **Aktif kaynaklar:** intofpv_rss (10), oscarliang_rss (10), bf_releases (10), elrs_releases (10), bf_issues (1), elrs_issues (2)
- **Atlanan / engellenen kaynaklar:** reddit_rss: HTTP Error 404: Not Found

---

## 1. Avatar mini 1S Lite, No OSD
- **Kaynak:** `intofpv_rss` | **Kural:** `AVATAR_OSD_VOLT` | **Araç:** `fpv-doctor` | **Skor:** `17`
- **Bağlantı:** https://intofpv.com/t-avatar-mini-1s-lite-no-osd
- **Teşhis (TR):** Walksnail / Avatar HD (39.44.18+) eksik MSP DisplayPort OSD, canvas (`53x20`) veya 2S ~4.8V voltaj okuma sorunu.
- **Önerilen CLI / Adımlar:**
```text
feature OSD
set osd_displayport_device = MSP
set vcd_video_system = HD
set osd_canvas_width = 53
set osd_canvas_height = 20
set voltage_meter_source = ADC
```
- **Topluluk Taslak Yanıtı (EN):**
  > On Avatar HD 39.44.18+, missing Betaflight OSD or ~4.8V readings usually come from missing MSP DisplayPort settings (`osd_displayport_device = MSP`, `vcd_video_system = HD`, `53x20` canvas) or non-ADC voltage metering. I built a free local browser tool that generates the exact CLI patch from your `diff all`: https://yagiz-eymen.github.io/fpv-toolkit/ (source: https://github.com/yagiz-eymen/fpv-toolkit).

## 2. Interference Backpack ecosystem
- **Kaynak:** `elrs_issues` | **Kural:** `ELRS4_EDGETX_MIGRATION` | **Araç:** `elrs-edgetx-migrator` | **Skor:** `16`
- **Bağlantı:** https://github.com/ExpressLRS/ExpressLRS/issues/3944
- **Teşhis (TR):** ELRS 4 / EdgeTX geçiş, Lua script sürüm kilidi (`loading channel`), SPI/1MB donanım uyumsuzluğu veya `model_id` / `tlm_ratio` sorunu.
- **Önerilen CLI / Adımlar:**
```text
python -m fpv_toolkit.cli migrator --sd-root E:\ --backup --target-elrs 4.2.0
python -m fpv_toolkit.cli migrator --check-hw "LiteRadio 3 Pro"
```
- **Topluluk Taslak Yanıtı (EN):**
  > Before jumping to ELRS 4.x, double-check SPI/1MB flash limits, back up EdgeTX `MODELS/*.yml`, and verify your `/SCRIPTS/TOOLS/` Lua script matches the TX major version (mismatched V3/V4 Lua causes 'loading channel' hangs). I put together a local browser/CLI migrator with `.zip` backup, `model_id` collision detection, and a compatibility table: https://yagiz-eymen.github.io/fpv-toolkit/ (https://github.com/yagiz-eymen/fpv-toolkit).

## 3. 2026.6.0-rc1
- **Kaynak:** `bf_releases` | **Kural:** `FIRMWARE_RELEASE_WATCH` | **Araç:** `fpv-toolkit` | **Skor:** `14`
- **Bağlantı:** https://github.com/betaflight/betaflight/releases/tag/2026.6.0-rc1
- **Teşhis (TR):** Yeni Betaflight veya ExpressLRS sürüm duyurusu — `fpv-toolkit` kural tablosu ve uyumluluk veritabanı için takip edilmeli.
- **Önerilen CLI / Adımlar:**
```text
# Release notlarını inceleyip gerekirse fpv_toolkit/doctor/rules.py veya compatibility.py güncelleyin.
```
- **Topluluk Taslak Yanıtı (EN):**
  > Tracking this release for `fpv-toolkit` rule and compatibility updates — always back up `diff all` and EdgeTX `MODELS/*.yml` before upgrading.

## 4. ExpressLRS 4.0.0-RC4
- **Kaynak:** `elrs_releases` | **Kural:** `ELRS4_EDGETX_MIGRATION` | **Araç:** `elrs-edgetx-migrator` | **Skor:** `14`
- **Bağlantı:** https://github.com/ExpressLRS/ExpressLRS/releases/tag/4.0.0-RC4
- **Teşhis (TR):** ELRS 4 / EdgeTX geçiş, Lua script sürüm kilidi (`loading channel`), SPI/1MB donanım uyumsuzluğu veya `model_id` / `tlm_ratio` sorunu.
- **Önerilen CLI / Adımlar:**
```text
python -m fpv_toolkit.cli migrator --sd-root E:\ --backup --target-elrs 4.2.0
python -m fpv_toolkit.cli migrator --check-hw "LiteRadio 3 Pro"
```
- **Topluluk Taslak Yanıtı (EN):**
  > Before jumping to ELRS 4.x, double-check SPI/1MB flash limits, back up EdgeTX `MODELS/*.yml`, and verify your `/SCRIPTS/TOOLS/` Lua script matches the TX major version (mismatched V3/V4 Lua causes 'loading channel' hangs). I put together a local browser/CLI migrator with `.zip` backup, `model_id` collision detection, and a compatibility table: https://yagiz-eymen.github.io/fpv-toolkit/ (https://github.com/yagiz-eymen/fpv-toolkit).

## 5. ExpressLRS V3.6.3
- **Kaynak:** `elrs_releases` | **Kural:** `ELRS4_EDGETX_MIGRATION` | **Araç:** `elrs-edgetx-migrator` | **Skor:** `14`
- **Bağlantı:** https://github.com/ExpressLRS/ExpressLRS/releases/tag/3.6.3
- **Teşhis (TR):** ELRS 4 / EdgeTX geçiş, Lua script sürüm kilidi (`loading channel`), SPI/1MB donanım uyumsuzluğu veya `model_id` / `tlm_ratio` sorunu.
- **Önerilen CLI / Adımlar:**
```text
python -m fpv_toolkit.cli migrator --sd-root E:\ --backup --target-elrs 4.2.0
python -m fpv_toolkit.cli migrator --check-hw "LiteRadio 3 Pro"
```
- **Topluluk Taslak Yanıtı (EN):**
  > Before jumping to ELRS 4.x, double-check SPI/1MB flash limits, back up EdgeTX `MODELS/*.yml`, and verify your `/SCRIPTS/TOOLS/` Lua script matches the TX major version (mismatched V3/V4 Lua causes 'loading channel' hangs). I put together a local browser/CLI migrator with `.zip` backup, `model_id` collision detection, and a compatibility table: https://yagiz-eymen.github.io/fpv-toolkit/ (https://github.com/yagiz-eymen/fpv-toolkit).

---
Web UI: https://yagiz-eymen.github.io/fpv-toolkit/ • GitHub: https://github.com/yagiz-eymen/fpv-toolkit
