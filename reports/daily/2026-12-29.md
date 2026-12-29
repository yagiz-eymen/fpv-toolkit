# Günlük FPV Sorun & Çözüm Raporu (2026-12-29)

- **Üretim zamanı (UTC):** `2026-12-29T08:03:59Z`
- **Taranan toplam öğe:** `43`
- **Çözüm eşleşen vaka sayısı:** `5`
- **Aktif kaynaklar:** intofpv_rss (10), oscarliang_rss (10), bf_releases (10), elrs_releases (10), bf_issues (2), elrs_issues (1)
- **Atlanan / engellenen kaynaklar:** reddit_rss: HTTP Error 404: Not Found

---

## 1. 2026.6.0-rc1
- **Kaynak:** `bf_releases` | **Kural:** `FIRMWARE_RELEASE_WATCH` | **Araç:** `fpv-toolkit` | **Skor:** `14`
- **Bağlantı:** https://github.com/betaflight/betaflight/releases/tag/2026.6.0-rc1
- **Teşhis (TR):** Yeni Betaflight veya ExpressLRS sürüm duyurusu — `fpv-toolkit` kural tablosu ve uyumluluk veritabanı için takip edilmeli.
- **Önerilen CLI / Adımlar:**
```text
# Release notlarını inceleyip gerekirse fpv_toolkit/doctor/rules.py veya compatibility.py güncelleyin.
```
- **Topluluk Taslak Yanıtı (EN):**
  > Tracking this release for `fpv-toolkit` rule and compatibility updates — always back up `diff all` and EdgeTX `MODELS/*.yml` before upgrading.

## 2. ExpressLRS 4.0.0-RC4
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

## 3. ExpressLRS V3.6.3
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

## 4. ExpressLRS 4.0.0-RC2
- **Kaynak:** `elrs_releases` | **Kural:** `FIRMWARE_RELEASE_WATCH` | **Araç:** `fpv-toolkit` | **Skor:** `14`
- **Bağlantı:** https://github.com/ExpressLRS/ExpressLRS/releases/tag/4.0.0-RC2
- **Teşhis (TR):** Yeni Betaflight veya ExpressLRS sürüm duyurusu — `fpv-toolkit` kural tablosu ve uyumluluk veritabanı için takip edilmeli.
- **Önerilen CLI / Adımlar:**
```text
# Release notlarını inceleyip gerekirse fpv_toolkit/doctor/rules.py veya compatibility.py güncelleyin.
```
- **Topluluk Taslak Yanıtı (EN):**
  > Tracking this release for `fpv-toolkit` rule and compatibility updates — always back up `diff all` and EdgeTX `MODELS/*.yml` before upgrading.

## 5. DJO O4 Pro / Lite Camera Switch
- **Kaynak:** `intofpv_rss` | **Kural:** `O4_LITE_JELLO` | **Araç:** `blackbox-tuner` | **Skor:** `13`
- **Bağlantı:** https://intofpv.com/t-djo-o4-pro-lite-camera-switch
- **Teşhis (TR):** DJI O4 Lite 100–350 Hz jello/titreşim bandı şüphesi. Fiziksel izolasyon (TPU/silikon + ND8/16, 1/100 shutter) ve Blackbox FFT notch ayarı gerekir.
- **Önerilen CLI / Adımlar:**
```text
python -m fpv_toolkit.cli blackbox --log-file flight.csv
# TPU yumuşak montaj + ND8/ND16 filtre (1/100–1/120 shutter) + guardrailed dyn_notch ayarı
```
- **Topluluk Taslak Yanıtı (EN):**
  > O4 Lite jello typically lives in the 100–350 Hz vibration band. Soft-mounting the camera plus an ND filter (1/100–1/120 shutter) addresses it physically, and Blackbox FFT helps dial in `dyn_notch_min_hz`/`max_hz`. You can run a local in-browser FFT check (zero uploads) here: https://yagiz-eymen.github.io/fpv-toolkit/ (MIT: https://github.com/yagiz-eymen/fpv-toolkit).

---
Web UI: https://yagiz-eymen.github.io/fpv-toolkit/ • GitHub: https://github.com/yagiz-eymen/fpv-toolkit
