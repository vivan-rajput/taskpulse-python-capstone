"""Comprehensive automated test suite for TaskPulse (Valid, Invalid, and Boundary cases).

Run with either:
    python -m unittest discover -s tests -v
    pytest -v
"""

from __future__ import annotations

from datetime import date
import math
from pathlib import Path
import tempfile
import unittest

from taskpulse.analytics import ProductivityAnalyzer
from taskpulse.cli import format_analytics_summary, format_task_detail, format_task_table
from taskpulse.config import (
    MAX_ACTUAL_HOURS,
    MAX_ESTIMATED_HOURS,
    MAX_TAGS,
    MAX_TITLE_LENGTH,
    MIN_ESTIMATED_HOURS,
    MIN_TITLE_LENGTH,
)
from taskpulse.exceptions import (
    AnalyticsError,
    DuplicateTaskError,
    StorageError,
    TaskNotFoundError,
    ValidationError,
)
from taskpulse.manager import TaskManager
from taskpulse.models import Task
from taskpulse.storage import StorageManager
from taskpulse.visualizer import ProductivityVisualizer


REF_DATE = date(2026, 12, 5)


class TestValidTaskOperations(unittest.TestCase):
    """Valid input test cases for Task model, CRUD lifecycle, search, filter, sort."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.data_file = self.tmp_dir / "tasks.json"
        self.manager = TaskManager(self.data_file, auto_save=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_v01_add_task_auto_id_and_persistence(self) -> None:
        t1 = self.manager.add_task(
            title="Study Python Decorators",
            category="coding",  # Case-insensitive normalization
            priority="high",
            created_date="2026-12-01",
            due_date="2026-12-08",
            estimated_hours=2.5,
            tags="#Python, OOP, python",  # Strips '#', deduplicates
        )
        self.assertEqual(t1.task_id, "TP-0001")
        self.assertEqual(t1.category, "Coding")
        self.assertEqual(t1.priority, "High")
        self.assertEqual(t1.tags, ["python", "oop"])

        reloaded = TaskManager(self.data_file)
        self.assertEqual(reloaded.count(), 1)
        self.assertEqual(reloaded.get_task("tp-0001").title, "Study Python Decorators")

    def test_v02_sequential_ids_never_reuse_deleted_id(self) -> None:
        self.manager.add_task(title="First Task", due_date="2026-12-10", created_date="2026-12-01")
        t2 = self.manager.add_task(title="Second Task", due_date="2026-12-10", created_date="2026-12-01")
        self.manager.delete_task(t2.task_id)
        t3 = self.manager.add_task(title="Third Task", due_date="2026-12-10", created_date="2026-12-01")
        self.assertEqual(t3.task_id, "TP-0002")  # Highest remaining was TP-0001
        self.manager.delete_task("TP-0001")
        t4 = self.manager.add_task(title="Fourth Task", due_date="2026-12-10", created_date="2026-12-01")
        self.assertEqual(t4.task_id, "TP-0003")

    def test_v03_update_task_fields(self) -> None:
        task = self.manager.add_task(
            title="Initial Title",
            category="Personal",
            priority="Low",
            created_date="2026-12-01",
            due_date="2026-12-10",
            estimated_hours=1.0,
        )
        updated = self.manager.update_task(
            task.task_id,
            title="Updated Capstone Title",
            priority="Urgent",
            estimated_hours=4.5,
        )
        self.assertEqual(updated.title, "Updated Capstone Title")
        self.assertEqual(updated.priority, "Urgent")
        self.assertEqual(updated.estimated_hours, 4.5)

    def test_v04_status_transition_complete_and_reopen(self) -> None:
        task = self.manager.add_task(
            title="Write Unit Tests",
            created_date="2026-12-01",
            due_date="2026-12-06",
            estimated_hours=2.0,
        )
        done = self.manager.change_status(
            task.task_id, "Completed", completed_date="2026-12-05", actual_hours=1.75
        )
        self.assertEqual(done.status, "Completed")
        self.assertEqual(done.completed_date, "2026-12-05")
        self.assertEqual(done.actual_hours, 1.75)
        self.assertTrue(done.is_completed_on_time())

        reopened = self.manager.change_status(task.task_id, "In Progress")
        self.assertEqual(reopened.status, "In Progress")
        self.assertIsNone(reopened.completed_date)

    def test_v05_delete_and_undo_last_delete(self) -> None:
        t = self.manager.add_task(title="Temporary Task", created_date="2026-12-01", due_date="2026-12-10")
        self.manager.delete_task(t.task_id)
        self.assertEqual(self.manager.count(), 0)
        restored = self.manager.undo_last_delete()
        self.assertEqual(restored.task_id, t.task_id)
        self.assertEqual(self.manager.count(), 1)

    def test_v06_search_across_fields(self) -> None:
        self.manager.add_task(
            title="Pandas Analysis",
            description="Groupby and pivot tables",
            category="Academics",
            created_date="2026-12-01",
            due_date="2026-12-10",
            tags=["data", "cse101"],
        )
        self.manager.add_task(
            title="Morning Run",
            category="Health",
            created_date="2026-12-01",
            due_date="2026-12-10",
            notes="Wear trail shoes",
        )
        self.assertEqual(len(self.manager.search_tasks("pivot")), 1)
        self.assertEqual(len(self.manager.search_tasks("cse101")), 1)
        self.assertEqual(len(self.manager.search_tasks("trail")), 1)
        self.assertEqual(len(self.manager.search_tasks("nonexistent_xyz")), 0)

    def test_v07_multi_criteria_filter_and_alerts(self) -> None:
        self.manager.add_task(
            title="Overdue Math HW",
            category="Academics",
            priority="High",
            created_date="2026-11-20",
            due_date="2026-12-02",
        )
        self.manager.add_task(
            title="Due Today Code",
            category="Coding",
            priority="Urgent",
            created_date="2026-12-01",
            due_date="2026-12-05",
        )
        self.manager.add_task(
            title="Due Soon Report",
            category="Academics",
            priority="Medium",
            created_date="2026-12-01",
            due_date="2026-12-07",
        )
        self.assertEqual(len(self.manager.filter_tasks(overdue_only=True, reference_date=REF_DATE)), 1)
        self.assertEqual(len(self.manager.filter_tasks(category="Academics", status="Pending")), 2)
        self.assertEqual(len(self.manager.filter_tasks(due_within_days=2, reference_date=REF_DATE)), 2)

        alerts = self.manager.get_alerts(reference_date=REF_DATE, soon_days=3)
        self.assertEqual(len(alerts["overdue"]), 1)
        self.assertEqual(len(alerts["due_today"]), 1)
        self.assertEqual(len(alerts["due_soon"]), 1)

    def test_v08_sort_by_urgency_and_other_keys(self) -> None:
        t_low = self.manager.add_task(
            title="Future Low Task", priority="Low", created_date="2026-12-01", due_date="2026-12-25", estimated_hours=5.0
        )
        t_over = self.manager.add_task(
            title="Overdue High Task", priority="High", created_date="2026-11-25", due_date="2026-12-01", estimated_hours=1.0
        )
        t_done = self.manager.add_task(
            title="Completed Urgent", priority="Urgent", status="Completed",
            created_date="2026-11-25", due_date="2026-12-01", completed_date="2026-12-01", estimated_hours=2.0
        )
        by_urg = self.manager.sort_tasks(sort_by="urgency", reference_date=REF_DATE)
        self.assertEqual([t.task_id for t in by_urg], [t_over.task_id, t_low.task_id, t_done.task_id])

        by_hrs = self.manager.sort_tasks(sort_by="estimated_hours")
        self.assertEqual([t.task_id for t in by_hrs], [t_over.task_id, t_done.task_id, t_low.task_id])

    def test_v09_csv_export_and_reimport_roundtrip(self) -> None:
        self.manager.add_task(
            title="Roundtrip Task One",
            category="Finance",
            priority="Medium",
            status="Completed",
            created_date="2026-11-10",
            due_date="2026-11-15",
            completed_date="2026-11-14",
            estimated_hours=1.5,
            actual_hours=1.25,
            tags=["budget", "nov"],
        )
        csv_path = self.tmp_dir / "export.csv"
        self.manager.export_to_csv(csv_path)

        fresh = TaskManager(self.tmp_dir / "fresh.json")
        res = fresh.import_from_csv(csv_path)
        self.assertEqual(res["added"], 1)
        self.assertEqual(res["skipped"], 0)
        self.assertEqual(res["errors"], [])
        self.assertEqual(fresh.get_task("TP-0001").tags, ["budget", "nov"])

        # Re-importing skips duplicate ID
        dup_res = fresh.import_from_csv(csv_path, skip_duplicates=True)
        self.assertEqual(dup_res["added"], 0)
        self.assertEqual(dup_res["skipped"], 1)

    def test_v10_backup_recovery_restores_previous_state(self) -> None:
        self.manager.add_task(title="Original Task", created_date="2026-12-01", due_date="2026-12-10")
        self.manager.add_task(title="Second Task", created_date="2026-12-01", due_date="2026-12-10")
        # Corrupt the primary file after backup exists
        self.data_file.write_text("{corrupt!", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.manager.load()
        restored = self.manager.storage.recover_from_backup(self.data_file)
        self.assertEqual(len(restored), 1)
        self.assertEqual(restored[0].title, "Original Task")

    def test_v11_cli_formatters_output_strings(self) -> None:
        t = self.manager.add_task(title="Display Check", created_date="2026-12-01", due_date="2026-12-10")
        self.assertIn("TP-0001", format_task_table([t], reference_date=REF_DATE))
        self.assertIn("TASK DETAIL", format_task_detail(t, reference_date=REF_DATE))
        self.assertIn("No matching tasks", format_task_table([]))


class TestInvalidInputsAndExceptions(unittest.TestCase):
    """Invalid input test cases verifying strict ValidationError/StorageError behavior."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.manager = TaskManager(self.tmp_dir / "tasks.json", auto_save=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_i01_empty_and_whitespace_title_rejected(self) -> None:
        for bad in ("", "   ", "\t\n"):
            with self.assertRaises(ValidationError):
                self.manager.add_task(title=bad, due_date="2026-12-10")

    def test_i02_invalid_category_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.add_task(title="Valid Title", category="Entertainment", due_date="2026-12-10")

    def test_i03_invalid_priority_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.add_task(title="Valid Title", priority="Critical", due_date="2026-12-10")

    def test_i04_invalid_status_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.add_task(title="Valid Title", status="Archived", due_date="2026-12-10")

    def test_i05_bad_date_formats_and_impossible_dates(self) -> None:
        for bad_date in ("05-12-2026", "2026/12/05", "2026-02-30", "2026-13-01", "not-a-date", "2025-02-29"):
            with self.assertRaises(ValidationError):
                self.manager.add_task(title="Date Test", created_date="2025-01-01", due_date=bad_date)

    def test_i06_due_date_before_created_date_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.add_task(title="Backwards Task", created_date="2026-12-10", due_date="2026-12-09")

    def test_i07_completed_date_before_created_date_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.add_task(
                title="Time Travel Task",
                status="Completed",
                created_date="2026-12-05",
                due_date="2026-12-10",
                completed_date="2026-12-04",
            )

    def test_i08_completed_date_set_on_pending_task_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.add_task(
                title="Inconsistent Status",
                status="Pending",
                created_date="2026-12-01",
                due_date="2026-12-10",
                completed_date="2026-12-03",
            )

    def test_i09_non_numeric_bool_nan_inf_hours_rejected(self) -> None:
        for bad_hrs in ("abc", True, False, float("nan"), float("inf"), -math.inf, -1.0):
            with self.assertRaises(ValidationError):
                self.manager.add_task(
                    title="Hours Test",
                    created_date="2026-12-01",
                    due_date="2026-12-10",
                    estimated_hours=bad_hrs,  # type: ignore[arg-type]
                )

    def test_i10_invalid_task_id_and_missing_task(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.get_task("TASK-1")
        with self.assertRaises(TaskNotFoundError):
            self.manager.get_task("TP-9999")

    def test_i11_duplicate_task_id_rejected(self) -> None:
        self.manager.add_task(task_id="TP-0050", title="Original", created_date="2026-12-01", due_date="2026-12-10")
        with self.assertRaises(DuplicateTaskError):
            self.manager.add_task(task_id="TP-0050", title="Duplicate", created_date="2026-12-01", due_date="2026-12-10")

    def test_i12_failed_update_does_not_mutate_existing_record(self) -> None:
        t = self.manager.add_task(
            title="Atomic Check",
            priority="High",
            created_date="2026-12-01",
            due_date="2026-12-10",
        )
        with self.assertRaises(ValidationError):
            self.manager.update_task(t.task_id, title="Changed", due_date="2020-01-01")
        # Title must remain intact after failed update
        self.assertEqual(self.manager.get_task(t.task_id).title, "Atomic Check")

    def test_i13_unsupported_update_field_rejected(self) -> None:
        t = self.manager.add_task(title="Valid", created_date="2026-12-01", due_date="2026-12-10")
        with self.assertRaises(ValidationError):
            self.manager.update_task(t.task_id, owner="Unknown")

    def test_i14_empty_search_and_bad_sort_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.search_tasks("   ")
        with self.assertRaises(ValidationError):
            self.manager.sort_tasks(sort_by="random_key")

    def test_i15_invalid_tag_characters_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.add_task(title="Bad Tag", created_date="2026-12-01", due_date="2026-12-10", tags=["ok", "bad@tag!"])

    def test_i16_undo_when_nothing_deleted_raises(self) -> None:
        with self.assertRaises(ValidationError):
            self.manager.undo_last_delete()

    def test_i17_corrupted_json_and_bad_schema(self) -> None:
        bad = self.tmp_dir / "bad.json"
        bad.write_text("{not valid", encoding="utf-8")
        with self.assertRaises(StorageError):
            StorageManager().load_json(bad)

        wrong_schema = self.tmp_dir / "wrong.json"
        wrong_schema.write_text('{"foo": "bar"}', encoding="utf-8")
        with self.assertRaises(StorageError):
            StorageManager().load_json(wrong_schema)

    def test_i18_missing_csv_and_missing_required_columns(self) -> None:
        with self.assertRaises(StorageError):
            self.manager.import_from_csv(self.tmp_dir / "does_not_exist.csv")

        bad_csv = self.tmp_dir / "no_cols.csv"
        bad_csv.write_text("col_a,col_b\n1,2\n", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.manager.import_from_csv(bad_csv)

    def test_i19_partial_csv_import_isolates_bad_rows(self) -> None:
        mixed = self.tmp_dir / "mixed.csv"
        mixed.write_text(
            "task_id,title,category,priority,status,created_date,due_date,estimated_hours\n"
            "TP-0001,Good Row One,Coding,High,Pending,2026-12-01,2026-12-10,2.0\n"
            "TP-0002,Bad Category Row,Movies,High,Pending,2026-12-01,2026-12-10,2.0\n"
            "TP-0003,Good Row Two,Health,Low,Pending,2026-12-01,2026-12-12,1.0\n",
            encoding="utf-8",
        )
        res = self.manager.import_from_csv(mixed)
        self.assertEqual(res["added"], 2)
        self.assertEqual(len(res["errors"]), 1)
        self.assertIn("Row 3", res["errors"][0])


class TestBoundaryValues(unittest.TestCase):
    """Exact minimum, maximum, and edge-case boundary tests."""

    def test_b01_title_min_and_max_length_boundaries(self) -> None:
        ok_min = Task(task_id="TP-0001", title="A" * MIN_TITLE_LENGTH, created_date="2026-12-01", due_date="2026-12-01")
        ok_max = Task(task_id="TP-0002", title="B" * MAX_TITLE_LENGTH, created_date="2026-12-01", due_date="2026-12-01")
        self.assertEqual(len(ok_min.title), MIN_TITLE_LENGTH)
        self.assertEqual(len(ok_max.title), MAX_TITLE_LENGTH)

        with self.assertRaises(ValidationError):
            Task(task_id="TP-0003", title="A" * (MIN_TITLE_LENGTH - 1), created_date="2026-12-01", due_date="2026-12-01")
        with self.assertRaises(ValidationError):
            Task(task_id="TP-0004", title="B" * (MAX_TITLE_LENGTH + 1), created_date="2026-12-01", due_date="2026-12-01")

    def test_b02_estimated_and_actual_hours_boundaries(self) -> None:
        t_min = Task(
            task_id="TP-0001", title="Min Hours", created_date="2026-12-01", due_date="2026-12-01",
            estimated_hours=MIN_ESTIMATED_HOURS, actual_hours=0.0,
        )
        t_max = Task(
            task_id="TP-0002", title="Max Hours", created_date="2026-12-01", due_date="2026-12-01",
            estimated_hours=MAX_ESTIMATED_HOURS, actual_hours=MAX_ACTUAL_HOURS,
        )
        self.assertEqual(t_min.estimated_hours, MIN_ESTIMATED_HOURS)
        self.assertEqual(t_min.actual_hours, 0.0)
        self.assertEqual(t_max.estimated_hours, MAX_ESTIMATED_HOURS)
        self.assertEqual(t_max.actual_hours, MAX_ACTUAL_HOURS)

        with self.assertRaises(ValidationError):
            Task(task_id="TP-0003", title="Zero Est", created_date="2026-12-01", due_date="2026-12-01", estimated_hours=0.0)
        with self.assertRaises(ValidationError):
            Task(task_id="TP-0004", title="Too Small Est", created_date="2026-12-01", due_date="2026-12-01", estimated_hours=0.24)
        with self.assertRaises(ValidationError):
            Task(task_id="TP-0005", title="Too Large Est", created_date="2026-12-01", due_date="2026-12-01", estimated_hours=500.01)
        with self.assertRaises(ValidationError):
            Task(task_id="TP-0006", title="Too Large Act", created_date="2026-12-01", due_date="2026-12-01", actual_hours=1000.01)

    def test_b03_leap_year_date_and_year_range_boundaries(self) -> None:
        leap = Task(task_id="TP-0001", title="Leap Day", created_date="2028-02-29", due_date="2028-02-29")
        self.assertEqual(leap.due_date, "2028-02-29")

        low_yr = Task(task_id="TP-0002", title="Min Year", created_date="2000-01-01", due_date="2000-01-01")
        high_yr = Task(task_id="TP-0003", title="Max Year", created_date="2100-12-31", due_date="2100-12-31")
        self.assertEqual(low_yr.created_date, "2000-01-01")
        self.assertEqual(high_yr.due_date, "2100-12-31")

        with self.assertRaises(ValidationError):
            Task(task_id="TP-0004", title="Year 1999", created_date="1999-12-31", due_date="2000-01-01")
        with self.assertRaises(ValidationError):
            Task(task_id="TP-0005", title="Year 2101", created_date="2026-01-01", due_date="2101-01-01")

    def test_b04_same_day_due_is_not_overdue_and_counts_on_time(self) -> None:
        t = Task(task_id="TP-0001", title="Due Today", created_date="2026-12-05", due_date="2026-12-05")
        self.assertFalse(t.is_overdue(REF_DATE))
        self.assertEqual(t.days_until_due(REF_DATE), 0)

        done_same_day = Task(
            task_id="TP-0002", title="Done On Due Day", status="Completed",
            created_date="2026-12-05", due_date="2026-12-05", completed_date="2026-12-05",
        )
        self.assertTrue(done_same_day.is_completed_on_time())

    def test_b05_max_tags_boundary(self) -> None:
        ok_tags = [f"tag{i}" for i in range(MAX_TAGS)]
        t = Task(task_id="TP-0001", title="Eight Tags", created_date="2026-12-01", due_date="2026-12-01", tags=ok_tags)
        self.assertEqual(len(t.tags), MAX_TAGS)
        with self.assertRaises(ValidationError):
            Task(
                task_id="TP-0002", title="Nine Tags", created_date="2026-12-01", due_date="2026-12-01",
                tags=[f"tag{i}" for i in range(MAX_TAGS + 1)],
            )

    def test_b06_large_task_id_five_digits(self) -> None:
        t = Task(task_id="TP-10000", title="Five Digit ID", created_date="2026-12-01", due_date="2026-12-01")
        self.assertEqual(t.task_id, "TP-10000")

    def test_b07_empty_json_file_loads_as_empty_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_path = Path(tmp) / "empty.json"
            empty_path.write_text("", encoding="utf-8")
            self.assertEqual(StorageManager().load_json(empty_path), [])


class TestAnalyticsAndVisualizer(unittest.TestCase):
    """Verify Pandas metrics, streaks, insights, empty-state safety, and chart generation."""

    def test_a01_empty_dataset_analytics_safe(self) -> None:
        analyzer = ProductivityAnalyzer([], reference_date=REF_DATE)
        kpis = analyzer.summary_kpis()
        self.assertEqual(kpis["total_tasks"], 0)
        self.assertEqual(kpis["productivity_score"], 0.0)
        self.assertIn("No tasks found", analyzer.generate_insights()[0])
        self.assertIn("PRODUCTIVITY ANALYTICS SUMMARY", format_analytics_summary(analyzer))

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(AnalyticsError):
                ProductivityVisualizer(analyzer).generate_all_charts(tmp)

    def test_a02_known_kpis_streaks_and_chart_outputs(self) -> None:
        tasks = [
            Task(task_id="TP-0001", title="Task One", category="Coding", priority="High", status="Completed",
                 created_date="2026-12-01", due_date="2026-12-03", completed_date="2026-12-02", estimated_hours=2.0, actual_hours=2.0),
            Task(task_id="TP-0002", title="Task Two", category="Coding", priority="Urgent", status="Completed",
                 created_date="2026-12-01", due_date="2026-12-04", completed_date="2026-12-03", estimated_hours=4.0, actual_hours=4.0),
            Task(task_id="TP-0003", title="Task Three", category="Academics", priority="Medium", status="Completed",
                 created_date="2026-12-01", due_date="2026-12-03", completed_date="2026-12-04", estimated_hours=2.0, actual_hours=2.0),
            Task(task_id="TP-0004", title="Task Four", category="Health", priority="Low", status="Pending",
                 created_date="2026-12-01", due_date="2026-12-10", estimated_hours=1.0),
            Task(task_id="TP-0005", title="Task Five", category="Personal", priority="Low", status="Cancelled",
                 created_date="2026-12-01", due_date="2026-12-10", estimated_hours=1.0),
        ]
        analyzer = ProductivityAnalyzer(tasks, reference_date=REF_DATE)
        kpis = analyzer.summary_kpis()
        self.assertEqual(kpis["total_tasks"], 5)
        self.assertEqual(kpis["completed_tasks"], 3)
        self.assertEqual(kpis["cancelled_tasks"], 1)
        self.assertEqual(kpis["completion_rate_pct"], 75.0)  # 3 / (5 - 1)
        self.assertEqual(kpis["on_time_count"], 2)
        self.assertEqual(kpis["late_count"], 1)
        self.assertAlmostEqual(kpis["on_time_rate_pct"], 66.7, places=1)
        self.assertEqual(kpis["estimation_accuracy_pct"], 100.0)
        self.assertEqual(kpis["longest_streak_days"], 3)  # Dec 2, 3, 4
        self.assertEqual(kpis["current_streak_days"], 3)  # Yesterday Dec 4 counts as active streak

        with tempfile.TemporaryDirectory() as tmp:
            charts = ProductivityVisualizer(analyzer, dpi=100).generate_all_charts(tmp)
            self.assertEqual(len(charts), 6)
            for chart_path in charts:
                self.assertTrue(chart_path.exists())
                self.assertGreater(chart_path.stat().st_size, 5_000)

            md_path = analyzer.export_markdown_summary(Path(tmp) / "summary.md")
            self.assertTrue(md_path.exists())
            self.assertIn("Composite Productivity Score", md_path.read_text(encoding="utf-8"))

    def test_a03_all_cancelled_tasks_no_zero_division(self) -> None:
        tasks = [
            Task(task_id="TP-0001", title="Cancelled Only", status="Cancelled",
                 created_date="2026-12-01", due_date="2026-12-10", estimated_hours=1.0)
        ]
        kpis = ProductivityAnalyzer(tasks, reference_date=REF_DATE).summary_kpis()
        self.assertEqual(kpis["completion_rate_pct"], 0.0)
        self.assertEqual(kpis["on_time_rate_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
