"""Low-quota daily FPV community problem scout & solution generator (stdlib-only).

Fetches recent public FPV troubleshooting threads/releases (IntoFPV, Oscar Liang,
Betaflight & ExpressLRS releases/issues, optional best-effort Reddit RSS),
classifies solvable problems using deterministic rules mapped to `fpv-toolkit`,
and writes a concise daily Markdown + JSON report.
"""

from __future__ import annotations

import html
import json
import os
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_MAX_PER_SOURCE = 10
DEFAULT_MAX_SOLVED = 5
HTTP_TIMEOUT_SEC = 12
USER_AGENT = "fpv-toolkit-cloud-scout/0.1 (+https://github.com/yagiz-eymen/fpv-toolkit)"
WEB_APP_URL = "https://yagiz-eymen.github.io/fpv-toolkit/"
REPO_URL = "https://github.com/yagiz-eymen/fpv-toolkit"


@dataclass
class ScoutItem:
    """Normalized item fetched from a public FPV feed or API."""

    source: str
    title: str
    url: str
    published: str = ""
    summary: str = ""


@dataclass
class SolvedCase:
    """Matched FPV problem paired with a deterministic toolkit solution."""

    source: str
    title: str
    url: str
    published: str
    rule_id: str
    tool_name: str
    score: int
    diagnosis_tr: str
    cli_or_steps: list[str]
    draft_reply_en: str
    ai_note_tr: str = ""


@dataclass
class DailyScoutReport:
    """Complete output of a daily cloud scout run."""

    generated_utc: str
    total_fetched: int
    solved_cases: list[SolvedCase] = field(default_factory=list)
    skipped_sources: list[str] = field(default_factory=list)
    sources_ok: list[str] = field(default_factory=list)


_TAG_RE = re.compile(r"<[^>]+>")


def _clean_text(raw: str, max_len: int = 360) -> str:
    txt = html.unescape(_TAG_RE.sub(" ", raw or ""))
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) > max_len:
        return txt[: max_len - 3].rstrip() + "..."
    return txt


def parse_rss_feed(xml_bytes: bytes, source_name: str, limit: int = DEFAULT_MAX_PER_SOURCE) -> list[ScoutItem]:
    """Parse an RSS 2.0 XML payload into `ScoutItem` records."""
    root = ET.fromstring(xml_bytes)
    items: list[ScoutItem] = []
    for elem in root.findall(".//item")[:limit]:
        title = _clean_text(elem.findtext("title") or "", 180)
        link = (elem.findtext("link") or "").strip()
        pub = (elem.findtext("pubDate") or "").strip()
        desc = _clean_text(elem.findtext("description") or "", 400)
        if title and link:
            items.append(ScoutItem(source=source_name, title=title, url=link, published=pub, summary=desc))
    return items


def parse_atom_feed(xml_bytes: bytes, source_name: str, limit: int = DEFAULT_MAX_PER_SOURCE) -> list[ScoutItem]:
    """Parse an Atom XML payload into `ScoutItem` records."""
    root = ET.fromstring(xml_bytes)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entries = root.findall("a:entry", ns) or root.findall("entry")
    items: list[ScoutItem] = []
    for entry in entries[:limit]:
        title = _clean_text(
            entry.findtext("a:title", namespaces=ns) or entry.findtext("title") or "",
            180,
        )
        link_el = entry.find("a:link[@rel='alternate']", ns)
        if link_el is None:
            link_el = entry.find("a:link", ns)
        if link_el is None:
            link_el = entry.find("link")
        url = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
        pub = (
            entry.findtext("a:updated", namespaces=ns)
            or entry.findtext("a:published", namespaces=ns)
            or entry.findtext("updated")
            or ""
        ).strip()
        summary = _clean_text(
            entry.findtext("a:content", namespaces=ns)
            or entry.findtext("a:summary", namespaces=ns)
            or entry.findtext("content")
            or "",
            400,
        )
        if title and url:
            items.append(ScoutItem(source=source_name, title=title, url=url, published=pub, summary=summary))
    return items


def parse_github_issues_json(raw_bytes: bytes, source_name: str, limit: int = DEFAULT_MAX_PER_SOURCE) -> list[ScoutItem]:
    """Parse GitHub REST issues JSON, skipping pull requests."""
    data = json.loads(raw_bytes.decode("utf-8", errors="replace"))
    if not isinstance(data, list):
        return []
    items: list[ScoutItem] = []
    for obj in data:
        if not isinstance(obj, dict) or "pull_request" in obj:
            continue
        title = _clean_text(str(obj.get("title") or ""), 180)
        url = str(obj.get("html_url") or "").strip()
        pub = str(obj.get("created_at") or "").strip()
        body = _clean_text(str(obj.get("body") or ""), 400)
        if title and url:
            items.append(ScoutItem(source=source_name, title=title, url=url, published=pub, summary=body))
        if len(items) >= limit:
            break
    return items


