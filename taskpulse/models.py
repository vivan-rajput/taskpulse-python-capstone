"""Task data model and strict field/cross-field validation helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
import math
import re
from typing import Any, Optional, Sequence

from .config import (
    ACTIVE_STATUSES,
    DATE_FORMAT,
    MAX_ACTUAL_HOURS,
    MAX_DESCRIPTION_LENGTH,
    MAX_ESTIMATED_HOURS,
    MAX_NOTES_LENGTH,
    MAX_TAG_LENGTH,
    MAX_TAGS,
    MAX_TITLE_LENGTH,
    MAX_YEAR,
    MIN_ACTUAL_HOURS,
    MIN_ESTIMATED_HOURS,
    MIN_TITLE_LENGTH,
    MIN_YEAR,
    PRIORITY_WEIGHTS,
    VALID_CATEGORIES,
    VALID_PRIORITIES,
    VALID_STATUSES,
)
from .exceptions import ValidationError

TASK_ID_PATTERN = re.compile(r"^TP-\d{4,}$")
TAG_ALLOWED_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


def current_timestamp() -> str:
    """Return the current local timestamp in ISO-8601 format (seconds precision)."""
    return datetime.now().replace(microsecond=0).isoformat()


def today_iso() -> str:
    """Return today's local date formatted as YYYY-MM-DD."""
    return date.today().strftime(DATE_FORMAT)


def validate_task_id(value: Any) -> str:
    """Validate and normalize a task ID such as 'TP-0001'."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            "Task ID must be a non-empty string.",
            field="task_id",
            value=value,
            hint="Expected format like TP-0001.",
        )
    normalized = value.strip().upper()
    if not TASK_ID_PATTERN.match(normalized):
        raise ValidationError(
            f"Invalid task ID '{value}'. Expected format 'TP-0001'.",
            field="task_id",
            value=value,
            hint="Task IDs start with 'TP-' followed by at least 4 digits.",
        )
    return normalized


def validate_text(
    value: Any,
    field_name: str,
    *,
    min_len: int = 0,
    max_len: int = 500,
) -> str:
    """Validate and trim a string field against length constraints."""
    if value is None:
        cleaned = ""
    elif isinstance(value, str):
        # Collapse embedded newlines/tabs in single-line titles
        cleaned = " ".join(value.split()) if field_name == "title" else value.strip()
    else:
        raise ValidationError(
            f"{field_name} must be text.",
            field=field_name,
            value=value,
        )

    if len(cleaned) < min_len:
        if min_len == 1 or len(cleaned) == 0:
            raise ValidationError(
                f"{field_name} cannot be empty.",
                field=field_name,
                value=value,
                hint=f"Enter between {min_len} and {max_len} characters.",
            )
        raise ValidationError(
            f"{field_name} must be at least {min_len} characters long (got {len(cleaned)}).",
            field=field_name,
            value=value,
            hint=f"Enter between {min_len} and {max_len} characters.",
        )

    if len(cleaned) > max_len:
        raise ValidationError(
            f"{field_name} cannot exceed {max_len} characters (got {len(cleaned)}).",
            field=field_name,
            value=value,
            hint=f"Shorten {field_name} to at most {max_len} characters.",
        )
    return cleaned


def validate_choice(value: Any, choices: Sequence[str], field_name: str) -> str:
    """Validate a categorical value case-insensitively and return canonical form."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            f"{field_name} is required.",
            field=field_name,
            value=value,
            hint=f"Allowed values: {', '.join(choices)}.",
        )
    lookup = {item.lower(): item for item in choices}
    key = " ".join(value.strip().split()).lower()
    if key not in lookup:
        raise ValidationError(
            f"Invalid {field_name} '{value}'.",
            field=field_name,
            value=value,
            hint=f"Choose one of: {', '.join(choices)}.",
        )
    return lookup[key]


