"""File persistence layer supporting atomic JSON storage with backup and CSV import/export."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path
import shutil
from typing import Iterable

from .config import APP_NAME, CSV_COLUMNS, SCHEMA_VERSION
from .exceptions import StorageError, ValidationError
from .models import Task, current_timestamp


class StorageManager:
    """Handles safe reading and writing of Task records in JSON and CSV formats."""

    @staticmethod
    def backup_path_for(path: Path) -> Path:
        """Return the companion backup file path for a given JSON storage file."""
        return path.with_suffix(path.suffix + ".bak")

    def load_json(self, path: Path | str) -> list[Task]:
        """Load and validate tasks from a JSON file.

        If the file does not exist yet, returns an empty list so a new workspace
        starts cleanly without raising an error.
        """
        file_path = Path(path)
        if not file_path.exists():
            return []

        if file_path.is_dir():
            raise StorageError(
                f"Expected a JSON file, but '{file_path}' is a directory.",
                path=str(file_path),
            )

        try:
            raw_text = file_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise StorageError(
                f"Unable to read '{file_path}': {exc}",
                path=str(file_path),
                hint="Check file permissions and disk availability.",
            ) from exc

        if not raw_text.strip():
            return []

        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise StorageError(
                f"Corrupted JSON in '{file_path}' at line {exc.lineno}, column {exc.colno}: {exc.msg}",
                path=str(file_path),
                hint="Restore from the .bak backup file or fix the JSON syntax.",
            ) from exc

        if isinstance(payload, dict) and "tasks" in payload:
            records = payload["tasks"]
        elif isinstance(payload, list):
            records = payload
        else:
            raise StorageError(
                f"Unsupported JSON schema in '{file_path}'. Expected an object with a 'tasks' list.",
                path=str(file_path),
            )

        if not isinstance(records, list):
            raise StorageError(
                f"'tasks' field in '{file_path}' must be a JSON array.",
                path=str(file_path),
            )

        tasks: list[Task] = []
        seen_ids: set[str] = set()
        for idx, record in enumerate(records, start=1):
            try:
                task = Task.from_dict(record)
            except ValidationError as exc:
                raise StorageError(
                    f"Invalid task record #{idx} in '{file_path}': {exc.message}",
                    path=str(file_path),
                    hint=exc.hint,
                ) from exc
            if task.task_id in seen_ids:
                raise StorageError(
                    f"Duplicate task ID '{task.task_id}' detected in '{file_path}'.",
                    path=str(file_path),
                )
            seen_ids.add(task.task_id)
            tasks.append(task)

        return tasks

    def save_json(
        self,
        tasks: Iterable[Task],
        path: Path | str,
        *,
        create_backup: bool = True,
    ) -> Path:
        """Atomically save tasks to a JSON file, preserving a .bak backup first."""
        file_path = Path(path)
        task_list = list(tasks)
        payload = {
            "app": APP_NAME,
            "schema_version": SCHEMA_VERSION,
            "saved_at": current_timestamp(),
            "record_count": len(task_list),
            "tasks": [task.to_dict() for task in task_list],
        }

        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            if create_backup and file_path.exists():
                shutil.copy2(file_path, self.backup_path_for(file_path))

            temp_path = file_path.with_suffix(file_path.suffix + ".tmp")
            with temp_path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, file_path)
        except OSError as exc:
            raise StorageError(
                f"Failed to save JSON file '{file_path}': {exc}",
                path=str(file_path),
                hint="Check folder write permissions and available disk space.",
            ) from exc

        return file_path

    def recover_from_backup(self, path: Path | str) -> list[Task]:
        """Restore a JSON task store from its companion .bak file."""
        file_path = Path(path)
        bak_path = self.backup_path_for(file_path)
        if not bak_path.exists():
            raise StorageError(
                f"No backup file found at '{bak_path}'.",
                path=str(bak_path),
            )
        tasks = self.load_json(bak_path)
        self.save_json(tasks, file_path, create_backup=False)
        return tasks

    def export_csv(self, tasks: Iterable[Task], path: Path | str) -> Path:
        """Export task records to a UTF-8 CSV file with standard headers."""
        file_path = Path(path)
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            temp_path = file_path.with_suffix(file_path.suffix + ".tmp")
            with temp_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
                writer.writeheader()
                for task in tasks:
                    writer.writerow(task.to_csv_row())
            os.replace(temp_path, file_path)
        except OSError as exc:
            raise StorageError(
                f"Failed to export CSV to '{file_path}': {exc}",
                path=str(file_path),
            ) from exc
        return file_path

    def import_csv(self, path: Path | str) -> tuple[list[Task], list[str]]:
        """Import tasks from a CSV file, returning (valid_tasks, row_error_messages).

        Per-row validation allows clean rows to load while reporting exact line numbers
        for malformed rows without crashing the application.
        """
        file_path = Path(path)
        if not file_path.exists():
            raise StorageError(
                f"CSV file '{file_path}' does not exist.",
                path=str(file_path),
                hint="Double-check the file path before importing.",
            )

        try:
            with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if not reader.fieldnames:
                    raise StorageError(
                        f"CSV file '{file_path}' is empty or missing a header row.",
                        path=str(file_path),
                    )
                missing_cols = {"task_id", "title", "due_date"} - set(reader.fieldnames)
                if missing_cols:
                    raise StorageError(
                        f"CSV file is missing required columns: {', '.join(sorted(missing_cols))}.",
                        path=str(file_path),
                        hint="Required columns: task_id, title, due_date.",
                    )

                valid_tasks: list[Task] = []
                errors: list[str] = []
                for line_no, row in enumerate(reader, start=2):
                    if not any((v or "").strip() for v in row.values()):
                        continue  # Ignore blank lines cleanly
                    try:
                        valid_tasks.append(Task.from_csv_row(row))
                    except ValidationError as exc:
                        errors.append(f"Row {line_no}: {exc.message}")
        except OSError as exc:
            raise StorageError(
                f"Unable to read CSV file '{file_path}': {exc}",
                path=str(file_path),
            ) from exc

        return valid_tasks, errors
