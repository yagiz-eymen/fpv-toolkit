"""Unit tests for the zero-dependency cloud FPV problem scout."""

import json
import tempfile
import unittest
from pathlib import Path

from fpv_toolkit.cloud_scout import (
    match_and_solve,
    parse_atom_feed,
    parse_github_issues_json,
    parse_rss_feed,
    run_daily_scout,
)

SAMPLE_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <item>
    <title>No Betaflight OSD on Fat Shark Avatar HD 39.44.18</title>
    <link>https://intofpv.com/t-avatar-test</link>
    <pubDate>Sun, 27 Dec 2026 07:00:00 GMT</pubDate>
    <description>Missing OSD canvas and 2S reads 4.8V.</description>
  </item>
</channel></rss>
"""

SAMPLE_ATOM = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <title>ExpressLRS 4.2.0 Release</title>
    <link rel="alternate" href="https://github.com/ExpressLRS/ExpressLRS/releases/tag/4.2.0"/>
    <updated>2026-12-27T06:00:00Z</updated>
    <content>New ExpressLRS 4 release with Lua updates.</content>
  </entry>
</feed>
"""

SAMPLE_GH_ISSUES = json.dumps(
    [
        {
            "title": "PR should be ignored",
            "html_url": "https://github.com/betaflight/betaflight/pull/1",
            "pull_request": {"url": "https://api.github.com/..."},
        },
        {
            "title": "Betaflight 2026.12.0 GPS rescue crash bug",
            "html_url": "https://github.com/betaflight/betaflight/issues/2",
            "created_at": "2026-12-27T05:00:00Z",
            "body": "FC freezes when GPS feature is active on 2026.12.0.",
        },
    ]
).encode("utf-8")


class TestCloudScout(unittest.TestCase):
    def test_parse_rss_atom_and_github_issues(self) -> None:
        rss_items = parse_rss_feed(SAMPLE_RSS, "intofpv_rss")
        self.assertEqual(len(rss_items), 1)
        self.assertIn("Avatar HD", rss_items[0].title)

        atom_items = parse_atom_feed(SAMPLE_ATOM, "elrs_releases")
        self.assertEqual(len(atom_items), 1)
        self.assertIn("ExpressLRS 4.2.0", atom_items[0].title)

        gh_items = parse_github_issues_json(SAMPLE_GH_ISSUES, "bf_issues")
        self.assertEqual(len(gh_items), 1)
        self.assertIn("2026.12.0", gh_items[0].title)

    def test_match_and_solve_assigns_expected_rules_and_caps_quota(self) -> None:
        items = (
            parse_rss_feed(SAMPLE_RSS, "intofpv_rss")
            + parse_atom_feed(SAMPLE_ATOM, "elrs_releases")
            + parse_github_issues_json(SAMPLE_GH_ISSUES, "bf_issues")
        )
        solved = match_and_solve(items, max_solved=2)
        self.assertEqual(len(solved), 2)
        rule_ids = {s.rule_id for s in solved}
        self.assertIn("AVATAR_OSD_VOLT", rule_ids)

    def test_run_daily_scout_offline_writes_markdown_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "reports"
            report = run_daily_scout(out_dir, max_items=3, offline_sample=True)
            self.assertEqual(len(report.solved_cases), 3)
            self.assertTrue((out_dir / "latest.md").exists())
            self.assertTrue((out_dir / "latest.json").exists())
            daily_files = list((out_dir / "daily").glob("*.md"))
            self.assertEqual(len(daily_files), 1)
            md_text = (out_dir / "latest.md").read_text(encoding="utf-8")
            self.assertIn("Günlük FPV Sorun & Çözüm Raporu", md_text)
            self.assertIn("https://yagiz-eymen.github.io/fpv-toolkit/", md_text)


if __name__ == "__main__":
    unittest.main()