def validate_date(
    value: Any,
    field_name: str,
    *,
    allow_empty: bool = False,
) -> Optional[str]:
    """Strictly parse a YYYY-MM-DD date string and validate calendar range."""
    if value is None or (isinstance(value, str) and not value.strip()):
        if allow_empty:
            return None
        raise ValidationError(
            f"{field_name} is required.",
            field=field_name,
            value=value,
            hint="Use YYYY-MM-DD format (e.g., 2026-12-15).",
        )

    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name} must be a date string in YYYY-MM-DD format.",
            field=field_name,
            value=value,
        )

    cleaned = value.strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", cleaned):
        raise ValidationError(
            f"Invalid {field_name} format '{cleaned}'.",
            field=field_name,
            value=value,
            hint="Use strict YYYY-MM-DD format (e.g., 2026-12-15).",
        )

    try:
        parsed = datetime.strptime(cleaned, DATE_FORMAT).date()
    except ValueError as exc:
        raise ValidationError(
            f"Invalid calendar date '{cleaned}' for {field_name}.",
            field=field_name,
            value=value,
            hint="Verify month (01-12) and valid day for that month/year.",
        ) from exc

    if not (MIN_YEAR <= parsed.year <= MAX_YEAR):
        raise ValidationError(
            f"{field_name} year {parsed.year} is out of allowed range ({MIN_YEAR}-{MAX_YEAR}).",
            field=field_name,
            value=value,
        )
    return parsed.strftime(DATE_FORMAT)


def validate_hours(
    value: Any,
    field_name: str,
    *,
    min_val: float,
    max_val: float,
    allow_none: bool = False,
) -> Optional[float]:
    """Validate hour values (rejecting booleans, NaN, infinity, and out-of-range numbers)."""
    if value is None or (isinstance(value, str) and not value.strip()):
        if allow_none:
            return None
        raise ValidationError(
            f"{field_name} is required.",
            field=field_name,
            value=value,
            hint=f"Enter a number between {min_val} and {max_val}.",
        )

    if isinstance(value, bool):
        raise ValidationError(
            f"{field_name} must be a number, not a boolean.",
            field=field_name,
            value=value,
        )

    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            f"{field_name} must be a valid number (got '{value}').",
            field=field_name,
            value=value,
            hint=f"Enter a number between {min_val} and {max_val} (e.g., 2.5).",
        ) from exc

    if not math.isfinite(num):
        raise ValidationError(
            f"{field_name} must be a finite number.",
            field=field_name,
            value=value,
        )

    if num < min_val or num > max_val:
        raise ValidationError(
            f"{field_name} must be between {min_val} and {max_val} hours (got {num}).",
            field=field_name,
            value=value,
            hint=f"Valid range is {min_val} to {max_val} hours.",
        )
    return round(num, 2)


def validate_tags(raw_tags: Any) -> list[str]:
    """Normalize and validate task tags from either a list or comma/semicolon string."""
    if raw_tags is None:
        items: list[str] = []
    elif isinstance(raw_tags, str):
        if not raw_tags.strip():
            items = []
        else:
            # Support both comma-separated (CLI input) and semicolon-separated (CSV)
            items = re.split(r"[,;]+", raw_tags)
    elif isinstance(raw_tags, (list, tuple)):
        items = []
        for entry in raw_tags:
            if not isinstance(entry, str):
                raise ValidationError(
                    "Every tag must be text.",
                    field="tags",
                    value=raw_tags,
                )
            items.append(entry)
    else:
        raise ValidationError(
            "Tags must be a list of strings or a comma-separated string.",
            field="tags",
            value=raw_tags,
        )

    cleaned: list[str] = []
    seen: set[str] = set()
    for item in items:
        tag = item.strip().lstrip("#").lower().replace(" ", "-")
        if not tag:
            continue
        if len(tag) > MAX_TAG_LENGTH:
            raise ValidationError(
                f"Tag '{tag}' exceeds maximum length of {MAX_TAG_LENGTH} characters.",
                field="tags",
                value=tag,
            )
        if not TAG_ALLOWED_PATTERN.match(tag):
            raise ValidationError(
                f"Tag '{tag}' contains unsupported characters.",
                field="tags",
                value=tag,
                hint="Use only letters, numbers, hyphens, or underscores.",
            )
        if tag not in seen:
            seen.add(tag)
            cleaned.append(tag)

    if len(cleaned) > MAX_TAGS:
        raise ValidationError(
            f"A task can have at most {MAX_TAGS} tags (got {len(cleaned)}).",
            field="tags",
            value=cleaned,
        )
    return cleaned