def _http_get(url: str, *, github_api: bool = False) -> bytes:
    headers = {"User-Agent": USER_AGENT}
    if github_api:
        headers["Accept"] = "application/vnd.github+json"
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SEC) as resp:
        return resp.read()


def _offline_sample_items() -> list[ScoutItem]:
    return [
        ScoutItem(
            source="intofpv_rss",
            title="Walksnail Avatar HD 39.44.18 missing Betaflight OSD and 2S reads 4.8V",
            url="https://intofpv.com/example-avatar-osd",
            published="2026-12-27T06:00:00Z",
            summary="After updating Avatar HD to 39.44.18 my OSD canvas disappeared and voltage stays at 4.8V on 2S.",
        ),
        ScoutItem(
            source="reddit_rss",
            title="Meteor75 Pro O4 Lite jello vibration gets worse in wind",
            url="https://www.reddit.com/r/fpv/example-o4-jello",
            published="2026-12-27T06:15:00Z",
            summary="Seeing heavy rolling shutter jello in the 180-250 Hz range on my O4 Lite whoop.",
        ),
        ScoutItem(
            source="intofpv_rss",
            title="LiteRadio 3 Pro ELRS 4 Lua stuck on loading channel & model_id issue",
            url="https://intofpv.com/example-elrs4-lua",
            published="2026-12-27T06:30:00Z",
            summary="Upgraded TX module to ExpressLRS 4.2 and now Lua script hangs on loading channel.",
        ),
        ScoutItem(
            source="bf_issues",
            title="Betaflight 2026.12.0 GPS rescue FC crash investigation",
            url="https://github.com/betaflight/betaflight/issues/example",
            published="2026-12-27T07:00:00Z",
            summary="Crash reported when GPS feature is enabled on 2026.12.0 release.",
        ),
        ScoutItem(
            source="oscarliang_rss",
            title="Fix Betaflight USB DFU driver issues without Zadig breaking VCP",
            url="https://oscarliang.com/example-dfu",
            published="2026-12-27T07:10:00Z",
            summary="STM32 bootloader DFU mode shows wrong driver instead of WinUSB.",
        ),
    ]


def fetch_all_sources(
    max_per_source: int = DEFAULT_MAX_PER_SOURCE,
    *,
    offline_sample: bool = False,
) -> tuple[list[ScoutItem], list[str], list[str]]:
    """Fetch public FPV sources gracefully within strict request limits."""
    if offline_sample:
        return _offline_sample_items(), ["offline_sample"], []

    sources: list[tuple[str, str, str]] = [
        ("intofpv_rss", "rss", "https://intofpv.com/syndication.php?limit=12"),
        ("oscarliang_rss", "rss", "https://oscarliang.com/feed/"),
        ("bf_releases", "atom", "https://github.com/betaflight/betaflight/releases.atom"),
        ("elrs_releases", "atom", "https://github.com/ExpressLRS/ExpressLRS/releases.atom"),
        ("bf_issues", "gh_issues", "https://api.github.com/repos/betaflight/betaflight/issues?state=open&per_page=8"),
        ("elrs_issues", "gh_issues", "https://api.github.com/repos/ExpressLRS/ExpressLRS/issues?state=open&per_page=8"),
        ("reddit_rss", "atom", "https://www.reddit.com/r/fpv/.rss"),
    ]

    all_items: list[ScoutItem] = []
    ok_sources: list[str] = []
    skipped_sources: list[str] = []

    for name, kind, url in sources:
        try:
            raw = _http_get(url, github_api=(kind == "gh_issues"))
            if kind == "rss":
                parsed = parse_rss_feed(raw, name, limit=max_per_source)
            elif kind == "atom":
                parsed = parse_atom_feed(raw, name, limit=max_per_source)
            else:
                parsed = parse_github_issues_json(raw, name, limit=max_per_source)
            all_items.extend(parsed)
            ok_sources.append(f"{name} ({len(parsed)})")
        except (urllib.error.HTTPError, urllib.error.URLError, ET.ParseError, TimeoutError, ValueError, OSError) as exc:
            skipped_sources.append(f"{name}: {exc}")

    return all_items, ok_sources, skipped_sources


