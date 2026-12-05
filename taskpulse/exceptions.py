"""Custom exception hierarchy for clean, predictable error handling in TaskPulse."""

from __future__ import annotations

from typing import Any, Optional


class TaskPulseError(Exception):
    """Base exception for all TaskPulse domain errors.

    Attributes:
        message: Clear human-readable error message.
        hint: Optional recovery tip displayed to the user in the CLI.
    """

    def __init__(self, message: str, hint: Optional[str] = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint

    def format_for_cli(self) -> str:
        """Return a formatted error string including the recovery hint if present."""
        if self.hint:
            return f"[ERROR] {self.message}\n        Hint: {self.hint}"
        return f"[ERROR] {self.message}"


class ValidationError(TaskPulseError):
    """Raised when user input or a stored record fails validation rules."""

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        value: Any = None,
        hint: Optional[str] = None,
    ) -> None:
        super().__init__(message, hint=hint)
        self.field = field
        self.value = value


class TaskNotFoundError(TaskPulseError):
    """Raised when a requested task ID does not exist."""

    def __init__(self, task_id: str) -> None:
        super().__init__(
            f"Task '{task_id}' was not found.",
            hint="Use option 2 (View All Tasks) or option 6 (Search) to check valid IDs.",
        )
        self.task_id = task_id


class DuplicateTaskError(TaskPulseError):
    """Raised when attempting to insert a task whose ID already exists."""

    def __init__(self, task_id: str) -> None:
        super().__init__(
            f"A task with ID '{task_id}' already exists.",
            hint="Use a unique task ID or let TaskPulse generate one automatically.",
        )
        self.task_id = task_id


class StorageError(TaskPulseError):
    """Raised when reading, writing, importing, or exporting files fails."""

    def __init__(
        self,
        message: str,
        path: Optional[str] = None,
        hint: Optional[str] = None,
    ) -> None:
        super().__init__(message, hint=hint)
        self.path = path


class AnalyticsError(TaskPulseError):
    """Raised when productivity analysis or chart generation receives invalid options."""
