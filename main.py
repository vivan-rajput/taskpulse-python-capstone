#!/usr/bin/env python3
"""Single unified entry point for TaskPulse Productivity Management System.

Usage:
    python main.py                  # Launch interactive menu-driven application
    python main.py --analyze        # Print Pandas productivity summary
    python main.py --charts         # Generate all 6 Matplotlib PNG charts
    python main.py --report         # Export Markdown summary report
    python main.py --all            # Run analytics + charts + summary report + CSV export
    python main.py --demo-errors    # Demonstrate exception handling on invalid inputs
    python main.py --run-tests      # Run automated unit test suite
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import sys
import tempfile
import unittest

from taskpulse.analytics import ProductivityAnalyzer
from taskpulse.cli import (
    TaskPulseCLI,
    format_analytics_summary,
    format_task_table,
)
from taskpulse.config import (
    APP_NAME,
    APP_TAGLINE,
    APP_VERSION,
    CHARTS_DIR,
    DATE_FORMAT,
    DEFAULT_CSV_PATH,
    DEFAULT_JSON_PATH,
    DEFAULT_SUMMARY_REPORT_PATH,
    PROJECT_ROOT,
)
from taskpulse.exceptions import TaskPulseError
from taskpulse.manager import TaskManager
from taskpulse.storage import StorageManager
from taskpulse.visualizer import ProductivityVisualizer


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="taskpulse",
        description=f"{APP_NAME} v{APP_VERSION} — {APP_TAGLINE}",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_JSON_PATH,
        help=f"Path to JSON task data file (default: {DEFAULT_JSON_PATH})",
    )
    parser.add_argument(
        "--ref-date",
        type=str,
        default=None,
        help="Optional reference date (YYYY-MM-DD) for deterministic overdue/trend metrics.",
    )
    parser.add_argument("--list", action="store_true", help="Display all tasks sorted by urgency.")
    parser.add_argument("--analyze", action="store_true", help="Print Pandas productivity analytics.")
    parser.add_argument("--charts", action="store_true", help="Generate all 6 visual insight charts.")
    parser.add_argument(
        "--charts-dir",
        type=Path,
        default=CHARTS_DIR,
        help=f"Directory to save charts (default: {CHARTS_DIR})",
    )
    parser.add_argument("--report", action="store_true", help="Export Markdown summary report.")
    parser.add_argument("--export-csv", type=Path, default=None, help="Export tasks to a CSV file.")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run analytics, generate charts, write summary report, and sync sample CSV.",
    )
    parser.add_argument(
        "--demo-errors",
        action="store_true",
        help="Run a live non-destructive demo of input validation and exception handling.",
    )
    parser.add_argument(
        "--run-tests",
        action="store_true",
        help="Run the automated unit test suite.",
    )
    return parser.parse_args(argv)


def run_error_handling_demo() -> None:
    """Showcase how TaskPulse handles invalid, boundary, and storage errors safely."""
    print("=" * 76)
    print("  TASKPULSE — EXCEPTION HANDLING & VALIDATION DEMONSTRATION (PHASE 4)")
    print("=" * 76)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        demo_json = tmp_path / "demo_tasks.json"
        manager = TaskManager(demo_json, auto_save=True)
        manager.add_task(
            title="Baseline Valid Task",
            category="Coding",
            priority="High",
            created_date="2026-12-01",
            due_date="2026-12-10",
            estimated_hours=3.0,
        )

        scenarios = [
            (
                "1. Empty Title",
                lambda: manager.add_task(title="   ", due_date="2026-12-10"),
            ),
            (
                "2. Title Too Short (2 chars < min 3)",
                lambda: manager.add_task(title="Hi", due_date="2026-12-10"),
            ),
            (
                "3. Invalid Category ('Gaming')",
                lambda: manager.add_task(title="Play match", category="Gaming", due_date="2026-12-10"),
            ),
            (
                "4. Impossible Calendar Date (2026-02-30)",
                lambda: manager.add_task(title="Leap check", due_date="2026-02-30"),
            ),
            (
                "5. Due Date Before Created Date",
                lambda: manager.add_task(
                    title="Backwards dates",
                    created_date="2026-12-10",
                    due_date="2026-12-05",
                ),
            ),
            (
                "6. Negative Estimated Hours (-2.5)",
                lambda: manager.add_task(title="Bad hours", due_date="2026-12-10", estimated_hours=-2.5),
            ),
            (
                "7. Duplicate Task ID (TP-0001)",
                lambda: manager.add_task(task_id="TP-0001", title="Duplicate", due_date="2026-12-10"),
            ),
            (
                "8. Missing Task Lookup (TP-9999)",
                lambda: manager.get_task("TP-9999"),
            ),
            (
                "9. Corrupted JSON File Detection",
                lambda: (
                    (tmp_path / "broken.json").write_text("{ invalid json", encoding="utf-8"),
                    StorageManager().load_json(tmp_path / "broken.json"),
                ),
            ),
        ]

        for label, action in scenarios:
            print(f"\n  Case {label}:")
            try:
                action()
                print("    [UNEXPECTED] No exception raised.")
            except TaskPulseError as exc:
                print(f"    Caught {type(exc).__name__}: {exc.message}")
                if exc.hint:
                    print(f"    Recovery Hint: {exc.hint}")

        # Show graceful partial CSV import
        bad_csv = tmp_path / "mixed.csv"
        bad_csv.write_text(
            "task_id,title,category,priority,status,created_date,due_date,estimated_hours\n"
            "TP-0010,Valid CSV Row,Academics,Medium,Pending,2026-12-01,2026-12-12,2.0\n"
            "TP-0011,Bad Hours Row,Academics,Medium,Pending,2026-12-01,2026-12-12,9999\n",
            encoding="utf-8",
        )
        res = manager.import_from_csv(bad_csv)
        print("\n  Case 10. Partial CSV Import (1 valid row + 1 invalid row):")
        print(f"    Added: {res['added']}, Skipped: {res['skipped']}, Errors: {len(res['errors'])}")
        for err in res["errors"]:
            print(f"    Logged Error -> {err}")

        print(f"\n  Final intact task count in demo store: {manager.count()} (zero crashes, zero data loss).")
    print("=" * 76)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    ref_date = None
    if args.ref_date:
        try:
            ref_date = datetime.strptime(args.ref_date, DATE_FORMAT).date()
        except ValueError:
            print(f"[ERROR] Invalid --ref-date '{args.ref_date}'. Expected YYYY-MM-DD.")
            return 2

    if args.demo_errors:
        run_error_handling_demo()
        return 0

    if args.run_tests:
        suite = unittest.defaultTestLoader.discover(str(PROJECT_ROOT / "tests"), pattern="test_*.py")
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1

    try:
        manager = TaskManager(args.data, auto_save=True)
    except TaskPulseError as exc:
        print(exc.format_for_cli())
        return 1

    non_interactive = any(
        [args.list, args.analyze, args.charts, args.report, args.export_csv is not None, args.all]
    )

    if not non_interactive:
        cli = TaskPulseCLI(manager, reference_date=ref_date)
        cli.run()
        return 0

    try:
        if args.list:
            sorted_tasks = manager.sort_tasks(sort_by="urgency", reference_date=ref_date)
            print(format_task_table(sorted_tasks, reference_date=ref_date))

        analyzer = ProductivityAnalyzer(manager.tasks, reference_date=ref_date)

        if args.analyze or args.all:
            print(format_analytics_summary(analyzer))

        if args.charts or args.all:
            visualizer = ProductivityVisualizer(analyzer)
            saved_charts = visualizer.generate_all_charts(args.charts_dir)
            print(f"\n[OK] Generated {len(saved_charts)} chart(s) in '{args.charts_dir}':")
            for p in saved_charts:
                print(f"  - {p.name}")

        if args.report or args.all:
            report_path = analyzer.export_markdown_summary(DEFAULT_SUMMARY_REPORT_PATH)
            print(f"[OK] Wrote Markdown summary report to '{report_path}'.")

        if args.export_csv is not None:
            csv_path = manager.export_to_csv(args.export_csv)
            print(f"[OK] Exported {manager.count()} task(s) to '{csv_path}'.")
        elif args.all:
            csv_path = manager.export_to_csv(DEFAULT_CSV_PATH)
            print(f"[OK] Synced {manager.count()} task(s) to '{csv_path}'.")
    except TaskPulseError as exc:
        print(exc.format_for_cli())
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