PROBLEM_RULES: list[dict[str, Any]] = [
    {
        "id": "BF_2026_GPS_BUG",
        "tool": "fpv-doctor",
        "keywords": ["2026.12", "gps crash", "gps rescue", "gps bug", "gps", "magnetometer", "baro"],
        "must_any": ["gps", "2026.12", "rescue"],
        "base_score": 10,
        "diagnosis_tr": "Betaflight GPS / 2026.12.x çökme veya GPS Rescue yapılandırma riski tespit edildi. `fpv-doctor` ile `diff all` kontrolü yapılıp yamalı sürüm doğrulanmalı.",
        "cli_or_steps": [
            "python -m fpv_toolkit.cli doctor --diff-file diff_all.txt",
            "# Yamalı Betaflight hotfix sürümüne geçin; testte geçici olarak: feature -GPS",
        ],
        "draft_reply_en": (
            "Heads up on Betaflight 2026.12.x GPS setups: make sure you are on the patched point release and keep a `diff all` backup before changing UART/GPS settings. "
            f"You can quickly sanity-check your `diff all` locally in the browser with FPV Doctor ({WEB_APP_URL}, MIT repo: {REPO_URL})."
        ),
    },
    {
        "id": "AVATAR_OSD_VOLT",
        "tool": "fpv-doctor",
        "keywords": ["avatar", "walksnail", "fat shark", "fatshark", "39.44", "displayport", "canvas", "4.8v", "missing osd", "no osd"],
        "must_any": ["avatar", "walksnail", "fat shark", "fatshark", "displayport", "4.8v", "39.44"],
        "base_score": 11,
        "diagnosis_tr": "Walksnail / Avatar HD (39.44.18+) eksik MSP DisplayPort OSD, canvas (`53x20`) veya 2S ~4.8V voltaj okuma sorunu.",
        "cli_or_steps": [
            "feature OSD",
            "set osd_displayport_device = MSP",
            "set vcd_video_system = HD",
            "set osd_canvas_width = 53",
            "set osd_canvas_height = 20",
            "set voltage_meter_source = ADC",
        ],
        "draft_reply_en": (
            "On Avatar HD 39.44.18+, missing Betaflight OSD or ~4.8V readings usually come from missing MSP DisplayPort settings (`osd_displayport_device = MSP`, `vcd_video_system = HD`, `53x20` canvas) or non-ADC voltage metering. "
            f"I built a free local browser tool that generates the exact CLI patch from your `diff all`: {WEB_APP_URL} (source: {REPO_URL})."
        ),
    },
    {
        "id": "O4_LITE_JELLO",
        "tool": "blackbox-tuner",
        "keywords": ["o4 lite", "o4", "jello", "meteor75", "rolling shutter", "nd filter", "vibration", "100-350"],
        "must_any": ["o4", "jello", "rolling shutter"],
        "base_score": 11,
        "diagnosis_tr": "DJI O4 Lite 100–350 Hz jello/titreşim bandı şüphesi. Fiziksel izolasyon (TPU/silikon + ND8/16, 1/100 shutter) ve Blackbox FFT notch ayarı gerekir.",
        "cli_or_steps": [
            "python -m fpv_toolkit.cli blackbox --log-file flight.csv",
            "# TPU yumuşak montaj + ND8/ND16 filtre (1/100–1/120 shutter) + guardrailed dyn_notch ayarı",
        ],
        "draft_reply_en": (
            "O4 Lite jello typically lives in the 100–350 Hz vibration band. Soft-mounting the camera plus an ND filter (1/100–1/120 shutter) addresses it physically, and Blackbox FFT helps dial in `dyn_notch_min_hz`/`max_hz`. "
            f"You can run a local in-browser FFT check (zero uploads) here: {WEB_APP_URL} (MIT: {REPO_URL})."
        ),
    },
    {
        "id": "BLACKBOX_PID_TUNING",
        "tool": "blackbox-tuner",
        "keywords": ["blackbox", "propwash", "bounceback", "d-term", "dterm", "oscillation", "hot motor", "pid", "filter", "tuning", "notch"],
        "must_any": ["blackbox", "propwash", "bounceback", "d-term", "dterm", "pid", "notch", "oscillation"],
        "base_score": 9,
        "diagnosis_tr": "PID / filtre / Blackbox tuning problemi (propwash 20–100 Hz, D-term ısınma >150 Hz veya stick bounceback).",
        "cli_or_steps": [
            "python -m fpv_toolkit.cli blackbox --log-file flight.csv",
            "# Guardrailed `dyn_notch_*` ve `simplified_dterm_filter_multiplier` CLI diff çıktısını test edin.",
        ],
        "draft_reply_en": (
            "A quick Blackbox FFT check usually separates 20–100 Hz propwash from high-frequency D-term noise heating up the motors. "
            f"If you have a CSV log, this free local browser analyzer prints plain-language findings and a guardrailed Betaflight CLI diff: {WEB_APP_URL} ({REPO_URL})."
        ),
    },
    {
        "id": "ELRS4_EDGETX_MIGRATION",
        "tool": "elrs-edgetx-migrator",
        "keywords": ["elrs 4", "elrs", "expresslrs", "loading channel", "lua", "model_id", "model match", "literadio", "spi", "edgetx", "pocket", "gx10", "gx12", "t15", "tlm_ratio", "telemetry"],
        "must_any": ["elrs", "expresslrs", "edgetx", "lua", "literadio", "model_id"],
        "base_score": 10,
        "diagnosis_tr": "ELRS 4 / EdgeTX geçiş, Lua script sürüm kilidi (`loading channel`), SPI/1MB donanım uyumsuzluğu veya `model_id` / `tlm_ratio` sorunu.",
        "cli_or_steps": [
            "python -m fpv_toolkit.cli migrator --sd-root E:\\ --backup --target-elrs 4.2.0",
            "python -m fpv_toolkit.cli migrator --check-hw \"LiteRadio 3 Pro\"",
        ],
        "draft_reply_en": (
            "Before jumping to ELRS 4.x, double-check SPI/1MB flash limits, back up EdgeTX `MODELS/*.yml`, and verify your `/SCRIPTS/TOOLS/` Lua script matches the TX major version (mismatched V3/V4 Lua causes 'loading channel' hangs). "
            f"I put together a local browser/CLI migrator with `.zip` backup, `model_id` collision detection, and a compatibility table: {WEB_APP_URL} ({REPO_URL})."
        ),
    },
    {
        "id": "VTX_RANGE_THERMAL",
        "tool": "fpv-doctor",
        "keywords": ["pitmode", "pit mode", "25mw", "vtx", "overheat", "range", "smartaudio", "tramp", "analog video", "5m"],
        "must_any": ["vtx", "pitmode", "pit mode", "25mw", "smartaudio", "overheat"],
        "base_score": 8,
        "diagnosis_tr": "VTX PitMode / 25mW kilit, kısa menzil veya masaüstü aşırı ısınma riski (`vtx_low_power_disarm`).",
        "cli_or_steps": [
            "set vtx_pit_mode = OFF",
            "set vtx_low_power_disarm = ON",
            "# Anten konnektörü (U.FL/SMA) ve RHCP/LHCP eşleşmesini fiziksel doğrulayın.",
        ],
        "draft_reply_en": (
            "Double-check `vtx_pit_mode = OFF`, VTX power table locks (25mW), antenna seating/polarization, and enable `vtx_low_power_disarm = ON` to protect against bench overheating. "
            f"FPV Doctor checks all of these automatically from a pasted `diff all`: {WEB_APP_URL} ({REPO_URL})."
        ),
    },
    {
        "id": "ARMING_FLIP_CRASH",
        "tool": "fpv-doctor",
        "keywords": ["arming", "won't arm", "wont arm", "flip", "runaway", "rxloss", "arm switch", "motor direction", "props"],
        "must_any": ["arming", "won't arm", "wont arm", "flip", "runaway", "rxloss"],
        "base_score": 8,
        "diagnosis_tr": "Arming engeli (`arming_disable_flags`) veya kalkışta takla (board alignment / motor sırası / dönüş yönü / pervane yönü) problemi.",
        "cli_or_steps": [
            "python -m fpv_toolkit.cli doctor --arming-flags \"RXLOSS THROTTLE MSP\"",
            "python -m fpv_toolkit.cli doctor --flip-checklist",
        ],
        "draft_reply_en": (
            "Check `status` in CLI for `arming_disable_flags`, and if it flips on takeoff run the 4-step check (board alignment, motor order with props off, motor spin direction vs `yaw_motors_reversed`, and prop leading edge). "
            f"There's an interactive decoder + 60s checklist in FPV Doctor: {WEB_APP_URL} ({REPO_URL})."
        ),
    },
    {
        "id": "USB_DFU_DRIVER",
        "tool": "fpv-doctor",
        "keywords": ["zadig", "dfu", "stm32", "vcp", "bootloader", "driver", "webserial", "not showing on pc", "won't connect", "com port"],
        "must_any": ["zadig", "dfu", "stm32", "vcp", "bootloader", "driver"],
        "base_score": 9,
        "diagnosis_tr": "Windows STM32 / VCP / DFU sürücü çakışması (`WinUSB` vs `STTub30`) veya veri hatlı USB-C kablo / EdgeTX USB modu sorunu.",
        "cli_or_steps": [
            "powershell -ExecutionPolicy Bypass -File scripts/windows_zero_zadig_diag.ps1",
            "python -m fpv_toolkit.cli doctor --windows-usb",
        ],
        "draft_reply_en": (
            "Before overwriting drivers with Zadig, verify your cable carries data and inspect whether `VID_0483&PID_DF11` is bound to `WinUSB` (not `STTub30`). "
            f"We included a read-only Windows PowerShell diagnostic script in our MIT FPV Toolkit: {REPO_URL} (web UI: {WEB_APP_URL})."
        ),
    },
    {
        "id": "LEGACY_GYRO_HW",
        "tool": "fpv-doctor",
        "keywords": ["mpu6500", "lsm6dsk320x", "icm42688", "legacy gyro", "gyro"],
        "must_any": ["mpu6500", "lsm6dsk320x", "legacy gyro"],
        "base_score": 7,
        "diagnosis_tr": "Legacy gyro (`MPU6500`) veya yeni gyro (`LSM6DSK320X` / `ICM-42688-P`) gürültü ve filtre ayarı sorusu.",
        "cli_or_steps": [
            "set gyro_lpf1_dyn_min_hz = 200",
            "set gyro_lpf1_dyn_max_hz = 450",
            "set dterm_lpf1_dyn_min_hz = 70",
        ],
        "draft_reply_en": (
            "Legacy MPU6500 gyros remain flyable as long as you keep conservative dynamic low-pass filter floors (e.g. `gyro_lpf1_dyn_min_hz = 200`). "
            f"FPV Doctor flags MPU6500 diffs automatically and suggests safe limits: {WEB_APP_URL} ({REPO_URL})."
        ),
    },
    {
        "id": "FIRMWARE_RELEASE_WATCH",
        "tool": "fpv-toolkit",
        "keywords": ["release", "rc1", "rc2", "hotfix", "betaflight", "expresslrs"],
        "must_any": ["release", "rc1", "rc2", "hotfix", "betaflight", "expresslrs"],
        "base_score": 5,
        "diagnosis_tr": "Yeni Betaflight veya ExpressLRS sürüm duyurusu — `fpv-toolkit` kural tablosu ve uyumluluk veritabanı için takip edilmeli.",
        "cli_or_steps": [
            "# Release notlarını inceleyip gerekirse fpv_toolkit/doctor/rules.py veya compatibility.py güncelleyin.",
        ],
        "draft_reply_en": (
            "Tracking this release for `fpv-toolkit` rule and compatibility updates — always back up `diff all` and EdgeTX `MODELS/*.yml` before upgrading."
        ),
    },
]


