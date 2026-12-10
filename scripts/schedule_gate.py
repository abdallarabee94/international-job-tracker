#!/usr/bin/env python3
"""Decide whether a daily-pipeline trigger should run the scan.

GitHub can delay scheduled runs by many hours (on 10 Dec 2026 the 06:00 UTC trigger
started at 22:20 UTC) or drop them. So the decision uses the real time, not the cron
string: there is one scan per "scan day" that starts at 08:00 Cairo, and the first
trigger at or after 08:00 Cairo that finds no scan since then runs it. A trigger that
fires late, after midnight but before 08:00, only runs if the previous day's scan was
missed. Manual runs always go ahead.
"""
import json, os, sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

CAIRO = ZoneInfo("Africa/Cairo")
SCAN_HOUR = 8


def window_start(now_utc):
    """Start (UTC) of the scan window that contains now: the latest 08:00 Cairo."""
    local = now_utc.astimezone(CAIRO)
    start = datetime.combine(local.date(), time(SCAN_HOUR), tzinfo=CAIRO)
    if local < start:
        start -= timedelta(days=1)
    return start.astimezone(timezone.utc)


def last_scan(summary_path):
    try:
        raw = json.loads(Path(summary_path).read_text(encoding="utf-8")).get("generated_at")
        return datetime.fromisoformat(raw).astimezone(timezone.utc) if raw else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def should_run(event, now_utc, last_scan_utc):
    if event != "schedule":
        return True, "manual run"
    start = window_start(now_utc)
    if last_scan_utc and last_scan_utc >= start:
        return False, f"already scanned at {last_scan_utc.astimezone(CAIRO):%Y-%m-%d %H:%M} Cairo (window opened {start.astimezone(CAIRO):%Y-%m-%d %H:%M})"
    return True, f"no scan since {start.astimezone(CAIRO):%Y-%m-%d %H:%M} Cairo"


def main():
    event = os.environ.get("EVENT", "workflow_dispatch")
    summary = sys.argv[1] if len(sys.argv) > 1 else "data/daily_summary.json"
    now = datetime.now(timezone.utc)
    run, reason = should_run(event, now, last_scan(summary))
    print(f"now {now.astimezone(CAIRO):%Y-%m-%d %H:%M} Cairo; trigger {os.environ.get('SCHEDULE') or event}; run={run}: {reason}")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"run={'true' if run else 'false'}\n")


if __name__ == "__main__":
    main()
