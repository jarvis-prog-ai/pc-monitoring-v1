"""Command-line interface for ActivityPulse."""

import argparse
import random
import time
from datetime import datetime, timedelta
from typing import List

from .config import load_config
from .reporter import export_report, render_terminal_summary, summarize_logs
from .storage import ActivityStorage
from .tracker import categorize_activity, get_active_window, get_idle_seconds


def cmd_monitor(args: argparse.Namespace) -> None:
    cfg = load_config(args.config)
    interval = args.interval or int(cfg["sample_interval_seconds"])
    idle_threshold = args.idle_threshold or int(cfg["idle_threshold_seconds"])
    report_every_min = args.report_every or int(cfg["report_interval_minutes"])

    storage = ActivityStorage(cfg["db_path"])
    next_report_at = time.monotonic() + (report_every_min * 60)

    print(
        f"[ActivityPulse] Monitoring every {interval}s "
        f"(idle >= {idle_threshold}s, auto-report every {report_every_min}m). "
        "Press Ctrl+C to stop."
    )
    try:
        while True:
            idle_sec = get_idle_seconds()
            is_idle = idle_sec >= idle_threshold
            if is_idle:
                app_name, title, category = "Idle", "User Inactive", "Idle"
            else:
                app_name, title = get_active_window()
                category = categorize_activity(
                    app_name, title, cfg["categories"], cfg["default_category"]
                )

            storage.record(
                app_name=app_name,
                window_title=title,
                category=category,
                duration_seconds=interval,
                is_idle=is_idle,
            )

            if time.monotonic() >= next_report_at:
                rows = storage.fetch_last_minutes(report_every_min)
                summary = summarize_logs(rows, label=f"Last {report_every_min} Minutes")
                print("
" + render_terminal_summary(summary) + "
")
                report_path = export_report(summary, rows, cfg["reports_dir"], fmt=args.format)
                print(f"[ActivityPulse] Periodic report saved: {report_path}")
                next_report_at = time.monotonic() + (report_every_min * 60)

            time.sleep(interval)
    except KeyboardInterrupt:
        print("
[ActivityPulse] Stopped monitoring.")
        rows = storage.fetch_today()
        summary = summarize_logs(rows, label="Today's Summary")
        print(render_terminal_summary(summary))


def cmd_report(args: argparse.Namespace) -> None:
    cfg = load_config(args.config)
    storage = ActivityStorage(cfg["db_path"])

    if args.period == "today":
        rows = storage.fetch_today()
        label = "Today"
    elif args.period == "hour":
        rows = storage.fetch_last_minutes(60)
        label = "Last 60 Minutes"
    elif args.period == "week":
        rows = storage.fetch_since(datetime.now() - timedelta(days=7))
        label = "Last 7 Days"
    else:
        rows = storage.fetch_since(datetime.min)
        label = "All Time"

    summary = summarize_logs(rows, label=label)
    print(render_terminal_summary(summary))
    if args.export:
        path = export_report(summary, rows, cfg["reports_dir"], fmt=args.format)
        print(f"
[ActivityPulse] Exported {args.format.upper()} report: {path}")


def cmd_demo(args: argparse.Namespace) -> None:
    cfg = load_config(args.config)
    storage = ActivityStorage(cfg["db_path"])

    samples = [
        ("VS Code", "main.py - activity-pulse", False),
        ("Terminal", "powershell - pytest", False),
        ("Chrome", "GitHub - Pull Requests", False),
        ("Obsidian", "Daily Study Notes.md", False),
        ("Discord", "#dev-team", False),
        ("Canva", "Thumbnail Draft", False),
        ("Idle", "User Inactive", True),
    ]
    now = datetime.now()
    for i in range(args.count):
        app, title, is_idle = random.choice(samples)
        category = (
            "Idle"
            if is_idle
            else categorize_activity(app, title, cfg["categories"], cfg["default_category"])
        )
        ts = now - timedelta(minutes=(args.count - i) * 3)
        storage.record(
            app_name=app,
            window_title=title,
            category=category,
            duration_seconds=180,
            is_idle=is_idle,
            timestamp=ts,
        )

    rows = storage.fetch_today()
    summary = summarize_logs(rows, label="Demo Report")
    print(render_terminal_summary(summary))
    path = export_report(summary, rows, cfg["reports_dir"], fmt=args.format)
    print(f"
[ActivityPulse] Demo {args.format.upper()} report saved: {path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="activity-pulse",
        description="Time-based local activity monitor and periodic report generator.",
    )
    parser.add_argument("--config", default="config.json", help="Path to config.json")
    sub = parser.add_subparsers(dest="command", required=True)

    p_mon = sub.add_parser("monitor", help="Start periodic activity monitoring.")
    p_mon.add_argument("--interval", type=int, default=None, help="Sample interval in seconds")
    p_mon.add_argument("--idle-threshold", type=int, default=None, help="Idle threshold in seconds")
    p_mon.add_argument("--report-every", type=int, default=None, help="Auto-report interval in minutes")
    p_mon.add_argument("--format", choices=["html", "md", "json", "csv"], default="html")
    p_mon.set_defaults(func=cmd_monitor)

    p_rep = sub.add_parser("report", help="Generate a report from stored logs.")
    p_rep.add_argument("--period", choices=["hour", "today", "week", "all"], default="today")
    p_rep.add_argument("--format", choices=["html", "md", "json", "csv"], default="html")
    p_rep.add_argument("--export", action="store_true", help="Save report file to reports/")
    p_rep.set_defaults(func=cmd_report)

    p_demo = sub.add_parser("demo", help="Seed sample data and generate a demo report.")
    p_demo.add_argument("--count", type=int, default=20, help="Number of sample entries")
    p_demo.add_argument("--format", choices=["html", "md", "json", "csv"], default="html")
    p_demo.set_defaults(func=cmd_demo)

    return parser


def main(argv: List[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