def match_and_solve(items: list[ScoutItem], max_solved: int = DEFAULT_MAX_SOLVED) -> list[SolvedCase]:
    """Score fetched items deterministically and return top `max_solved` unique cases."""
    candidates: list[SolvedCase] = []
    seen_urls: set[str] = set()

    for item in items:
        if item.url in seen_urls:
            continue
        hay = f"{item.title} {item.summary}".lower()
        best_rule: dict[str, Any] | None = None
        best_score = 0

        for rule in PROBLEM_RULES:
            if not any(tok in hay for tok in rule["must_any"]):
                continue
            hits = sum(1 for kw in rule["keywords"] if kw in hay)
            if hits <= 0:
                continue
            score = int(rule["base_score"]) + hits * 2
            if item.source in ("bf_releases", "elrs_releases") and rule["id"] == "FIRMWARE_RELEASE_WATCH":
                score += 3
            if score > best_score:
                best_score = score
                best_rule = rule

        if best_rule is not None:
            seen_urls.add(item.url)
            candidates.append(
                SolvedCase(
                    source=item.source,
                    title=item.title,
                    url=item.url,
                    published=item.published,
                    rule_id=str(best_rule["id"]),
                    tool_name=str(best_rule["tool"]),
                    score=best_score,
                    diagnosis_tr=str(best_rule["diagnosis_tr"]),
                    cli_or_steps=list(best_rule["cli_or_steps"]),
                    draft_reply_en=str(best_rule["draft_reply_en"]),
                )
            )

    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates[: max(1, max_solved)]


