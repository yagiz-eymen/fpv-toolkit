"""Cloud-native daily FPV problem scout & low-quota solution generator."""

from .scout import (
    DailyScoutReport,
    ScoutItem,
    SolvedCase,
    fetch_all_sources,
    match_and_solve,
    parse_atom_feed,
    parse_github_issues_json,
    parse_rss_feed,
    render_markdown_report,
    run_daily_scout,
)

__all__ = [
    "DailyScoutReport",
    "ScoutItem",
    "SolvedCase",
    "fetch_all_sources",
    "match_and_solve",
    "parse_atom_feed",
    "parse_github_issues_json",
    "parse_rss_feed",
    "render_markdown_report",
    "run_daily_scout",
]
