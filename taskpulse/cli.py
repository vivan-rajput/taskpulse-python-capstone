"""Interactive menu-driven CLI interface for TaskPulse."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Optional
import unittest

from .analytics import ProductivityAnalyzer
from .config import (
    APP_NAME,
    APP_TAGLINE,
    APP_VERSION,
    CHARTS_DIR,
    DEFAULT_CSV_PATH,
    DEFAULT_SUMMARY_REPORT_PATH,
    PROJECT_ROOT,
    VALID_CATEGORIES,
    VALID_PRIORITIES,
    VALID_STATUSES,
)
from .exceptions import TaskPulseError
from .manager import TaskManager
from .models import Task, today_iso
from .visualizer import ProductivityVisualizer


def _truncate(text: str, width: int) -> str:
    if len(text) <= width:
        return text
    return text[: max(1, width - 3)] + "..."


def format_task_table(tasks: list[Task], *, reference_date: Optional[date] = None) -> str:
    """Format a list of Task objects into a clean aligned ASCII table."""
    if not tasks:
        return "  (No matching tasks found.)"

    headers = ("ID", "Title", "Category", "Priority", "Status", "Due Date", "Est/Act h", "Urg")
    widths = (8, 34, 10, 8, 12, 11, 10, 4)

    def _row(cells: tuple[str, ...]) -> str:
        parts = []
        for idx, (cell, width) in enumerate(zip(cells, widths)):
            if idx == len(cells) - 1:
                parts.append(cell.rjust(width))
            else:
                parts.append(_truncate(cell, width).ljust(width))
        return " | ".join(parts)

    sep = "-+-".join("-" * w for w in widths)
    lines = [_row(headers), sep]
    for task in tasks:
        flag = "!" if task.is_overdue(reference_date) else " "
        act_str = "-" if task.actual_hours is None else f"{task.actual_hours:.1f}"
        hrs_str = f"{task.estimated_hours:.1f}/{act_str}"
        urg_str = str(task.urgency_score(reference_date)) if task.urgency_score(reference_date) > 0 else "-"
        lines.append(
            _row(
                (
                    task.task_id,
                    task.title,
                    task.category,
                    task.priority,
                    task.status,
                    f"{task.due_date}{flag}",
                    hrs_str,
                    urg_str,
                )
            )
        )
    lines.append(sep)
    lines.append(f"  Showing {len(tasks)} task(s).  (! indicates overdue active task)")
    return "\n".join(lines)


def format_task_detail(task: Task, *, reference_date: Optional[date] = None) -> str:
    """Render full details of a single task."""
    on_time = task.is_completed_on_time()
    timing = "On Time" if on_time is True else "Late" if on_time is False else "N/A"
    tags_str = ", ".join(f"#{t}" for t in task.tags) if task.tags else "(none)"
    act_str = "Not logged" if task.actual_hours is None else f"{task.actual_hours:.2f} hrs"
    overdue_str = "YES (OVERDUE)" if task.is_overdue(reference_date) else "No"

    return "\n".join(
        [
            "=" * 70,
            f"  TASK DETAIL: {task.task_id} — {task.title}",
            "=" * 70,
            f"  Category        : {task.category}",
            f"  Priority        : {task.priority}   (Urgency Score: {task.urgency_score(reference_date)}/90)",
            f"  Status          : {task.status}   (Overdue: {overdue_str})",
            f"  Created Date    : {task.created_date}",
            f"  Due Date        : {task.due_date}   (Days left: {task.days_until_due(reference_date)})",
            f"  Completed Date  : {task.completed_date or '—'}   (Delivery: {timing})",
            f"  Estimated Hours : {task.estimated_hours:.2f} hrs",
            f"  Actual Hours    : {act_str}",
            f"  Tags            : {tags_str}",
            f"  Description     : {task.description or '(none)'}",
            f"  Notes           : {task.notes or '(none)'}",
            f"  Last Updated    : {task.updated_at}",
            "=" * 70,
        ]
    )


def format_analytics_summary(analyzer: ProductivityAnalyzer) -> str:
    """Render Pandas KPIs, breakdowns, and automated insights for terminal display."""
    kpis = analyzer.summary_kpis()
    cat_df = analyzer.category_summary()
    prio_df = analyzer.priority_summary()
    insights = analyzer.generate_insights()

    lines = [
        "=" * 76,
        f"  {APP_NAME} PRODUCTIVITY ANALYTICS SUMMARY  (Ref Date: {kpis['reference_date']})",
        "=" * 76,
        f"  Dataset Span          : {kpis['date_span']}",
        f"  Total Tasks           : {kpis['total_tasks']}  "
        f"(Completed: {kpis['completed_tasks']}, In Progress: {kpis['in_progress_tasks']}, "
        f"Pending: {kpis['pending_tasks']}, Cancelled: {kpis['cancelled_tasks']})",
        f"  Overdue Active Tasks  : {kpis['overdue_tasks']}",
        f"  Completion Rate       : {kpis['completion_rate_pct']}%  (excl. cancelled)",
        f"  On-Time Delivery Rate : {kpis['on_time_rate_pct']}%  "
        f"({kpis['on_time_count']} on time / {kpis['late_count']} late)",
        f"  Avg Days Variance     : {kpis['avg_days_variance']:+.2f} days  (negative = early)",
        f"  Estimated vs Actual   : {kpis['total_estimated_hours']:.2f}h est  |  "
        f"{kpis['total_actual_hours']:.2f}h logged  "
        f"(Accuracy: {kpis['estimation_accuracy_pct']}%)",
        f"  Streaks               : Longest {kpis['longest_streak_days']} day(s)  |  "
        f"Current {kpis['current_streak_days']} day(s)",
        f"  Peak Weekday          : {kpis['peak_weekday']}",
        f"  Productivity Score    : {kpis['productivity_score']} / 100",
        "",
        "  --- Category Breakdown ---",
    ]
    if cat_df.empty:
        lines.append("  (No data)")
    else:
        lines.append(
            f"  {'Category':<11} {'Tot':>4} {'Done':>5} {'Act':>4} {'Ovd':>4} {'Comp%':>7} {'OnTm%':>7} {'EstH':>6} {'ActH':>6}"
        )
        lines.append("  " + "-" * 62)
        for _, r in cat_df.iterrows():
            lines.append(
                f"  {r['category']:<11} {int(r['total']):>4} {int(r['completed']):>5} "
                f"{int(r['active']):>4} {int(r['overdue']):>4} "
                f"{r['completion_rate_pct']:>6.1f}% {r['on_time_rate_pct']:>6.1f}% "
                f"{r['est_hours']:>6.1f} {r['actual_hours']:>6.1f}"
            )

    lines.extend(["", "  --- Priority Breakdown ---"])
    if prio_df.empty:
        lines.append("  (No data)")
    else:
        lines.append(
            f"  {'Priority':<10} {'Tot':>4} {'Done':>5} {'Act':>4} {'Ovd':>4} {'Comp%':>7} {'AvgEst':>7}"
        )
        lines.append("  " + "-" * 48)
        for _, r in prio_df.iterrows():
            lines.append(
                f"  {r['priority']:<10} {int(r['total']):>4} {int(r['completed']):>5} "
                f"{int(r['active']):>4} {int(r['overdue']):>4} "
                f"{r['completion_rate_pct']:>6.1f}% {r['avg_est_hours']:>6.2f}h"
            )

    lines.extend(["", "  --- Automated Insights ---"])
    for idx, insight in enumerate(insights, start=1):
        lines.append(f"  {idx}. {insight}")
    lines.append("=" * 76)
    return "\n".join(lines)


class TaskPulseCLI:
    """Interactive menu controller connecting user prompts to TaskManager & Analytics."""

    def __init__(self, manager: TaskManager, *, reference_date: Optional[date] = None) -> None:
        self.manager = manager
        self.reference_date = reference_date

    def _prompt(self, label: str, default: Optional[str] = None) -> str:
        suffix = f" [{default}]" if default is not None and default != "" else ""
        raw = input(f"  {label}{suffix}: ").strip()
        if not raw and default is not None:
            return default
        return raw

    def _print_banner(self) -> None:
        alerts = self.manager.get_alerts(reference_date=self.reference_date)
        inner = 72
        line1 = f"{APP_NAME} v{APP_VERSION} — {APP_TAGLINE}"
        line2 = (
            f"Data File: {_truncate(self.manager.data_path.name, 22):<22}  "
            f"Tasks: {self.manager.count():<3}  "
            f"Overdue: {len(alerts['overdue']):<2}  "
            f"Due Soon: {len(alerts['due_soon']):<2}"
        )
        print()
        print("+" + "-" * inner + "+")
        print(f"|  {line1:<{inner - 4}}  |")
        print(f"|  {line2:<{inner - 4}}  |")
        print("+" + "-" * inner + "+")

    @staticmethod
    def _print_menu() -> None:
        print(
            """
  [TASK MANAGEMENT]                    [ANALYTICS & VISUALIZATION]
   1. Add New Task                      9. View Productivity Summary (Pandas)
   2. View All Tasks (Sorted)          10. Generate All Visual Charts (PNG)
   3. View Single Task Details         11. Export Markdown Summary Report
   4. Update Task
   5. Change Status / Mark Complete    [STORAGE & DIAGNOSTICS]
   6. Search Tasks                     12. Export Tasks to CSV
   7. Filter Tasks                     13. Import Tasks from CSV
   8. Delete Task (or Undo Last)       14. View Overdue & Due-Soon Alerts
                                       15. Run Built-In Unit Test Suite
   0. Save & Exit
