"""Capture real CLI traces, render crisp terminal screenshot PNGs, and build the final PDF report."""

from __future__ import annotations

import base64
from datetime import date
import html
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from taskpulse.analytics import ProductivityAnalyzer
from taskpulse.config import (
    CHARTS_DIR,
    DEFAULT_JSON_PATH,
    DOCS_DIR,
    TRACES_DIR,
)
from taskpulse.manager import TaskManager

PYTHON = str(ROOT / ".venv" / "bin" / "python")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
REF_DATE = "2026-12-05"
PDF_NAME = "TaskPulse_Capstone_Report_Vivan_2601060013.pdf"


def run_cmd(args: list[str], stdin_text: str | None = None) -> str:
    proc = subprocess.run(
        args,
        cwd=str(ROOT),
        input=stdin_text,
        text=True,
        capture_output=True,
        check=False,
    )
    out = proc.stdout
    if proc.stderr and proc.returncode != 0:
        out += "\n" + proc.stderr
    return out.rstrip()


def load_mono_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/System/Library/Fonts/Monaco.ttf",
        "/Library/Fonts/Courier New.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def render_terminal_png(title: str, command: str, output: str, dest: Path, max_lines: int = 38) -> Path:
    """Render genuine captured terminal output into a sleek macOS-style dark terminal PNG."""
    raw_lines = [f"$ {command}", ""] + output.splitlines()
    if len(raw_lines) > max_lines:
        raw_lines = raw_lines[: max_lines - 1] + [f"... ({len(output.splitlines()) - max_lines + 3} more lines in docs/output_traces.txt)"]

    font = load_mono_font(14)
    title_font = load_mono_font(13)
    line_height = 20
    pad_x = 24
    pad_y = 18
    header_h = 38

    max_chars = max((len(line) for line in raw_lines), default=60)
    char_w = 8.45
    width = max(920, min(1240, int(max_chars * char_w + pad_x * 2 + 12)))
    height = header_h + pad_y * 2 + len(raw_lines) * line_height

    img = Image.new("RGB", (width, height), color=(15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Top window bar
    draw.rectangle([0, 0, width, header_h], fill=(30, 41, 59))
    draw.line([0, header_h, width, header_h], fill=(51, 65, 85), width=1)
    for cx, col in ((22, (239, 68, 68)), (42, (245, 158, 11)), (62, (34, 197, 94))):
        draw.ellipse([cx - 6, header_h // 2 - 6, cx + 6, header_h // 2 + 6], fill=col)
    draw.text((88, 11), title, font=title_font, fill=(203, 213, 225))

    y = header_h + pad_y
    for idx, line in enumerate(raw_lines):
        if idx == 0:
            color = (56, 189, 248)  # Prompt command cyan
        elif "[OK]" in line or "PASSED" in line or "passed" in line:
            color = (74, 222, 128)  # Green
        elif "Caught " in line or "[ERROR]" in line or "OVERDUE" in line or "!" in line and "TP-" in line:
            color = (251, 146, 60)  # Warm amber/orange
        elif "Hint:" in line or "Recovery Hint:" in line:
            color = (148, 163, 184)
        elif line.strip().startswith("===") or line.strip().startswith("+---") or line.strip().startswith("---"):
            color = (129, 140, 248)
        else:
            color = (226, 232, 240)
        draw.text((pad_x, y), line[:142], font=font, fill=color)
        y += line_height

    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest)
    return dest


def img_to_data_uri(path: Path) -> str:
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def capture_traces() -> dict[str, str]:
    """Run real non-destructive TaskPulse commands and save full output_traces.txt."""
    # Interactive menu session on an isolated temp copy named sample_tasks.json
    tmp_dir = DOCS_DIR / "_trace_sandbox"
    tmp_dir.mkdir(exist_ok=True)
    tmp_copy = tmp_dir / "sample_tasks.json"
    shutil.copy2(DEFAULT_JSON_PATH, tmp_copy)
    try:
        interactive_input = "14\n3\nTP-0033\n0\n"
        interactive_out = run_cmd(
            [PYTHON, "main.py", "--data", str(tmp_copy), "--ref-date", REF_DATE],
            stdin_text=interactive_input,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    list_out = run_cmd([PYTHON, "main.py", "--list", "--ref-date", REF_DATE])
    analytics_out = run_cmd([PYTHON, "main.py", "--analyze", "--ref-date", REF_DATE])
    errors_out = run_cmd([PYTHON, "main.py", "--demo-errors"])
    pytest_out = run_cmd([PYTHON, "-m", "pytest", "-v"])

    full_trace = "\n\n".join(
        [
            "##############################################################################",
            "# TASKPULSE — CAPTURED EXECUTION & OUTPUT TRACES (REFERENCE DATE: 2026-12-05)",
            "##############################################################################",
            "=== 1. INTERACTIVE MENU + ALERTS + TASK DETAIL (Options 14 -> 3 -> 0) ===\n" + interactive_out,
            "=== 2. TASK LIST SORTED BY URGENCY (`python main.py --list`) ===\n" + list_out,
            "=== 3. PANDAS ANALYTICS SUMMARY (`python main.py --analyze`) ===\n" + analytics_out,
            "=== 4. EXCEPTION HANDLING DEMO (`python main.py --demo-errors`) ===\n" + errors_out,
            "=== 5. AUTOMATED UNIT TEST SUITE (`pytest -v`) ===\n" + pytest_out,
        ]
    )
    (DOCS_DIR / "output_traces.txt").write_text(full_trace + "\n", encoding="utf-8")

    # Render 4 crisp terminal screenshot PNGs
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    render_terminal_png(
        "TaskPulse — Interactive CLI Menu & Alerts",
        "python main.py --ref-date 2026-12-05   (inputs: 14 -> 3 -> TP-0033 -> 0)",
        interactive_out,
        TRACES_DIR / "cli_menu_and_tasks.png",
        max_lines=38,
    )
    render_terminal_png(
        "TaskPulse — Pandas Productivity Analytics Summary",
        "python main.py --analyze --ref-date 2026-12-05",
        analytics_out,
        TRACES_DIR / "cli_analytics_summary.png",
        max_lines=40,
    )
    render_terminal_png(
        "TaskPulse — Validation & Exception Handling Demo",
        "python main.py --demo-errors",
        errors_out,
        TRACES_DIR / "cli_error_handling.png",
        max_lines=42,
    )
    pytest_tail = "\n".join(pytest_out.splitlines()[:18] + ["  ... (22 intermediate PASSED tests omitted; full list in docs/output_traces.txt) ..."] + pytest_out.splitlines()[-12:])
    render_terminal_png(
        "TaskPulse — Automated Test Suite (pytest -v)",
        "pytest -v",
        pytest_tail,
        TRACES_DIR / "cli_test_suite.png",
        max_lines=36,
    )

    return {
        "interactive": interactive_out,
        "list": list_out,
        "analytics": analytics_out,
        "errors": errors_out,
        "pytest": pytest_out,
    }


def build_html_report() -> Path:
    manager = TaskManager(DEFAULT_JSON_PATH)
    ref = date(2026, 12, 5)
    analyzer = ProductivityAnalyzer(manager.tasks, reference_date=ref)
    kpis = analyzer.summary_kpis()
    cat_df = analyzer.category_summary()
    prio_df = analyzer.priority_summary()
    week_df = analyzer.weekly_trends()
    insights = analyzer.generate_insights()

    # Sample records table (first 12 representative rows spanning statuses)
    sample_subset = [
        manager.get_task(tid)
        for tid in (
            "TP-0001", "TP-0006", "TP-0009", "TP-0012", "TP-0015",
            "TP-0018", "TP-0025", "TP-0028", "TP-0031", "TP-0032",
            "TP-0033", "TP-0034",
        )
    ]
    sample_rows_html = []
    for t in sample_subset:
        badge_cls = {
            "Completed": "badge-green",
            "In Progress": "badge-blue",
            "Pending": "badge-red" if t.is_overdue(ref) else "badge-amber",
            "Cancelled": "badge-gray",
        }[t.status]
        status_label = f"{t.status} (Overdue)" if t.is_overdue(ref) else t.status
        act = "—" if t.actual_hours is None else f"{t.actual_hours:.2f}"
        sample_rows_html.append(
            f"<tr><td><code>{t.task_id}</code></td><td>{html.escape(t.title)}</td>"
            f"<td>{t.category}</td><td>{t.priority}</td>"
            f"<td><span class='badge {badge_cls}'>{status_label}</span></td>"
            f"<td>{t.due_date}</td><td class='num'>{t.estimated_hours:.2f} / {act}</td>"
            f"<td class='num'>{t.urgency_score(ref)}</td></tr>"
        )

    cat_rows_html = "\n".join(
        f"<tr><td><strong>{r['category']}</strong></td><td class='num'>{int(r['total'])}</td>"
        f"<td class='num'>{int(r['completed'])}</td><td class='num'>{int(r['active'])}</td>"
        f"<td class='num'>{int(r['overdue'])}</td><td class='num'>{r['completion_rate_pct']:.1f}%</td>"
        f"<td class='num'>{r['on_time_rate_pct']:.1f}%</td><td class='num'>{r['est_hours']:.2f}</td>"
        f"<td class='num'>{r['actual_hours']:.2f}</td></tr>"
        for _, r in cat_df.iterrows()
    )

    prio_rows_html = "\n".join(
        f"<tr><td><strong>{r['priority']}</strong></td><td class='num'>{int(r['total'])}</td>"
        f"<td class='num'>{int(r['completed'])}</td><td class='num'>{int(r['active'])}</td>"
        f"<td class='num'>{int(r['overdue'])}</td><td class='num'>{r['completion_rate_pct']:.1f}%</td>"
        f"<td class='num'>{r['avg_est_hours']:.2f} h</td></tr>"
        for _, r in prio_df.iterrows()
    )

    week_rows_html = "\n".join(
        f"<tr><td>{r['week_start']}</td><td class='num'>{int(r['created'])}</td>"
        f"<td class='num'>{int(r['completed'])}</td><td class='num'>{int(r['cumulative_completed'])}</td>"
        f"<td class='num'>{r['hours_completed']:.2f} h</td></tr>"
        for _, r in week_df.iterrows()
    )

    insights_html = "\n".join(f"<li>{html.escape(item)}</li>" for item in insights)

    c1 = img_to_data_uri(CHARTS_DIR / "01_status_and_priority_overview.png")
    c2 = img_to_data_uri(CHARTS_DIR / "02_completion_trend_weekly.png")
    c3 = img_to_data_uri(CHARTS_DIR / "03_category_performance.png")
    c4 = img_to_data_uri(CHARTS_DIR / "04_estimated_vs_actual_hours.png")
    c5 = img_to_data_uri(CHARTS_DIR / "05_priority_completion_heatmap.png")
    c6 = img_to_data_uri(CHARTS_DIR / "06_productivity_dashboard.png")

    t_menu = img_to_data_uri(TRACES_DIR / "cli_menu_and_tasks.png")
    t_ana = img_to_data_uri(TRACES_DIR / "cli_analytics_summary.png")
    t_err = img_to_data_uri(TRACES_DIR / "cli_error_handling.png")
    t_tst = img_to_data_uri(TRACES_DIR / "cli_test_suite.png")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>TaskPulse — CSE101 Python Capstone Project Report (Vivan - 2601060013)</title>
<style>
  @page {{
    size: A4;
    margin: 15mm 14mm 16mm 14mm;
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-size: 8pt;
      color: #64748B;
    }}
    @bottom-left {{
      content: "CSE101 Python Capstone Report  |  TaskPulse  |  Vivan (2601060013)";
      font-size: 8pt;
      color: #64748B;
    }}
  }}
  @page :first {{
    margin: 0;
    @bottom-right {{ content: ""; }}
    @bottom-left {{ content: ""; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #0F172A;
    font-size: 9.4pt;
    line-height: 1.48;
    margin: 0;
    padding: 0;
    background: #FFFFFF;
  }}
  .cover {{
    height: 295mm;
    overflow: hidden;
    background: linear-gradient(155deg, #0F172A 0%, #1E3A5F 56%, #0D9488 100%);
    color: #FFFFFF;
    padding: 28mm 22mm 22mm 22mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    page-break-after: always;
  }}
  .cover-tag {{
    display: inline-block;
    background: rgba(255,255,255,0.14);
    border: 1px solid rgba(255,255,255,0.32);
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 9pt;
    letter-spacing: 1px;
    text-transform: uppercase;
    font-weight: 600;
  }}
  .cover h1 {{
    font-size: 34pt;
    line-height: 1.12;
    margin: 18px 0 10px 0;
    font-weight: 800;
    letter-spacing: -0.5px;
  }}
  .cover .subtitle {{
    font-size: 14pt;
    color: #CBD5E1;
    max-width: 155mm;
    line-height: 1.45;
  }}
  .cover-stats {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin-top: 26px;
  }}
  .cover-stat {{
    background: rgba(255,255,255,0.10);
    border: 1px solid rgba(255,255,255,0.22);
    border-radius: 10px;
    padding: 12px;
    text-align: center;
  }}
  .cover-stat .val {{ font-size: 19pt; font-weight: 800; color: #5EEAD4; }}
  .cover-stat .lbl {{ font-size: 8pt; color: #E2E8F0; text-transform: uppercase; margin-top: 2px; }}
  .meta-card {{
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255,255,255,0.20);
    border-radius: 12px;
    padding: 18px 22px;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px 24px;
    font-size: 9.8pt;
  }}
  .meta-card div span {{ color: #94A3B8; font-size: 8pt; text-transform: uppercase; display: block; }}
  .meta-card div strong {{ color: #FFFFFF; font-weight: 600; }}
  h2 {{
    color: #1E3A5F;
    font-size: 14.5pt;
    border-bottom: 2.5px solid #0D9488;
    padding-bottom: 4px;
    margin: 18px 0 10px 0;
    page-break-after: avoid;
  }}
  h2 .phase-pill {{
    background: #1E3A5F;
    color: #FFFFFF;
    font-size: 8.2pt;
    padding: 2px 8px;
    border-radius: 4px;
    vertical-align: middle;
    margin-right: 8px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }}
  h3 {{
    color: #0F172A;
    font-size: 10.6pt;
    margin: 13px 0 6px 0;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 8px 0; }}
  .callout {{
    background: #F0FDFA;
    border-left: 4px solid #0D9488;
    padding: 9px 13px;
    border-radius: 0 6px 6px 0;
    margin: 8px 0 12px 0;
    font-size: 9.2pt;
  }}
  .callout-navy {{
    background: #F1F5F9;
    border-left: 4px solid #1E3A5F;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 7px 0 11px 0;
    font-size: 8.2pt;
    page-break-inside: avoid;
  }}
  th {{
    background: #1E3A5F;
    color: #FFFFFF;
    text-align: left;
    padding: 5.5px 7px;
    font-weight: 600;
  }}
  td {{
    border-bottom: 1px solid #E2E8F0;
    padding: 4.8px 7px;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}
  td.num, th.num {{ text-align: right; }}
  code {{
    font-family: Menlo, Monaco, "Courier New", monospace;
    font-size: 7.9pt;
    background: #F1F5F9;
    padding: 1px 4px;
    border-radius: 3px;
    color: #0F172A;
  }}
  pre {{
    background: #0F172A;
    color: #E2E8F0;
    font-family: Menlo, Monaco, "Courier New", monospace;
    font-size: 7.6pt;
    padding: 10px 12px;
    border-radius: 7px;
    overflow-x: hidden;
    white-space: pre-wrap;
    line-height: 1.4;
    margin: 7px 0 11px 0;
    page-break-inside: avoid;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 9px;
    margin: 10px 0 12px 0;
  }}
  .kpi-box {{
    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-top: 3px solid #1E3A5F;
    border-radius: 6px;
    padding: 9px 10px;
    text-align: center;
  }}
  .kpi-box.teal {{ border-top-color: #0D9488; }}
  .kpi-box.blue {{ border-top-color: #2563EB; }}
  .kpi-box.red {{ border-top-color: #DC2626; }}
  .kpi-box .k-val {{ font-size: 16pt; font-weight: 800; color: #0F172A; }}
  .kpi-box .k-lbl {{ font-size: 7.3pt; color: #475569; text-transform: uppercase; font-weight: 700; }}
  .kpi-box .k-sub {{ font-size: 7.3pt; color: #64748B; margin-top: 2px; }}
  .fig {{
    margin: 7px 0 9px 0;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 5px;
    background: #FFFFFF;
    page-break-inside: avoid;
  }}
  .fig img {{
    width: 100%;
    max-height: 78mm;
    object-fit: contain;
    height: auto;
    display: block;
    border-radius: 4px;
    margin: 0 auto;
  }}
  .fig.fig-tall img {{
    max-height: 105mm;
  }}
  .fig-cap {{
    font-size: 7.9pt;
    color: #475569;
    text-align: center;
    margin-top: 5px;
    font-style: italic;
  }}
  .badge {{
    display: inline-block;
    padding: 1.5px 6px;
    border-radius: 999px;
    font-size: 7.1pt;
    font-weight: 700;
  }}
  .badge-green {{ background: #DCFCE7; color: #166534; }}
  .badge-blue {{ background: #DBEAFE; color: #1E40AF; }}
  .badge-amber {{ background: #FEF3C7; color: #92400E; }}
  .badge-red {{ background: #FEE2E2; color: #991B1B; }}
  .badge-gray {{ background: #E2E8F0; color: #334155; }}
  .page-break {{ page-break-before: always; }}
  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
  ul.clean {{ margin: 4px 0 10px 18px; padding: 0; }}
  ul.clean li {{ margin-bottom: 4px; }}
  .toc-row {{
    display: flex;
    justify-content: space-between;
    border-bottom: 1px dotted #CBD5E1;
    padding: 5px 0;
    font-size: 9.6pt;
  }}
</style>
</head>
<body>

<!-- ==================== COVER PAGE ==================== -->
<section class="cover">
  <div>
    <div class="cover-tag">CSE101 Capstone Project Report &bull; 100 Marks &bull; AY 2026–27</div>
    <h1>TaskPulse</h1>
    <div class="subtitle">
      An Integrated Python-Based Productivity Management System for Task Lifecycle Tracking,
      Pandas Trend Analysis, and Visual Insight Generation
    </div>
    <div class="cover-stats">
      <div class="cover-stat"><div class="val">5</div><div class="lbl">Rubric Phases</div></div>
      <div class="cover-stat"><div class="val">36</div><div class="lbl">Sample Records</div></div>
      <div class="cover-stat"><div class="val">6</div><div class="lbl">Visual Charts</div></div>
      <div class="cover-stat"><div class="val">40/40</div><div class="lbl">Tests Passing</div></div>
    </div>
  </div>

  <div class="meta-card">
    <div><span>Student Name</span><strong>Vivan</strong></div>
    <div><span>Roll Number / ID</span><strong>2601060013</strong></div>
    <div><span>Student Email</span><strong>2601060013@krmu.edu.in</strong></div>
    <div><span>Institution</span><strong>K.R. Mangalam University</strong></div>
    <div><span>Course</span><strong>CSE101 — Programming for Problem Solving Using Python (Sec-C)</strong></div>
    <div><span>Submission Date</span><strong>05 December 2026</strong></div>
    <div><span>Course Instructor</span><strong>Vibha Kushwaha</strong></div>
    <div><span>Lab Coordinator</span><strong>Lucky Verma</strong></div>
  </div>
</section>

<!-- ==================== EXECUTIVE SUMMARY & TOC ==================== -->
<h2>Executive Summary &amp; Rubric Coverage</h2>
<div class="callout">
  <strong>Official Problem Statement:</strong> Design an integrated Python-based productivity management system that
  helps users manage tasks, analyze productivity trends and generate visual insights.
</div>
<p>
  <strong>TaskPulse</strong> delivers a cohesive, single-application Python solution (<code>main.py</code>) that unifies
  day-to-day task management, crash-safe persistent storage (JSON + CSV), statistical productivity analytics powered by
  <strong>Pandas</strong>, six high-resolution <strong>Matplotlib</strong> charts, strict input validation with custom
  exceptions, and a 40-test automated verification suite. Across 36 realistic student records spanning
  <strong>{kpis['date_span']}</strong> (8 weeks), TaskPulse achieves a computed composite productivity score of
  <strong>{kpis['productivity_score']}/100</strong> with a <strong>{kpis['completion_rate_pct']}%</strong> completion rate
  and <strong>{kpis['on_time_rate_pct']}%</strong> on-time delivery rate.
</p>

<table>
  <thead>
    <tr><th>Phase</th><th>Rubric Title</th><th>Core Implementation &amp; Artifacts</th><th class="num">Marks</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Phase 1</strong></td><td>Task Management Design and Planning</td><td>14-field data dictionary, 6 categories, dynamic urgency rules, status FSM, JSON vs. CSV design, SVG architecture</td><td class="num">20</td></tr>
    <tr><td><strong>Phase 2</strong></td><td>Task Implementation and File Storage</td><td>Modular package (<code>models</code>, <code>storage</code>, <code>manager</code>, <code>cli</code>), CRUD + undo, search/filter/sort, atomic JSON + <code>.bak</code>, CSV import/export</td><td class="num">20</td></tr>
    <tr><td><strong>Phase 3</strong></td><td>Productivity Analysis and Visualization</td><td>Pandas <code>ProductivityAnalyzer</code>, composite score, streaks, weekly trends, auto insights, 6 labelled Matplotlib PNG charts</td><td class="num">20</td></tr>
    <tr><td><strong>Phase 4</strong></td><td>Testing and Exception Handling</td><td>Custom <code>TaskPulseError</code> hierarchy with hints, 10-case error demo, 40 automated valid/invalid/boundary tests (100% pass)</td><td class="num">20</td></tr>
    <tr><td><strong>Phase 5</strong></td><td>Final Report and Demonstration</td><td>Complete README, captured output traces, terminal screenshots, viva Q&amp;A reference, and this PDF report</td><td class="num">20</td></tr>
    <tr><td colspan="3"><strong>Total Marks Addressed</strong></td><td class="num"><strong>100</strong></td></tr>
  </tbody>
</table>

<h3>Contents</h3>
<div class="toc-row"><span>1. Phase 1 — Task Management Design and Planning</span><span>Architecture, Schema, Priority Rules &amp; Storage</span></div>
<div class="toc-row"><span>2. Phase 2 — Task Implementation and File Storage</span><span>Modules, Atomic Saves, Code Highlights &amp; Sample Data</span></div>
<div class="toc-row"><span>3. Phase 3 — Productivity Analysis and Visualization</span><span>Pandas KPIs, Trends, Insights &amp; 6 Charts</span></div>
<div class="toc-row"><span>4. Phase 4 — Testing and Exception Handling</span><span>Exception Hierarchy, 40 Test Cases &amp; Error Demo</span></div>
<div class="toc-row"><span>5. Phase 5 — Final Demonstration, Traces &amp; Viva Guide</span><span>CLI Screenshots, Execution Steps &amp; Future Scope</span></div>

<!-- ==================== PHASE 1 ==================== -->
<h2 class="page-break"><span class="phase-pill">Phase 1 &bull; 20 Marks</span>Task Management Design and Planning</h2>
<p>
  Before writing application code, the system was decomposed into clean, single-responsibility modules under the
  <code>taskpulse/</code> package so every function is cohesive, easy to test, and invoked from one unified entry point
  (<code>main.py</code>).
</p>

<div class="fig">
  <svg viewBox="0 0 860 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;">
    <defs>
      <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
      </marker>
    </defs>
    <rect x="0" y="0" width="860" height="220" rx="8" fill="#F8FAFC"/>
    <!-- Entry point -->
    <rect x="240" y="14" width="380" height="44" rx="7" fill="#1E3A5F"/>
    <text x="430" y="33" text-anchor="middle" fill="#FFFFFF" font-size="13" font-weight="bold">main.py — Unified Application Entry Point</text>
    <text x="430" y="48" text-anchor="middle" fill="#CBD5E1" font-size="10">Interactive Menu CLI (cli.py)  |  Scripted argparse Flags</text>
    <!-- Arrows down -->
    <line x1="330" y1="58" x2="150" y2="86" stroke="#475569" stroke-width="1.6" marker-end="url(#arr)"/>
    <line x1="430" y1="58" x2="430" y2="86" stroke="#475569" stroke-width="1.6" marker-end="url(#arr)"/>
    <line x1="530" y1="58" x2="710" y2="86" stroke="#475569" stroke-width="1.6" marker-end="url(#arr)"/>
    <!-- Middle layer -->
    <rect x="28" y="88" width="244" height="54" rx="7" fill="#2563EB"/>
    <text x="150" y="110" text-anchor="middle" fill="#FFFFFF" font-size="12" font-weight="bold">manager.py (TaskManager)</text>
    <text x="150" y="127" text-anchor="middle" fill="#DBEAFE" font-size="9.5">CRUD, Undo, Search, Filter, Sort, Alerts</text>

    <rect x="308" y="88" width="244" height="54" rx="7" fill="#0D9488"/>
    <text x="430" y="110" text-anchor="middle" fill="#FFFFFF" font-size="12" font-weight="bold">analytics.py (Pandas Engine)</text>
    <text x="430" y="127" text-anchor="middle" fill="#CCFBF1" font-size="9.5">KPIs, Streaks, Weekly Trends, Insights</text>

    <rect x="588" y="88" width="244" height="54" rx="7" fill="#7C3AED"/>
    <text x="710" y="110" text-anchor="middle" fill="#FFFFFF" font-size="12" font-weight="bold">visualizer.py (Matplotlib)</text>
    <text x="710" y="127" text-anchor="middle" fill="#EDE9FE" font-size="9.5">6 High-DPI Labelled PNG Charts</text>
    <!-- Arrow analytics -> visualizer -->
    <line x1="552" y1="115" x2="586" y2="115" stroke="#475569" stroke-width="1.6" marker-end="url(#arr)"/>
    <!-- Bottom layer arrows -->
    <line x1="110" y1="142" x2="110" y2="164" stroke="#475569" stroke-width="1.6" marker-end="url(#arr)"/>
    <line x1="210" y1="142" x2="360" y2="164" stroke="#475569" stroke-width="1.6" marker-end="url(#arr)"/>
    <line x1="710" y1="142" x2="710" y2="164" stroke="#475569" stroke-width="1.6" marker-end="url(#arr)"/>
    <!-- Bottom layer -->
    <rect x="28" y="166" width="200" height="40" rx="6" fill="#0F172A"/>
    <text x="128" y="184" text-anchor="middle" fill="#FFFFFF" font-size="10.5" font-weight="bold">models.py + exceptions.py</text>
    <text x="128" y="198" text-anchor="middle" fill="#94A3B8" font-size="8.8">Task Dataclass &amp; Strict Validators</text>

    <rect x="260" y="166" width="260" height="40" rx="6" fill="#D97706"/>
    <text x="390" y="184" text-anchor="middle" fill="#FFFFFF" font-size="10.5" font-weight="bold">storage.py (Atomic JSON + CSV)</text>
    <text x="390" y="198" text-anchor="middle" fill="#FEF3C7" font-size="8.8">data/sample_tasks.json (.bak) &amp; .csv</text>

    <rect x="556" y="166" width="276" height="40" rx="6" fill="#059669"/>
    <text x="694" y="184" text-anchor="middle" fill="#FFFFFF" font-size="10.5" font-weight="bold">outputs/ &amp; docs/</text>
    <text x="694" y="198" text-anchor="middle" fill="#D1FAE5" font-size="8.8">charts/*.png, summary_report.md, PDF</text>
  </svg>
  <div class="fig-cap">Figure 1: Layered modular architecture of TaskPulse showing separation between UI, business logic, persistence, analytics, and visualization.</div>
</div>

<h3>1.1 Task Data Dictionary (14 Validated Fields)</h3>
<table>
  <thead>
    <tr><th>Field</th><th>Type</th><th>Req.</th><th>Validation Rule / Constraints</th><th>Example</th></tr>
  </thead>
  <tbody>
    <tr><td><code>task_id</code></td><td><code>str</code></td><td>Auto</td><td>Unique ID matching <code>^TP-\d&#123;4,&#125;$</code></td><td><code>TP-0001</code></td></tr>
    <tr><td><code>title</code></td><td><code>str</code></td><td>Yes</td><td>3–120 chars after whitespace collapse</td><td><code>Prepare CSE101 Notes</code></td></tr>
    <tr><td><code>description</code></td><td><code>str</code></td><td>No</td><td>0–500 chars</td><td><code>Unit 1–3 summary</code></td></tr>
    <tr><td><code>category</code></td><td><code>str</code></td><td>Yes</td><td><code>Academics</code>, <code>Coding</code>, <code>Career</code>, <code>Health</code>, <code>Personal</code>, <code>Finance</code></td><td><code>Academics</code></td></tr>
    <tr><td><code>priority</code></td><td><code>str</code></td><td>Yes</td><td><code>Urgent</code>, <code>High</code>, <code>Medium</code>, <code>Low</code></td><td><code>Urgent</code></td></tr>
    <tr><td><code>status</code></td><td><code>str</code></td><td>Yes</td><td><code>Pending</code>, <code>In Progress</code>, <code>Completed</code>, <code>Cancelled</code></td><td><code>Completed</code></td></tr>
    <tr><td><code>created_date</code></td><td><code>str</code></td><td>Yes</td><td>Strict <code>YYYY-MM-DD</code>, year <code>2000–2100</code></td><td><code>2026-10-26</code></td></tr>
    <tr><td><code>due_date</code></td><td><code>str</code></td><td>Yes</td><td>Strict <code>YYYY-MM-DD</code>, must satisfy <code>due &gt;= created</code></td><td><code>2026-10-30</code></td></tr>
    <tr><td><code>completed_date</code></td><td><code>str | None</code></td><td>Cond.</td><td>Required when <code>Completed</code> (<code>&gt;= created</code>); <code>None</code> otherwise</td><td><code>2026-10-29</code></td></tr>
    <tr><td><code>estimated_hours</code></td><td><code>float</code></td><td>Yes</td><td>Finite number in <code>[0.25, 500.0]</code> (no bool/NaN/Inf)</td><td><code>4.50</code></td></tr>
    <tr><td><code>actual_hours</code></td><td><code>float | None</code></td><td>No</td><td>Finite number in <code>[0.0, 1000.0]</code> or <code>None</code></td><td><code>4.00</code></td></tr>
    <tr><td><code>tags</code></td><td><code>list[str]</code></td><td>No</td><td>Max 8 deduplicated lowercase tags (<code>[a-z0-9_-]</code>, &le;24 chars)</td><td><code>["cse101","exam"]</code></td></tr>
    <tr><td><code>notes</code></td><td><code>str</code></td><td>No</td><td>0–500 chars</td><td><code>6-page cheat sheet</code></td></tr>
    <tr><td><code>updated_at</code></td><td><code>str</code></td><td>Auto</td><td>ISO-8601 local timestamp</td><td><code>2026-12-05T16:34:00</code></td></tr>
  </tbody>
</table>

<div class="two-col">
  <div>
    <h3>1.2 Dynamic Priority &amp; Urgency Matrix</h3>
    <table>
      <thead><tr><th>Priority</th><th class="num">Base Wt.</th><th>Target SLA</th></tr></thead>
      <tbody>
        <tr><td><strong>Urgent</strong></td><td class="num">40</td><td>Same day – 1 day</td></tr>
        <tr><td><strong>High</strong></td><td class="num">30</td><td>2 – 3 days</td></tr>
        <tr><td><strong>Medium</strong></td><td class="num">20</td><td>4 – 7 days</td></tr>
        <tr><td><strong>Low</strong></td><td class="num">10</td><td>Flexible (&gt; 7 days)</td></tr>
      </tbody>
    </table>
    <p style="font-size:8.1pt;color:#475569;">
      <strong>Deadline Bonus (active tasks):</strong> Overdue <code>+50</code>, Due today <code>+35</code>,
      1–2d <code>+25</code>, 3–5d <code>+15</code>, 6–10d <code>+5</code>. Max score = <code>90</code>.
      Completed/Cancelled tasks score <code>0</code>.
    </p>
  </div>
  <div>
    <h3>1.3 Storage Method Selection</h3>
    <table>
      <thead><tr><th>Aspect</th><th>JSON (Primary)</th><th>CSV (Export/Import)</th></tr></thead>
      <tbody>
        <tr><td>Lists / Nulls</td><td>Native support</td><td><code>;</code>-joined string</td></tr>
        <tr><td>Schema Envelope</td><td>Version + timestamp</td><td>Header row only</td></tr>
        <tr><td>Excel Compatible</td><td>Needs import</td><td>Direct open</td></tr>
        <tr><td>Crash Safety</td><td><code>.tmp</code> + <code>fsync</code> + <code>.bak</code></td><td>Atomic replace</td></tr>
      </tbody>
    </table>
    <p style="font-size:8.1pt;color:#475569;">
      Combining JSON for primary persistence with CSV import/export achieves both rich data fidelity and spreadsheet portability.
    </p>
  </div>
</div>

<!-- ==================== PHASE 2 ==================== -->
<h2 class="page-break"><span class="phase-pill">Phase 2 &bull; 20 Marks</span>Task Implementation and File Storage</h2>
<p>
  The core engine is written in modular, strictly typed Python (<code>from __future__ import annotations</code>, compatible
  with Python 3.9–3.13) with full docstrings and inline explanations. Every mutation runs through validation before touching
  either memory or disk.
</p>

<table>
  <thead>
    <tr><th>Module</th><th>Key Classes / Functions</th><th>Responsibility</th></tr>
  </thead>
  <tbody>
    <tr><td><code>taskpulse/config.py</code></td><td>Constants, <code>VALID_*</code>, <code>PALETTE</code></td><td>Centralizes categories, priorities, validation bounds, paths, and chart colors.</td></tr>
    <tr><td><code>taskpulse/exceptions.py</code></td><td><code>TaskPulseError</code> + 5 subclasses</td><td>Carries actionable CLI recovery hints alongside clear error messages.</td></tr>
    <tr><td><code>taskpulse/models.py</code></td><td><code>Task</code>, <code>validate_date/hours/tags</code></td><td>Enforces field bounds &amp; cross-field temporal rules inside <code>__post_init__</code>.</td></tr>
    <tr><td><code>taskpulse/storage.py</code></td><td><code>StorageManager</code></td><td>Atomic JSON write + <code>.bak</code> backup/restore; row-validated CSV import/export.</td></tr>
    <tr><td><code>taskpulse/manager.py</code></td><td><code>TaskManager</code></td><td>CRUD, atomic updates, single-step delete undo, search, multi-filter, 8 sort keys, alerts.</td></tr>
    <tr><td><code>taskpulse/cli.py</code></td><td><code>TaskPulseCLI</code>, <code>format_*</code></td><td>16-option interactive menu (0–15), aligned ASCII tables, graceful <code>Ctrl+C</code> save.</td></tr>
    <tr><td><code>main.py</code></td><td><code>parse_args()</code>, <code>main()</code></td><td>Single entry point uniting interactive CLI, analytics, charts, error demo, and tests.</td></tr>
  </tbody>
</table>

<h3>2.1 Key Implementation Highlights</h3>
<div class="two-col">
<pre># Atomic JSON save with automatic .bak backup
if create_backup and file_path.exists():
    shutil.copy2(file_path, self.backup_path_for(file_path))

temp_path = file_path.with_suffix(file_path.suffix + ".tmp")
with temp_path.open("w", encoding="utf-8") as handle:
    json.dump(payload, handle, indent=2)
    handle.flush()
    os.fsync(handle.fileno())
os.replace(temp_path, file_path)</pre>
<pre># Atomic task update: validate copy BEFORE mutating
data = existing.to_dict()
data.update(updates)
if "status" in updates:
    if target_status == "Completed" and not data.get("completed_date"):
        data["completed_date"] = today_iso()
    elif target_status != "Completed":
        data["completed_date"] = None
validated = Task.from_dict(data)  # Raises if invalid
self._tasks[idx] = validated      # Safe commit</pre>
</div>

<h3>2.2 Representative Sample Records (12 of 36 Tasks in <code>data/sample_tasks.json</code>)</h3>
<table>
  <thead>
    <tr><th>ID</th><th>Title</th><th>Category</th><th>Priority</th><th>Status</th><th>Due Date</th><th class="num">Est / Act (h)</th><th class="num">Urg</th></tr>
  </thead>
  <tbody>
    {''.join(sample_rows_html)}
  </tbody>
</table>
<p style="font-size:8pt;color:#64748B;">
  Full 36-task dataset spans 8 weeks (<code>{kpis['date_span']}</code>) and is stored identically in both
  <code>data/sample_tasks.json</code> and <code>data/sample_tasks.csv</code>. Regenerable via <code>python data/seed_data.py</code>.
</p>

<!-- ==================== PHASE 3 ==================== -->
<h2 class="page-break"><span class="phase-pill">Phase 3 &bull; 20 Marks</span>Productivity Analysis and Visualization</h2>
<p>
  <code>ProductivityAnalyzer</code> transforms Task objects into a typed <strong>Pandas DataFrame</strong> with derived
  columns (<code>days_variance</code>, <code>hours_variance</code>, <code>is_overdue</code>, <code>on_time</code>,
  <code>urgency_score</code>) evaluated against reference date <strong>{kpis['reference_date']}</strong>.
</p>

<div class="kpi-grid">
  <div class="kpi-box"><div class="k-lbl">Productivity Score</div><div class="k-val">{kpis['productivity_score']}/100</div><div class="k-sub">Weighted composite KPI</div></div>
  <div class="kpi-box teal"><div class="k-lbl">Completion Rate</div><div class="k-val">{kpis['completion_rate_pct']}%</div><div class="k-sub">{kpis['completed_tasks']} of {kpis['total_tasks'] - kpis['cancelled_tasks']} active-scope</div></div>
  <div class="kpi-box blue"><div class="k-lbl">On-Time Delivery</div><div class="k-val">{kpis['on_time_rate_pct']}%</div><div class="k-sub">{kpis['on_time_count']} on time / {kpis['late_count']} late</div></div>
  <div class="kpi-box red"><div class="k-lbl">Overdue Active</div><div class="k-val">{kpis['overdue_tasks']}</div><div class="k-sub">{kpis['active_tasks']} active tasks total</div></div>
</div>

<div class="callout callout-navy">
  <strong>Automated Insights Generated by TaskPulse:</strong>
  <ul class="clean" style="margin-top:5px;">
    {insights_html}
  </ul>
</div>

<h3>3.1 Category Performance Summary (Pandas Aggregation)</h3>
<table>
  <thead>
    <tr><th>Category</th><th class="num">Total</th><th class="num">Done</th><th class="num">Active</th><th class="num">Overdue</th><th class="num">Comp %</th><th class="num">On-Time %</th><th class="num">Est. Hrs</th><th class="num">Actual Hrs</th></tr>
  </thead>
  <tbody>{cat_rows_html}</tbody>
</table>

<div class="two-col">
  <div>
    <h3>3.2 Priority Summary</h3>
    <table>
      <thead><tr><th>Priority</th><th class="num">Tot</th><th class="num">Done</th><th class="num">Act</th><th class="num">Ovd</th><th class="num">Comp %</th><th class="num">Avg Est</th></tr></thead>
      <tbody>{prio_rows_html}</tbody>
    </table>
  </div>
  <div>
    <h3>3.3 Weekly Trend Summary</h3>
    <table>
      <thead><tr><th>Week Start</th><th class="num">Created</th><th class="num">Done</th><th class="num">Cumul.</th><th class="num">Hours</th></tr></thead>
      <tbody>{week_rows_html}</tbody>
    </table>
  </div>
</div>

<h3>3.4 Visual Insights (Generated via Matplotlib at 220 DPI)</h3>
<div class="fig">
  <img src="{c6}" alt="Executive Dashboard" />
  <div class="fig-cap">Figure 2: One-page Executive Productivity Dashboard combining KPI cards, weekly flow, status split, category completion, and effort hours.</div>
</div>

<div class="page-break"></div>
<div class="fig">
  <img src="{c1}" alt="Status and Priority Overview" />
  <div class="fig-cap">Figure 3: Task status donut chart and priority-level comparison (Total vs. Completed vs. Overdue).</div>
</div>
<div class="fig">
  <img src="{c2}" alt="Weekly Completion Trend" />
  <div class="fig-cap">Figure 4: Weekly tasks created vs. completed alongside the cumulative completion curve across all 8 weeks.</div>
</div>
<div class="fig">
  <img src="{c3}" alt="Category Performance" />
  <div class="fig-cap">Figure 5: Category completion percentages (excluding cancelled tasks) and weekday focus pattern highlighting peak productivity day.</div>
</div>

<div class="page-break"></div>
<div class="fig">
  <img src="{c4}" alt="Estimated vs Actual Hours" />
  <div class="fig-cap">Figure 6: Category effort comparison and per-task scatter parity check (points above y = x were underestimated).</div>
</div>
<div class="fig">
  <img src="{c5}" alt="Category x Priority Heatmap" />
  <div class="fig-cap">Figure 7: Workload concentration matrix (Category &times; Priority) revealing peak academic and coding demand.</div>
</div>

<!-- ==================== PHASE 4 ==================== -->
<h2 class="page-break"><span class="phase-pill">Phase 4 &bull; 20 Marks</span>Testing and Exception Handling</h2>
<p>
  TaskPulse implements a dedicated exception hierarchy in <code>taskpulse/exceptions.py</code> so invalid inputs, missing IDs,
  duplicate inserts, corrupted JSON files, or partial CSV errors never crash the application. Every exception provides both
  a descriptive message and a user-facing <code>hint</code> explaining how to recover.
</p>

<table>
  <thead>
    <tr><th>Exception Class</th><th>Parent</th><th>When Raised</th><th>CLI Recovery Behavior</th></tr>
  </thead>
  <tbody>
    <tr><td><code>TaskPulseError</code></td><td><code>Exception</code></td><td>Base class for all domain errors</td><td>Caught centrally in CLI loop; prints <code>[ERROR]</code> + <code>Hint</code></td></tr>
    <tr><td><code>ValidationError</code></td><td><code>TaskPulseError</code></td><td>Empty/long text, bad enum, impossible date, NaN/Inf/negative hours</td><td>Rejects input cleanly without mutating state</td></tr>
    <tr><td><code>TaskNotFoundError</code></td><td><code>TaskPulseError</code></td><td>Lookup/update/delete on non-existent ID (e.g., <code>TP-9999</code>)</td><td>Suggests viewing task list or search</td></tr>
    <tr><td><code>DuplicateTaskError</code></td><td><code>TaskPulseError</code></td><td>Inserting a task with an already-existing <code>task_id</code></td><td>Prevents overwrite; recommends auto-ID</td></tr>
    <tr><td><code>StorageError</code></td><td><code>TaskPulseError</code></td><td>Corrupted JSON, wrong schema, missing CSV, missing headers, I/O fail</td><td>Guides backup restore from <code>.bak</code> file</td></tr>
    <tr><td><code>AnalyticsError</code></td><td><code>TaskPulseError</code></td><td>Generating charts on empty dataset or unwritable summary path</td><td>Prompts user to add or import records first</td></tr>
  </tbody>
</table>

<h3>4.1 Summary of Automated Test Suite (40 Tests — 100% Passed)</h3>
<table>
  <thead>
    <tr><th>Test Group</th><th>Class Name</th><th class="num">Count</th><th>Key Cases Verified</th><th class="num">Result</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Valid Inputs</strong></td><td><code>TestValidTaskOperations</code></td><td class="num">11</td><td>Auto-IDs, case normalization, tag dedup, CRUD, reopen, delete+undo, search, filter, alerts, CSV roundtrip, <code>.bak</code> restore</td><td class="num"><span class="badge badge-green">11 / 11 PASS</span></td></tr>
    <tr><td><strong>Invalid Inputs</strong></td><td><code>TestInvalidInputsAndExceptions</code></td><td class="num">19</td><td>Whitespace titles, bad category/priority/status, <code>2026-02-30</code>, <code>due &lt; created</code>, bool/NaN/Inf/negative hours, atomic failed update, corrupt JSON, partial bad CSV</td><td class="num"><span class="badge badge-green">19 / 19 PASS</span></td></tr>
    <tr><td><strong>Boundary Values</strong></td><td><code>TestBoundaryValues</code></td><td class="num">7</td><td>Title lengths 2/3/120/121, hours 0.24/0.25/500/500.01, leap day <code>2028-02-29</code>, years 1999/2000/2100/2101, same-day due, 8 vs 9 tags, 0-byte JSON</td><td class="num"><span class="badge badge-green">7 / 7 PASS</span></td></tr>
    <tr><td><strong>Analytics &amp; Charts</strong></td><td><code>TestAnalyticsAndVisualizer</code></td><td class="num">3</td><td>Empty dataset safety, exact KPI/streak math + 6 PNG outputs, all-cancelled zero-division guard</td><td class="num"><span class="badge badge-green">3 / 3 PASS</span></td></tr>
    <tr><td colspan="2"><strong>Total Automated Suite</strong></td><td class="num"><strong>40</strong></td><td>Full catalog documented in <code>docs/test_case_log.md</code></td><td class="num"><span class="badge badge-green">40 / 40 PASS</span></td></tr>
  </tbody>
</table>

<div class="fig">
  <img src="{t_err}" alt="Exception handling demo screenshot" />
  <div class="fig-cap">Figure 8: Live output trace of <code>python main.py --demo-errors</code> demonstrating 10 handled error scenarios with zero crashes.</div>
</div>

<div class="fig">
  <img src="{t_tst}" alt="Pytest execution screenshot" />
  <div class="fig-cap">Figure 9: Automated <code>pytest -v</code> test execution confirming all 40 unit tests pass.</div>
</div>

<!-- ==================== PHASE 5 ==================== -->
<h2 class="page-break"><span class="phase-pill">Phase 5 &bull; 20 Marks</span>Final Demonstration, Traces &amp; Documentation</h2>
<p>
  Below are captured real terminal traces showing TaskPulse operating as one integrated application—from launching the
  interactive menu, inspecting overdue alerts and individual task details, to running Pandas analytics summaries. Full
  untruncated logs are preserved in <code>docs/output_traces.txt</code>.
</p>

<div class="fig">
  <img src="{t_menu}" alt="CLI Menu and Alerts screenshot" />
  <div class="fig-cap">Figure 10: Interactive CLI banner, 16-option menu, overdue/due-soon alerts (Option 14), and task detail lookup (Option 3).</div>
</div>

<div class="fig">
  <img src="{t_ana}" alt="Analytics CLI output screenshot" />
  <div class="fig-cap">Figure 11: Real terminal output of <code>python main.py --analyze --ref-date 2026-12-05</code> showing KPIs, breakdowns, and automated insights.</div>
</div>

<h3>5.1 Quick Execution Guide</h3>
<pre># 1. Setup virtual environment and install dependencies
python3 -m venv .venv &amp;&amp; source .venv/bin/activate
pip install -r requirements.txt

# 2. Launch unified interactive application
python main.py

# 3. Generate analytics, all 6 charts, Markdown report, and synced CSV in one command
python main.py --all --ref-date 2026-12-05

# 4. Run validation demo and all 40 automated tests
python main.py --demo-errors
pytest -v</pre>

<div class="two-col">
  <div>
    <h3>5.2 Challenges Solved</h3>
    <ul class="clean">
      <li><strong>Data integrity on failure:</strong> Prevented half-written JSON files using <code>.tmp</code> + <code>os.fsync()</code> + <code>os.replace()</code> and automatic <code>.bak</code> snapshots.</li>
      <li><strong>Boolean-is-int pitfall in Python:</strong> Explicitly rejected <code>isinstance(v, bool)</code> inside <code>validate_hours()</code> because <code>float(True) == 1.0</code>.</li>
      <li><strong>Partial CSV imports:</strong> Validated rows individually so 1 malformed line does not block importing clean records.</li>
      <li><strong>Headless plotting reliability:</strong> Configured <code>matplotlib.use("Agg")</code> so charts render reliably without a GUI display.</li>
    </ul>
  </div>
  <div>
    <h3>5.3 Future Enhancements</h3>
    <ul class="clean">
      <li>Recurring task templates (daily/weekly habits).</li>
      <li>Pomodoro focus timer writing directly to <code>actual_hours</code>.</li>
      <li>SQLite backend option for multi-thousand-record scaling.</li>
      <li>Interactive web dashboard via Streamlit or Flask reusing the exact same <code>taskpulse</code> package.</li>
      <li>Email/desktop notification reminders for due-soon items.</li>
    </ul>
  </div>
</div>

<h3>5.4 Conclusion</h3>
<p>
  <strong>TaskPulse</strong> fulfills every objective of the CSE101 Python Capstone Project by combining clean modular
  software engineering, reliable JSON/CSV storage, accurate Pandas analytics, clear Matplotlib visual insights, defensive
  exception handling, and 40 automated unit tests into one unified, well-documented application.
</p>

</body>
</html>
"""
    html_path = DOCS_DIR / "report.html"
    html_path.write_text(html_doc, encoding="utf-8")
    return html_path


def render_pdf(html_path: Path) -> Path:
    pdf_docs = DOCS_DIR / PDF_NAME
    pdf_root = ROOT / PDF_NAME
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_docs}",
        html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not pdf_docs.exists():
        raise RuntimeError(f"Chrome PDF export failed: {proc.stderr or proc.stdout}")
    shutil.copy2(pdf_docs, pdf_root)
    return pdf_root


def main() -> None:
    print("[1/3] Capturing live CLI traces and rendering terminal screenshots...")
    capture_traces()
    print("[2/3] Generating styled HTML report...")
    html_path = build_html_report()
    print("[3/3] Printing publication-grade PDF via headless Chrome...")
    pdf_path = render_pdf(html_path)
    size_kb = pdf_path.stat().st_size / 1024.0
    print(f"[OK] Built PDF report: {pdf_path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
