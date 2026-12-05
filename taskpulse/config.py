"""Central configuration, constants, rules, and default paths for TaskPulse."""

from __future__ import annotations

from pathlib import Path

# Application metadata
APP_NAME = "TaskPulse"
APP_VERSION = "1.0.0"
APP_TAGLINE = "Integrated Python Productivity Management System"
SCHEMA_VERSION = "1.0"

# Project directories (resolved relative to repository root)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
CHARTS_DIR = OUTPUTS_DIR / "charts"
TRACES_DIR = OUTPUTS_DIR / "traces"
DOCS_DIR = PROJECT_ROOT / "docs"

DEFAULT_JSON_PATH = DATA_DIR / "sample_tasks.json"
DEFAULT_CSV_PATH = DATA_DIR / "sample_tasks.csv"
DEFAULT_SUMMARY_REPORT_PATH = OUTPUTS_DIR / "summary_report.md"

# Domain enumerations (Phase 1 System Design rules)
VALID_CATEGORIES: tuple[str, ...] = (
    "Academics",
    "Coding",
    "Career",
    "Health",
    "Personal",
    "Finance",
)

VALID_PRIORITIES: tuple[str, ...] = (
    "Urgent",
    "High",
    "Medium",
    "Low",
)

# Base weights used in Task.urgency_score() along with deadline proximity
PRIORITY_WEIGHTS: dict[str, int] = {
    "Urgent": 40,
    "High": 30,
    "Medium": 20,
    "Low": 10,
}

# Recommended response windows (in days) documented in Phase 1 priority rules
PRIORITY_SLA_DAYS: dict[str, str] = {
    "Urgent": "Same day – 1 day",
    "High": "2 – 3 days",
    "Medium": "4 – 7 days",
    "Low": "Flexible (> 7 days)",
}

VALID_STATUSES: tuple[str, ...] = (
    "Pending",
    "In Progress",
    "Completed",
    "Cancelled",
)

ACTIVE_STATUSES: frozenset[str] = frozenset({"Pending", "In Progress"})

# Field validation boundaries (tested explicitly in Phase 4)
MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 120
MAX_DESCRIPTION_LENGTH = 500
MAX_NOTES_LENGTH = 500
MIN_ESTIMATED_HOURS = 0.25
MAX_ESTIMATED_HOURS = 500.0
MIN_ACTUAL_HOURS = 0.0
MAX_ACTUAL_HOURS = 1000.0
MAX_TAGS = 8
MAX_TAG_LENGTH = 24
DATE_FORMAT = "%Y-%m-%d"
MIN_YEAR = 2000
MAX_YEAR = 2100
TASK_ID_PREFIX = "TP"

# Column order for CSV import/export
CSV_COLUMNS: tuple[str, ...] = (
    "task_id",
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
    "updated_at",
)

# Consistent color palette for Matplotlib charts
PALETTE: dict[str, str] = {
    "navy": "#1E3A5F",
    "blue": "#2563EB",
    "teal": "#0D9488",
    "emerald": "#059669",
    "amber": "#D97706",
    "crimson": "#DC2626",
    "violet": "#7C3AED",
    "slate": "#64748B",
    "light_bg": "#F8FAFC",
    "grid": "#CBD5E1",
    "text": "#0F172A",
    "muted": "#475569",
}

STATUS_COLORS: dict[str, str] = {
    "Completed": "#059669",
    "In Progress": "#2563EB",
    "Pending": "#D97706",
    "Cancelled": "#94A3B8",
}

PRIORITY_COLORS: dict[str, str] = {
    "Urgent": "#DC2626",
    "High": "#EA580C",
    "Medium": "#2563EB",
    "Low": "#0D9488",
}

CATEGORY_COLORS: dict[str, str] = {
    "Academics": "#1E3A5F",
    "Coding": "#2563EB",
    "Career": "#7C3AED",
    "Health": "#059669",
    "Personal": "#D97706",
    "Finance": "#0D9488",
}