"""
        )

    def run(self) -> None:
        """Start the interactive menu loop with graceful exception recovery."""
        while True:
            try:
                self._print_banner()
                self._print_menu()
                choice = input("  Select an option (0-15): ").strip()
                print()

                if choice == "0":
                    self.manager.save()
                    print(f"  [OK] Saved {self.manager.count()} task(s) to '{self.manager.data_path}'. Goodbye!")
                    break
                if choice == "1":
                    self._handle_add()
                elif choice == "2":
                    self._handle_view_all()
                elif choice == "3":
                    self._handle_view_detail()
                elif choice == "4":
                    self._handle_update()
                elif choice == "5":
                    self._handle_change_status()
                elif choice == "6":
                    self._handle_search()
                elif choice == "7":
                    self._handle_filter()
                elif choice == "8":
                    self._handle_delete_or_undo()
                elif choice == "9":
                    self._handle_analytics()
                elif choice == "10":
                    self._handle_charts()
                elif choice == "11":
                    self._handle_markdown_report()
                elif choice == "12":
                    self._handle_export_csv()
                elif choice == "13":
                    self._handle_import_csv()
                elif choice == "14":
                    self._handle_alerts()
                elif choice == "15":
                    self._handle_run_tests()
                else:
                    print("  [WARN] Invalid menu option. Please enter a number between 0 and 15.")
            except TaskPulseError as exc:
                print(f"  {exc.format_for_cli()}")
            except (KeyboardInterrupt, EOFError):
                print("\n  [INFO] Session interrupted. Saving changes before exit...")
                try:
                    self.manager.save()
                except TaskPulseError as save_exc:
                    print(f"  {save_exc.format_for_cli()}")
                break
            except Exception as exc:  # Defensive catch-all so UI never crashes unexpectedly
                print(f"  [ERROR] Unexpected error occurred: {exc}")

    def _handle_add(self) -> None:
        print("  --- Add New Task ---")
        print(f"  Categories : {', '.join(VALID_CATEGORIES)}")
        print(f"  Priorities : {', '.join(VALID_PRIORITIES)}")
        title = self._prompt("Title (3-120 chars)")
        description = self._prompt("Description (optional)", "")
        category = self._prompt("Category", "Academics")
        priority = self._prompt("Priority", "Medium")
        due_date = self._prompt("Due date (YYYY-MM-DD)", today_iso())
        est_hours = self._prompt("Estimated hours (0.25-500)", "2.0")
        tags = self._prompt("Tags (comma-separated, optional)", "")
        notes = self._prompt("Notes (optional)", "")

        task = self.manager.add_task(
            title=title,
            description=description,
            category=category,
            priority=priority,
            due_date=due_date,
            estimated_hours=est_hours,  # type: ignore[arg-type]
            tags=tags,
            notes=notes,
        )
        print(f"\n  [OK] Created task {task.task_id}: '{task.title}' (saved automatically).")

    def _handle_view_all(self) -> None:
        print(f"  Sort options: {', '.join(self.manager.SORT_OPTIONS)}")
        sort_by = self._prompt("Sort by", "urgency")
        tasks = self.manager.sort_tasks(sort_by=sort_by, reference_date=self.reference_date)
        print()
        print(format_task_table(tasks, reference_date=self.reference_date))

    def _handle_view_detail(self) -> None:
        task_id = self._prompt("Enter Task ID (e.g., TP-0001)")
        task = self.manager.get_task(task_id)
        print()
        print(format_task_detail(task, reference_date=self.reference_date))

    def _handle_update(self) -> None:
        task_id = self._prompt("Enter Task ID to update")
        existing = self.manager.get_task(task_id)
        print("  Press Enter to keep the current value.")
        updates = {
            "title": self._prompt("Title", existing.title),
            "description": self._prompt("Description", existing.description),
            "category": self._prompt("Category", existing.category),
            "priority": self._prompt("Priority", existing.priority),
            "due_date": self._prompt("Due date (YYYY-MM-DD)", existing.due_date),
            "estimated_hours": self._prompt("Estimated hours", str(existing.estimated_hours)),
            "tags": self._prompt("Tags (comma-separated)", ", ".join(existing.tags)),
            "notes": self._prompt("Notes", existing.notes),
        }
        updated = self.manager.update_task(existing.task_id, **updates)
        print(f"\n  [OK] Updated task {updated.task_id}: '{updated.title}'.")

    def _handle_change_status(self) -> None:
        task_id = self._prompt("Enter Task ID")
        existing = self.manager.get_task(task_id)
        print(f"  Current status: {existing.status}")
        print(f"  Valid statuses: {', '.join(VALID_STATUSES)}")
        new_status = self._prompt("New status", "Completed")
        comp_date = None
        actual_hrs = None
        if new_status.strip().lower() == "completed":
            comp_date = self._prompt("Completed date (YYYY-MM-DD)", today_iso())
            raw_act = self._prompt(
                "Actual hours spent (optional)",
                "" if existing.actual_hours is None else str(existing.actual_hours),
            )
            actual_hrs = raw_act if raw_act else None
        updated = self.manager.change_status(
            existing.task_id,
            new_status,
            completed_date=comp_date,
            actual_hours=actual_hrs,  # type: ignore[arg-type]
        )
        print(f"\n  [OK] Task {updated.task_id} status changed to '{updated.status}'.")

    def _handle_search(self) -> None:
        query = self._prompt("Enter search keyword / tag / ID")
        results = self.manager.search_tasks(query)
        print()
        print(format_task_table(results, reference_date=self.reference_date))

    def _handle_filter(self) -> None:
        print("  Leave any field blank to skip that filter.")
        category = self._prompt(f"Category ({'/'.join(VALID_CATEGORIES)})", "") or None
        priority = self._prompt(f"Priority ({'/'.join(VALID_PRIORITIES)})", "") or None
        status = self._prompt(f"Status ({'/'.join(VALID_STATUSES)})", "") or None
        tag = self._prompt("Tag", "") or None
        overdue_ans = self._prompt("Overdue only? (y/n)", "n").lower()
        results = self.manager.filter_tasks(
            category=category,
            priority=priority,
            status=status,
            tag=tag,
            overdue_only=overdue_ans in {"y", "yes"},
            reference_date=self.reference_date,
        )
        print()
        print(format_task_table(results, reference_date=self.reference_date))

    def _handle_delete_or_undo(self) -> None:
        sub = self._prompt("Type 'D' to delete a task or 'U' to undo last delete", "D").upper()
        if sub == "U":
            restored = self.manager.undo_last_delete()
            print(f"  [OK] Restored task {restored.task_id}: '{restored.title}'.")
            return
        task_id = self._prompt("Enter Task ID to delete")
        task = self.manager.get_task(task_id)
        confirm = self._prompt(f"Confirm delete {task.task_id} '{task.title}'? (y/n)", "n").lower()
        if confirm in {"y", "yes"}:
            self.manager.delete_task(task.task_id)
            print(f"  [OK] Deleted {task.task_id}. (Choose option 8 -> U to undo during this session.)")
        else:
            print("  [INFO] Delete cancelled.")

    def _handle_analytics(self) -> None:
        analyzer = ProductivityAnalyzer(self.manager.tasks, reference_date=self.reference_date)
        print(format_analytics_summary(analyzer))

    def _handle_charts(self) -> None:
        out_dir = self._prompt("Output folder for charts", str(CHARTS_DIR))
        analyzer = ProductivityAnalyzer(self.manager.tasks, reference_date=self.reference_date)
        visualizer = ProductivityVisualizer(analyzer)
        paths = visualizer.generate_all_charts(out_dir)
        print(f"  [OK] Generated {len(paths)} chart(s):")
        for path in paths:
            print(f"       - {path}")

    def _handle_markdown_report(self) -> None:
        out_file = self._prompt("Output path for Markdown summary", str(DEFAULT_SUMMARY_REPORT_PATH))
        analyzer = ProductivityAnalyzer(self.manager.tasks, reference_date=self.reference_date)
        saved = analyzer.export_markdown_summary(out_file)
        print(f"  [OK] Exported summary report to '{saved}'.")

    def _handle_export_csv(self) -> None:
        out_file = self._prompt("CSV export path", str(DEFAULT_CSV_PATH))
        saved = self.manager.export_to_csv(out_file)
        print(f"  [OK] Exported {self.manager.count()} task(s) to '{saved}'.")

    def _handle_import_csv(self) -> None:
        src_file = self._prompt("CSV file path to import")
        result = self.manager.import_from_csv(Path(src_file), skip_duplicates=True)
        print(
            f"  [OK] Import complete — Added: {result['added']}, "
            f"Skipped duplicates: {result['skipped']}, Row errors: {len(result['errors'])}."
        )
        for err in result["errors"]:
            print(f"       [ROW ERROR] {err}")

    def _handle_alerts(self) -> None:
        alerts = self.manager.get_alerts(reference_date=self.reference_date, soon_days=3)
        print("  === OVERDUE TASKS ===")
        print(format_task_table(alerts["overdue"], reference_date=self.reference_date))
        print("\n  === DUE TODAY ===")
        print(format_task_table(alerts["due_today"], reference_date=self.reference_date))
        print("\n  === DUE WITHIN 3 DAYS ===")
        print(format_task_table(alerts["due_soon"], reference_date=self.reference_date))

    @staticmethod
    def _handle_run_tests() -> None:
        tests_dir = PROJECT_ROOT / "tests"
        print(f"  Running unittest discovery in '{tests_dir}'...\n")
        suite = unittest.defaultTestLoader.discover(str(tests_dir), pattern="test_*.py")
        runner = unittest.TextTestRunner(verbosity=2)
        runner.run(suite)