@dataclass
class Task:
    """Represents a single productivity task tracked in TaskPulse."""

    task_id: str
    title: str
    due_date: str
    description: str = ""
    category: str = "Personal"
    priority: str = "Medium"
    status: str = "Pending"
    created_date: str = field(default_factory=today_iso)
    completed_date: Optional[str] = None
    estimated_hours: float = 1.0
    actual_hours: Optional[float] = None
    tags: list[str] = field(default_factory=list)
    notes: str = ""
    updated_at: str = field(default_factory=current_timestamp)

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        """Validate and normalize all fields plus cross-field consistency rules."""
        self.task_id = validate_task_id(self.task_id)
        self.title = validate_text(
            self.title, "title", min_len=MIN_TITLE_LENGTH, max_len=MAX_TITLE_LENGTH
        )
        self.description = validate_text(
            self.description, "description", min_len=0, max_len=MAX_DESCRIPTION_LENGTH
        )
        self.category = validate_choice(self.category, VALID_CATEGORIES, "category")
        self.priority = validate_choice(self.priority, VALID_PRIORITIES, "priority")
        self.status = validate_choice(self.status, VALID_STATUSES, "status")
        self.created_date = validate_date(self.created_date, "created_date") or today_iso()
        self.due_date = validate_date(self.due_date, "due_date") or self.created_date
        self.completed_date = validate_date(
            self.completed_date, "completed_date", allow_empty=True
        )
        self.estimated_hours = (
            validate_hours(
                self.estimated_hours,
                "estimated_hours",
                min_val=MIN_ESTIMATED_HOURS,
                max_val=MAX_ESTIMATED_HOURS,
            )
            or MIN_ESTIMATED_HOURS
        )
        self.actual_hours = validate_hours(
            self.actual_hours,
            "actual_hours",
            min_val=MIN_ACTUAL_HOURS,
            max_val=MAX_ACTUAL_HOURS,
            allow_none=True,
        )
        self.tags = validate_tags(self.tags)
        self.notes = validate_text(self.notes, "notes", min_len=0, max_len=MAX_NOTES_LENGTH)
        self.updated_at = (
            self.updated_at.strip()
            if isinstance(self.updated_at, str) and self.updated_at.strip()
            else current_timestamp()
        )

        # Cross-field temporal rules
        created_dt = datetime.strptime(self.created_date, DATE_FORMAT).date()
        due_dt = datetime.strptime(self.due_date, DATE_FORMAT).date()
        if due_dt < created_dt:
            raise ValidationError(
                f"due_date ({self.due_date}) cannot be earlier than created_date ({self.created_date}).",
                field="due_date",
                value=self.due_date,
                hint="Choose a due date on or after the creation date.",
            )

        if self.status == "Completed":
            if self.completed_date is None:
                self.completed_date = today_iso()
            completed_dt = datetime.strptime(self.completed_date, DATE_FORMAT).date()
            if completed_dt < created_dt:
                raise ValidationError(
                    f"completed_date ({self.completed_date}) cannot be earlier than created_date ({self.created_date}).",
                    field="completed_date",
                    value=self.completed_date,
                    hint="Completion date must be on or after the task creation date.",
                )
        elif self.completed_date is not None:
            raise ValidationError(
                f"completed_date must be empty when status is '{self.status}'.",
                field="completed_date",
                value=self.completed_date,
                hint="Set status to 'Completed' or clear completed_date.",
            )

    def days_until_due(self, reference_date: Optional[date] = None) -> int:
        """Return signed days remaining until due_date (negative means overdue)."""
        ref = reference_date or date.today()
        due_dt = datetime.strptime(self.due_date, DATE_FORMAT).date()
        return (due_dt - ref).days

    def is_overdue(self, reference_date: Optional[date] = None) -> bool:
        """Return True if the task is still active and past its due date."""
        return self.status in ACTIVE_STATUSES and self.days_until_due(reference_date) < 0

    def is_completed_on_time(self) -> Optional[bool]:
        """Return True if completed on/before due_date, False if late, None if incomplete."""
        if self.status != "Completed" or not self.completed_date:
            return None
        return self.completed_date <= self.due_date

    def urgency_score(self, reference_date: Optional[date] = None) -> int:
        """Compute dynamic priority score (0-90) combining priority weight and deadline."""
        if self.status not in ACTIVE_STATUSES:
            return 0
        base = PRIORITY_WEIGHTS[self.priority]
        days_left = self.days_until_due(reference_date)
        if days_left < 0:
            deadline_bonus = 50
        elif days_left == 0:
            deadline_bonus = 35
        elif days_left <= 2:
            deadline_bonus = 25
        elif days_left <= 5:
            deadline_bonus = 15
        elif days_left <= 10:
            deadline_bonus = 5
        else:
            deadline_bonus = 0
        return base + deadline_bonus

    def to_dict(self) -> dict[str, Any]:
        """Serialize task into a JSON-compatible dictionary."""
        return {
            "task_id": self.task_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "created_date": self.created_date,
            "due_date": self.due_date,
            "completed_date": self.completed_date,
            "estimated_hours": self.estimated_hours,
            "actual_hours": self.actual_hours,
            "tags": list(self.tags),
            "notes": self.notes,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Task":
        """Deserialize and validate a Task from a dictionary."""
        if not isinstance(data, dict):
            raise ValidationError("Task record must be a JSON object.", value=data)
        required = ("task_id", "title", "due_date")
        for key in required:
            if key not in data:
                raise ValidationError(
                    f"Missing required field '{key}' in task record.",
                    field=key,
                )
        return cls(
            task_id=data["task_id"],
            title=data["title"],
            description=data.get("description", ""),
            category=data.get("category", "Personal"),
            priority=data.get("priority", "Medium"),
            status=data.get("status", "Pending"),
            created_date=data.get("created_date") or today_iso(),
            due_date=data["due_date"],
            completed_date=data.get("completed_date"),
            estimated_hours=data.get("estimated_hours", 1.0),
            actual_hours=data.get("actual_hours"),
            tags=data.get("tags", []),
            notes=data.get("notes", ""),
            updated_at=data.get("updated_at") or current_timestamp(),
        )

    def to_csv_row(self) -> dict[str, str]:
        """Serialize task into a flat string dictionary suitable for csv.DictWriter."""
        return {
            "task_id": self.task_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "created_date": self.created_date,
            "due_date": self.due_date,
            "completed_date": self.completed_date or "",
            "estimated_hours": f"{self.estimated_hours:.2f}",
            "actual_hours": "" if self.actual_hours is None else f"{self.actual_hours:.2f}",
            "tags": ";".join(self.tags),
            "notes": self.notes,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_csv_row(cls, row: dict[str, str]) -> "Task":
        """Deserialize and validate a Task from a csv.DictReader row."""
        return cls.from_dict(
            {
                "task_id": (row.get("task_id") or "").strip(),
                "title": row.get("title") or "",
                "description": row.get("description") or "",
                "category": row.get("category") or "Personal",
                "priority": row.get("priority") or "Medium",
                "status": row.get("status") or "Pending",
                "created_date": (row.get("created_date") or "").strip() or today_iso(),
                "due_date": (row.get("due_date") or "").strip(),
                "completed_date": (row.get("completed_date") or "").strip() or None,
                "estimated_hours": (row.get("estimated_hours") or "").strip() or 1.0,
                "actual_hours": (row.get("actual_hours") or "").strip() or None,
                "tags": row.get("tags") or "",
                "notes": row.get("notes") or "",
                "updated_at": (row.get("updated_at") or "").strip() or current_timestamp(),
            }
        )
