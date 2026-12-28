# Günlük FPV Sorun & Çözüm Raporu (2026-12-28)

- **Üretim zamanı (UTC):** `2026-12-28T08:24:28Z`
- **Taranan toplam öğe:** `33`
- **Çözüm eşleşen vaka sayısı:** `5`
- **Aktif kaynaklar:** oscarliang_rss (10), bf_releases (10), elrs_releases (10), bf_issues (2), elrs_issues (1)
- **Atlanan / engellenen kaynaklar:** intofpv_rss: not well-formed (invalid token): line 1, column 140; reddit_rss: HTTP Error 404: Not Found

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

## 5. 2026.12.2
- **Kaynak:** `bf_releases` | **Kural:** `BF_2026_GPS_BUG` | **Araç:** `fpv-doctor` | **Skor:** `12`
- **Bağlantı:** https://github.com/betaflight/betaflight/releases/tag/2026.12.2
- **Teşhis (TR):** Betaflight GPS / 2026.12.x çökme veya GPS Rescue yapılandırma riski tespit edildi. `fpv-doctor` ile `diff all` kontrolü yapılıp yamalı sürüm doğrulanmalı.
- **Önerilen CLI / Adımlar:**
```text
python -m fpv_toolkit.cli doctor --diff-file diff_all.txt
# Yamalı Betaflight hotfix sürümüne geçin; testte geçici olarak: feature -GPS
```
- **Topluluk Taslak Yanıtı (EN):**
  > Heads up on Betaflight 2026.12.x GPS setups: make sure you are on the patched point release and keep a `diff all` backup before changing UART/GPS settings. You can quickly sanity-check your `diff all` locally in the browser with FPV Doctor (https://yagiz-eymen.github.io/fpv-toolkit/, MIT repo: https://github.com/yagiz-eymen/fpv-toolkit).

---
Web UI: https://yagiz-eymen.github.io/fpv-toolkit/ • GitHub: https://github.com/yagiz-eymen/fpv-toolkit
