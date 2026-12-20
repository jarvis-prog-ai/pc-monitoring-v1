"""Report generation utilities (Terminal, Markdown, HTML, JSON, CSV)."""

import csv
import html
import json
import os
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List


def format_duration(seconds: int) -> str:
    """Format seconds into a human-readable string like '1h 24m 10s'."""
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    if minutes > 0:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


def summarize_logs(rows: List[Dict[str, Any]], label: str = "Report") -> Dict[str, Any]:
    """Aggregate activity rows into summary statistics."""
    by_category: Dict[str, int] = defaultdict(int)
    by_app: Dict[str, int] = defaultdict(int)
    by_hour: Dict[str, int] = defaultdict(int)
    active_seconds = 0
    idle_seconds = 0

    for row in rows:
        dur = int(row.get("duration_seconds", 0))
        if row.get("is_idle"):
            idle_seconds += dur
            by_category["Idle"] += dur
        else:
            active_seconds += dur
            by_category[row.get("category", "Other")] += dur
            by_app[row.get("app_name", "Unknown")] += dur
            ts = str(row.get("timestamp", ""))
            hour = ts[11:13] + ":00" if len(ts) >= 13 else "00:00"
            by_hour[hour] += dur

    total_seconds = active_seconds + idle_seconds
    focus_pct = round((active_seconds / total_seconds) * 100, 1) if total_seconds > 0 else 0.0

    sorted_categories = sorted(by_category.items(), key=lambda x: x[1], reverse=True)
    sorted_apps = sorted(by_app.items(), key=lambda x: x[1], reverse=True)[:10]
    sorted_hours = sorted(by_hour.items(), key=lambda x: x[0])

    return {
        "label": label,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "samples": len(rows),
        "total_seconds": total_seconds,
        "active_seconds": active_seconds,
        "idle_seconds": idle_seconds,
        "focus_percentage": focus_pct,
        "categories": [{"name": k, "seconds": v, "formatted": format_duration(v)} for k, v in sorted_categories],
        "top_apps": [{"name": k, "seconds": v, "formatted": format_duration(v)} for k, v in sorted_apps],
        "hourly_active": [{"hour": k, "seconds": v, "formatted": format_duration(v)} for k, v in sorted_hours],
    }


def render_terminal_summary(summary: Dict[str, Any]) -> str:
    """Render a compact ASCII report for terminal output."""
    lines = [
        f"=== ActivityPulse: {summary['label']} ===",
        f"Generated: {summary['generated_at']}",
        f"Total: {format_duration(summary['total_seconds'])} | "
        f"Active: {format_duration(summary['active_seconds'])} | "
        f"Idle: {format_duration(summary['idle_seconds'])} | "
        f"Focus: {summary['focus_percentage']}%",
        "",
        "Categories:",
    ]
    if not summary["categories"]:
        lines.append("  (No activity recorded)")
    else:
        for item in summary["categories"]:
            pct = (item["seconds"] / summary["total_seconds"] * 100) if summary["total_seconds"] else 0
            bar = "#" * max(1, int(pct / 5)) if pct > 0 else ""
            lines.append(f"  {item['name']:<18} {item['formatted']:>10}  ({pct:5.1f}%) {bar}")

    if summary["top_apps"]:
        lines.append("")
        lines.append("Top Applications:")
        for item in summary["top_apps"][:5]:
            lines.append(f"  {item['name']:<24} {item['formatted']:>10}")

    return "
".join(lines)


def render_markdown_report(summary: Dict[str, Any]) -> str:
    """Render a clean Markdown activity report."""
    lines = [
        f"# ActivityPulse Report — {summary['label']}",
        "",
        f"- **Generated:** {summary['generated_at']}",
        f"- **Samples:** {summary['samples']}",
        f"- **Total Tracked:** {format_duration(summary['total_seconds'])}",
        f"- **Active Time:** {format_duration(summary['active_seconds'])}",
        f"- **Idle Time:** {format_duration(summary['idle_seconds'])}",
        f"- **Active Ratio:** {summary['focus_percentage']}%",
        "",
        "## Time by Category",
        "",
        "| Category | Duration | Share |",
        "| :--- | ---: | ---: |",
    ]
    for item in summary["categories"]:
        pct = (item["seconds"] / summary["total_seconds"] * 100) if summary["total_seconds"] else 0
        lines.append(f"| {item['name']} | {item['formatted']} | {pct:.1f}% |")

    lines.extend(["", "## Top Applications", "", "| Application | Active Duration |", "| :--- | ---: |"])
    for item in summary["top_apps"]:
        lines.append(f"| {item['name']} | {item['formatted']} |")

    return "