def _maybe_enrich_with_gemini(cases: list[SolvedCase], max_enrich: int = 3) -> None:
    """Optional ultra-low-quota Gemini enrichment (only runs when GEMINI_API_KEY is set)."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key={api_key}"
    for case in cases[:max_enrich]:
        prompt = (
            "Write a concise 2-sentence Turkish troubleshooting tip for this FPV issue:\n"
            f"Title: {case.title}\nRule: {case.rule_id}\nTool: {case.tool_name}"
        )
        payload = json.dumps(
            {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": 220, "temperature": 0.2},
            }
        ).encode("utf-8")
        try:
            req = urllib.request.Request(
                endpoint,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
                .strip()
            )
            if text:
                case.ai_note_tr = text
        except Exception:
            continue


def render_markdown_report(report: DailyScoutReport) -> str:
    """Render a clean Turkish Markdown daily scout report."""
    lines = [
        f"# Günlük FPV Sorun & Çözüm Raporu ({report.generated_utc[:10]})",
        "",
        f"- **Üretim zamanı (UTC):** `{report.generated_utc}`",
        f"- **Taranan toplam öğe:** `{report.total_fetched}`",
        f"- **Çözüm eşleşen vaka sayısı:** `{len(report.solved_cases)}`",
        f"- **Aktif kaynaklar:** {', '.join(report.sources_ok) if report.sources_ok else 'yok'}",
    ]
    if report.skipped_sources:
        lines.append(f"- **Atlanan / engellenen kaynaklar:** {'; '.join(report.skipped_sources)}")

    lines.extend(["", "---", ""])

    if not report.solved_cases:
        lines.append("Bugün kural tablosuyla eşleşen yeni bir FPV vakası bulunmadı.")
        return "\n".join(lines) + "\n"

    for idx, case in enumerate(report.solved_cases, start=1):
        lines.extend(
            [
                f"## {idx}. {case.title}",
                f"- **Kaynak:** `{case.source}` | **Kural:** `{case.rule_id}` | **Araç:** `{case.tool_name}` | **Skor:** `{case.score}`",
                f"- **Bağlantı:** {case.url}",
                f"- **Teşhis (TR):** {case.diagnosis_tr}",
            ]
        )
        if case.ai_note_tr:
            lines.append(f"- **AI Ek Notu (TR):** {case.ai_note_tr}")
        if case.cli_or_steps:
            lines.append("- **Önerilen CLI / Adımlar:**")
            lines.append("```text")
            lines.extend(case.cli_or_steps)
            lines.append("```")
        lines.extend(
            [
                "- **Topluluk Taslak Yanıtı (EN):**",
                f"  > {case.draft_reply_en}",
                "",
            ]
        )

    lines.extend(
        [
            "---",
            f"Web UI: {WEB_APP_URL} • GitHub: {REPO_URL}",
            "",
        ]
    )
    return "\n".join(lines)


def run_daily_scout(
    out_dir: str | Path = "reports",
    *,
    max_items: int = DEFAULT_MAX_SOLVED,
    max_per_source: int = DEFAULT_MAX_PER_SOURCE,
    offline_sample: bool = False,
    use_gemini: bool = False,
) -> DailyScoutReport:
    """Run the full daily scout pipeline and write Markdown + JSON outputs."""
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")
    ts_str = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    items, ok_sources, skipped_sources = fetch_all_sources(
        max_per_source=max_per_source,
        offline_sample=offline_sample,
    )
    solved = match_and_solve(items, max_solved=max_items)
    if use_gemini:
        _maybe_enrich_with_gemini(solved)

    report = DailyScoutReport(
        generated_utc=ts_str,
        total_fetched=len(items),
        solved_cases=solved,
        skipped_sources=skipped_sources,
        sources_ok=ok_sources,
    )

    out_path = Path(out_dir)
    daily_dir = out_path / "daily"
    daily_dir.mkdir(parents=True, exist_ok=True)

    md = render_markdown_report(report)
    (daily_dir / f"{date_str}.md").write_text(md, encoding="utf-8")
    (out_path / "latest.md").write_text(md, encoding="utf-8")
    (out_path / "latest.json").write_text(
        json.dumps(asdict(report), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return report
