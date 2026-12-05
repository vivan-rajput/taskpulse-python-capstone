"""Core TaskManager service implementing CRUD, search, filter, sort, undo, and alerts."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Optional

from .config import (
    ACTIVE_STATUSES,
    DEFAULT_JSON_PATH,
    PRIORITY_WEIGHTS,
    TASK_ID_PREFIX,
    VALID_CATEGORIES,
    VALID_PRIORITIES,
    VALID_STATUSES,
)
from .exceptions import (
    DuplicateTaskError,
    TaskNotFoundError,
    ValidationError,
)
from .models import (
    Task,
    current_timestamp,
    today_iso,
    validate_choice,
    validate_task_id,
)
from .storage import StorageManager


class TaskManager:
    """Manages an in-memory collection of tasks backed by persistent file storage."""

    SORT_OPTIONS: tuple[str, ...] = (
        "urgency",
        "due_date",
        "priority",
        "status",
        "estimated_hours",
        "title",
        "task_id",
        "created_date",
    )

    def __init__(
        self,
        data_path: Path | str = DEFAULT_JSON_PATH,
        *,
        storage: Optional[StorageManager] = None,
        auto_save: bool = True,
        load_existing: bool = True,
    ) -> None:
        self.data_path = Path(data_path)
        self.storage = storage or StorageManager()
        self.auto_save = auto_save
        self._tasks: list[Task] = []
        self._last_deleted: Optional[Task] = None
        if load_existing:
            self.load()

    @property
    def tasks(self) -> list[Task]:
        """Return a shallow copy of all managed tasks."""
        return list(self._tasks)

    def count(self) -> int:
        """Return total number of stored tasks."""
        return len(self._tasks)

    def load(self) -> list[Task]:
        """Reload tasks from the configured JSON file."""
        self._tasks = self.storage.load_json(self.data_path)
        return self.tasks

    def save(self) -> Path:
        """Persist current tasks atomically to the configured JSON file."""
        return self.storage.save_json(self._tasks, self.data_path)

    def _maybe_save(self) -> None:
        if self.auto_save:
            self.save()

    def next_task_id(self) -> str:
        """Generate the next sequential task ID (e.g., TP-0037) without reusing deleted IDs."""
        highest = 0
        for task in self._tasks:
            suffix = task.task_id.split("-", 1)[1]
            highest = max(highest, int(suffix))
        return f"{TASK_ID_PREFIX}-{highest + 1:04d}"

    def add_task(
        self,
        *,
        title: str,
        due_date: str,
        description: str = "",
        category: str = "Personal",
        priority: str = "Medium",
        status: str = "Pending",
        created_date: Optional[str] = None,
        completed_date: Optional[str] = None,
        estimated_hours: float = 1.0,
        actual_hours: Optional[float] = None,
        tags: Any = None,
        notes: str = "",
        task_id: Optional[str] = None,
    ) -> Task:
        """Create, validate, add, and optionally persist a new Task."""
        resolved_id = validate_task_id(task_id) if task_id is not None else self.next_task_id()
        if any(existing.task_id == resolved_id for existing in self._tasks):
            raise DuplicateTaskError(resolved_id)

        task = Task(
            task_id=resolved_id,
            title=title,
            description=description,
            category=category,
            priority=priority,
            status=status,
            created_date=created_date or today_iso(),
            due_date=due_date,
            completed_date=completed_date,
            estimated_hours=estimated_hours,
            actual_hours=actual_hours,
            tags=tags if tags is not None else [],
            notes=notes,
            updated_at=current_timestamp(),
        )
        self._tasks.append(task)
        self._maybe_save()
        return task

    def get_task(self, task_id: str) -> Task:
        """Retrieve a task by its ID (case-insensitive) or raise TaskNotFoundError."""
        normalized = validate_task_id(task_id)
        for task in self._tasks:
            if task.task_id == normalized:
                return task
        raise TaskNotFoundError(normalized)

    def update_task(self, task_id: str, **updates: Any) -> Task:
        """Atomically update one or more fields on an existing task.

        Constructs and validates a candidate Task first so invalid updates never leave
        the existing record in a partially mutated state.
        """
        existing = self.get_task(task_id)
        editable_fields = {
            "title",
            "description",
            "category",
            "priority",
            "status",
            "created_date",
            "due_date",
            "completed_date",
            "estimated_hours",
            "actual_hours",
            "tags",
            "notes",
        }
        unknown = set(updates.keys()) - editable_fields
        if unknown:
            raise ValidationError(
                f"Cannot update unsupported field(s): {', '.join(sorted(unknown))}."
            )

        data = existing.to_dict()
        data.update(updates)

        # Auto-manage completed_date when transitioning status smoothly
        if "status" in updates:
            target_status = validate_choice(updates["status"], VALID_STATUSES, "status")
            if target_status == "Completed" and not data.get("completed_date"):
                data["completed_date"] = today_iso()
            elif target_status != "Completed" and "completed_date" not in updates:
                data["completed_date"] = None

        data["updated_at"] = current_timestamp()
        validated = Task.from_dict(data)

        idx = self._tasks.index(existing)
        self._tasks[idx] = validated
        self._maybe_save()
        return validated

    def change_status(
        self,
        task_id: str,
        new_status: str,
        *,
        completed_date: Optional[str] = None,
        actual_hours: Optional[float] = None,
    ) -> Task:
        """Update a task's status with optional completion date and actual hours."""
        canonical = validate_choice(new_status, VALID_STATUSES, "status")
        payload: dict[str, Any] = {"status": canonical}
        if canonical == "Completed":
            payload["completed_date"] = completed_date or today_iso()
            if actual_hours is not None:
                payload["actual_hours"] = actual_hours
        else:
            payload["completed_date"] = None
            if actual_hours is not None:
                payload["actual_hours"] = actual_hours
        return self.update_task(task_id, **payload)

    def delete_task(self, task_id: str) -> Task:
        """Delete a task by ID and cache it for single-step undo."""
        task = self.get_task(task_id)
        self._tasks.remove(task)
        self._last_deleted = task
        self._maybe_save()
        return task

    def undo_last_delete(self) -> Task:
        """Restore the most recently deleted task if available."""
        if self._last_deleted is None:
            raise ValidationError(
                "There is no deleted task available to undo.",
                hint="Only the most recently deleted task from the current session can be restored.",
            )
        restored = self._last_deleted
        if any(existing.task_id == restored.task_id for existing in self._tasks):
            raise DuplicateTaskError(restored.task_id)
        self._tasks.append(restored)
        self._tasks.sort(key=lambda t: t.task_id)
        self._last_deleted = None
        self._maybe_save()
        return restored

    def search_tasks(self, query: str) -> list[Task]:
        """Case-insensitive substring search across ID, title, description, category, tags, and notes."""
        if not isinstance(query, str) or not query.strip():
            raise ValidationError(
                "Search query cannot be empty.",
                field="query",
                hint="Enter a keyword, tag, category, or task ID.",
            )
        needle = query.strip().lower()
        results: list[Task] = []
        for task in self._tasks:
            haystack = " ".join(
                [
                    task.task_id,
                    task.title,
                    task.description,
                    task.category,
                    task.priority,
                    task.status,
                    " ".join(task.tags),
                    task.notes,
                ]
            ).lower()
            if needle in haystack:
                results.append(task)
        return results

    def filter_tasks(
        self,
        *,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
        overdue_only: bool = False,
        due_within_days: Optional[int] = None,
        tag: Optional[str] = None,
        reference_date: Optional[date] = None,
    ) -> list[Task]:
        """Filter tasks using any combination of criteria."""
        cat = validate_choice(category, VALID_CATEGORIES, "category") if category else None
        prio = validate_choice(priority, VALID_PRIORITIES, "priority") if priority else None
        stat = validate_choice(status, VALID_STATUSES, "status") if status else None
        tag_needle = tag.strip().lstrip("#").lower() if tag else None

        if due_within_days is not None and due_within_days < 0:
            raise ValidationError(
                "due_within_days cannot be negative.",
                field="due_within_days",
                value=due_within_days,
            )

        filtered: list[Task] = []
        for task in self._tasks:
            if cat and task.category != cat:
                continue
            if prio and task.priority != prio:
                continue
            if stat and task.status != stat:
                continue
            if overdue_only and not task.is_overdue(reference_date):
                continue
            if due_within_days is not None:
                days_left = task.days_until_due(reference_date)
                if task.status not in ACTIVE_STATUSES or not (0 <= days_left <= due_within_days):
                    continue
            if tag_needle and tag_needle not in task.tags:
                continue
            filtered.append(task)
        return filtered

    def sort_tasks(
        self,
        tasks: Optional[list[Task]] = None,
        *,
        sort_by: str = "urgency",
        reverse: bool = False,
        reference_date: Optional[date] = None,
    ) -> list[Task]:
        """Sort tasks by the specified key without mutating the internal list."""
        key_name = sort_by.strip().lower()
        if key_name not in self.SORT_OPTIONS:
            raise ValidationError(
                f"Unsupported sort option '{sort_by}'.",
                field="sort_by",
                hint=f"Allowed sort keys: {', '.join(self.SORT_OPTIONS)}.",
            )

        items = list(self._tasks if tasks is None else tasks)
        status_order = {"In Progress": 0, "Pending": 1, "Completed": 2, "Cancelled": 3}

        if key_name == "urgency":
            items.sort(
                key=lambda t: (-t.urgency_score(reference_date), t.due_date, t.task_id),
                reverse=reverse,
            )
        elif key_name == "priority":
            items.sort(
                key=lambda t: (-PRIORITY_WEIGHTS[t.priority], t.due_date, t.task_id),
                reverse=reverse,
            )
        elif key_name == "due_date":
            items.sort(key=lambda t: (t.due_date, -PRIORITY_WEIGHTS[t.priority]), reverse=reverse)
        elif key_name == "status":
            items.sort(key=lambda t: (status_order[t.status], t.due_date), reverse=reverse)
        elif key_name == "estimated_hours":
            items.sort(key=lambda t: (t.estimated_hours, t.task_id), reverse=reverse)
        elif key_name == "title":
            items.sort(key=lambda t: t.title.lower(), reverse=reverse)
        elif key_name == "created_date":
            items.sort(key=lambda t: (t.created_date, t.task_id), reverse=reverse)
        else:
            items.sort(key=lambda t: t.task_id, reverse=reverse)
        return items

    def get_alerts(
        self,
        *,
        reference_date: Optional[date] = None,
        soon_days: int = 3,
    ) -> dict[str, list[Task]]:
        """Group active tasks into overdue, due today, and due soon buckets."""
        overdue: list[Task] = []
        due_today: list[Task] = []
        due_soon: list[Task] = []
        for task in self._tasks:
            if task.status not in ACTIVE_STATUSES:
                continue
            delta = task.days_until_due(reference_date)
            if delta < 0:
                overdue.append(task)
            elif delta == 0:
                due_today.append(task)
            elif delta <= soon_days:
                due_soon.append(task)
        return {
            "overdue": self.sort_tasks(overdue, sort_by="due_date", reference_date=reference_date),
            "due_today": self.sort_tasks(due_today, sort_by="priority", reference_date=reference_date),
            "due_soon": self.sort_tasks(due_soon, sort_by="due_date", reference_date=reference_date),
        }

    def export_to_csv(self, csv_path: Path | str) -> Path:
        """Export all current tasks to a CSV file."""
        return self.storage.export_csv(self._tasks, csv_path)

    def import_from_csv(
        self,
        csv_path: Path | str,
        *,
        skip_duplicates: bool = True,
    ) -> dict[str, Any]:
        """Import tasks from a CSV file and return counts + row validation errors."""
        imported_rows, row_errors = self.storage.import_csv(csv_path)
        existing_ids = {task.task_id for task in self._tasks}
        added = 0
        skipped = 0

        for task in imported_rows:
            if task.task_id in existing_ids:
                if skip_duplicates:
                    skipped += 1
                    continue
                raise DuplicateTaskError(task.task_id)
            self._tasks.append(task)
            existing_ids.add(task.task_id)
            added += 1

        if added > 0:
            self._maybe_save()

        return {
            "added": added,
            "skipped": skipped,
            "errors": row_errors,
        }