".join(lines) + "
"


def render_html_report(summary: Dict[str, Any]) -> str:
    """Render a self-contained dark-mode HTML dashboard report."""
    total = summary["total_seconds"] or 1
    cat_rows = ""
    for item in summary["categories"]:
        pct = (item["seconds"] / total) * 100 if summary["total_seconds"] else 0
        cat_rows += f"""
        <div class="bar-row">
          <div class="bar-label">{html.escape(item['name'])}</div>
          <div class="bar-track"><div class="bar-fill" style="width:{min(pct, 100):.1f}%"></div></div>
          <div class="bar-val">{html.escape(item['formatted'])} ({pct:.1f}%)</div>
        </div>"""

    app_rows = ""
    for item in summary["top_apps"]:
        app_rows += f"<tr><td>{html.escape(item['name'])}</td><td class='num'>{html.escape(item['formatted'])}</td></tr>"

    if not app_rows:
        app_rows = "<tr><td colspan='2'>No active app records yet.</td></tr>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ActivityPulse — {html.escape(summary['label'])}</title>
  <style>
    :root {{
      --bg: #0b0d10; --card: #14181f; --border: #242b36;
      --text: #e6edf3; --muted: #8b949e; --accent: #38bdf8;
    }}
    body {{
      font-family: system-ui, -apple-system, sans-serif;
      background: var(--bg); color: var(--text);
      margin: 0; padding: 28px; line-height: 1.5;
    }}
    .container {{ max-width: 860px; margin: 0 auto; }}
    h1 {{ margin: 0 0 4px; font-size: 1.6rem; }}
    .sub {{ color: var(--muted); font-size: 0.9rem; margin-bottom: 24px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 24px; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; }}
    .metric {{ font-size: 1.35rem; font-weight: 700; margin-top: 4px; color: var(--accent); }}
    .label {{ font-size: 0.8rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .section {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 20px; margin-bottom: 18px; }}
    .bar-row {{ display: grid; grid-template-columns: 160px 1fr 140px; gap: 12px; align-items: center; margin: 10px 0; }}
    .bar-track {{ background: #1e242e; border-radius: 6px; height: 12px; overflow: hidden; }}
    .bar-fill {{ background: var(--accent); height: 100%; border-radius: 6px; }}
    .bar-val {{ text-align: right; color: var(--muted); font-size: 0.88rem; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 8px; }}
    th, td {{ text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--border); }}
    th.num, td.num {{ text-align: right; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>ActivityPulse — {html.escape(summary['label'])}</h1>
    <div class="sub">Generated {html.escape(summary['generated_at'])} · {summary['samples']} samples</div>
    <div class="grid">
      <div class="card"><div class="label">Total Tracked</div><div class="metric">{html.escape(format_duration(summary['total_seconds']))}</div></div>
      <div class="card"><div class="label">Active Time</div><div class="metric">{html.escape(format_duration(summary['active_seconds']))}</div></div>
      <div class="card"><div class="label">Idle Time</div><div class="metric">{html.escape(format_duration(summary['idle_seconds']))}</div></div>
      <div class="card"><div class="label">Active Ratio</div><div class="metric">{summary['focus_percentage']}%</div></div>
    </div>
    <div class="section">
      <h2>Time by Category</h2>
      {cat_rows or "<p>No activity recorded yet.</p>"}
    </div>
    <div class="section">
      <h2>Top Applications</h2>
      <table>
        <thead><tr><th>Application</th><th class="num">Duration</th></tr></thead>
        <tbody>{app_rows}</tbody>
      </table>
    </div>
  </div>
</body>
</html>
"""


def export_report(
    summary: Dict[str, Any],
    rows: List[Dict[str, Any]],
    reports_dir: str,
    fmt: str = "html",
) -> str:
    """Write a report file to reports_dir and return its path."""
    os.makedirs(reports_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    fmt = fmt.lower()
    path = os.path.join(reports_dir, f"report_{stamp}.{fmt}")

    if fmt == "html":
        with open(path, "w", encoding="utf-8") as f:
            f.write(render_html_report(summary))
    elif fmt == "md":
        with open(path, "w", encoding="utf-8") as f:
            f.write(render_markdown_report(summary))
    elif fmt == "json":
        with open(path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
    elif fmt == "csv":
        fieldnames = ["timestamp", "app_name", "window_title", "category", "duration_seconds", "is_idle"]
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow({k: row.get(k, "") for k in fieldnames})
    else:
        raise ValueError(f"Unsupported format: {fmt}")

    return path
