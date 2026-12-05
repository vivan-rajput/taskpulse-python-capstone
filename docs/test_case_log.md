# Phase 4 — Automated Test Case Log

**Test Suite:** `tests/test_taskpulse.py`  
**Total Automated Tests:** 40 (`unittest` & `pytest` compatible)  
**Categories:** Valid (11), Invalid (19), Boundary (7), Analytics & Visualization (3)

---

## 1. Valid Input Test Cases (11)

| Test ID | Method | Input / Scenario | Expected Outcome | Status |
|---|---|---|---|---|
| V01 | `test_v01_add_task_auto_id_and_persistence` | Lowercase category/priority (`coding`/`high`), `#Python, OOP, python` tags | Assigns `TP-0001`, normalizes labels, deduplicates tags, reloads from JSON | PASS |
| V02 | `test_v02_sequential_ids_never_reuse_deleted_id` | Delete tasks and insert new ones | Next ID = `max(existing) + 1`, no ID collision | PASS |
| V03 | `test_v03_update_task_fields` | Update title, priority, estimated hours | Updated values saved and persisted | PASS |
| V04 | `test_v04_status_transition_complete_and_reopen` | Mark `Completed` with date/hours, then reopen `In Progress` | Sets `completed_date`, `on_time=True`, clears `completed_date` on reopen | PASS |
| V05 | `test_v05_delete_and_undo_last_delete` | Delete `TP-0001`, call `undo_last_delete()` | Count drops to 0, then restores `TP-0001` cleanly | PASS |
| V06 | `test_v06_search_across_fields` | Search keywords in description, tags, notes, and unmatched text | Returns exact case-insensitive matches | PASS |
| V07 | `test_v07_multi_criteria_filter_and_alerts` | Filter by overdue, category+status, `due_within_days=2`, `get_alerts()` | Accurate bucket counts for overdue, due today, due soon | PASS |
| V08 | `test_v08_sort_by_urgency_and_other_keys` | Sort mixed active/overdue/completed tasks by urgency and hours | Overdue active first, completed last (urgency 0) | PASS |
| V09 | `test_v09_csv_export_and_reimport_roundtrip` | Export CSV, import into fresh store, re-import duplicates | Roundtrip preserves tags/fields; re-import skips duplicate ID | PASS |
| V10 | `test_v10_backup_recovery_restores_previous_state` | Corrupt primary JSON, call `recover_from_backup()` | `load()` raises `StorageError`; recovery restores `.bak` snapshot | PASS |
| V11 | `test_v11_cli_formatters_output_strings` | Format non-empty/empty tables and detail view | Clean ASCII tables and `"No matching tasks"` empty message | PASS |

---

## 2. Invalid Input & Exception Test Cases (19)

| Test ID | Method | Invalid Input / Scenario | Expected Exception / Handling | Status |
|---|---|---|---|---|
| I01 | `test_i01_empty_and_whitespace_title_rejected` | `""`, `"   "`, `"\t\n"` | `ValidationError` | PASS |
| I02 | `test_i02_invalid_category_rejected` | `category="Entertainment"` | `ValidationError` listing valid categories | PASS |
| I03 | `test_i03_invalid_priority_rejected` | `priority="Critical"` | `ValidationError` listing valid priorities | PASS |
| I04 | `test_i04_invalid_status_rejected` | `status="Archived"` | `ValidationError` listing valid statuses | PASS |
| I05 | `test_i05_bad_date_formats_and_impossible_dates` | `05-12-2026`, `2026/12/05`, `2026-02-30`, `2026-13-01`, `2025-02-29` | `ValidationError` | PASS |
| I06 | `test_i06_due_date_before_created_date_rejected` | `created=2026-12-10`, `due=2026-12-09` | `ValidationError` | PASS |
| I07 | `test_i07_completed_date_before_created_date_rejected` | `created=2026-12-05`, `completed=2026-12-04` | `ValidationError` | PASS |
| I08 | `test_i08_completed_date_set_on_pending_task_rejected` | `status="Pending"` with `completed_date` set | `ValidationError` | PASS |
| I09 | `test_i09_non_numeric_bool_nan_inf_hours_rejected` | `"abc"`, `True`, `False`, `NaN`, `+Inf`, `-Inf`, `-1.0` | `ValidationError` | PASS |
| I10 | `test_i10_invalid_task_id_and_missing_task` | `"TASK-1"`, `"TP-9999"` | `ValidationError` / `TaskNotFoundError` | PASS |
| I11 | `test_i11_duplicate_task_id_rejected` | Insert second task with `TP-0050` | `DuplicateTaskError` | PASS |
| I12 | `test_i12_failed_update_does_not_mutate_existing_record` | Update with valid title + invalid `due_date=2020-01-01` | `ValidationError`; original title remains untouched (atomic) | PASS |
| I13 | `test_i13_unsupported_update_field_rejected` | `update_task(..., owner="Unknown")` | `ValidationError` | PASS |
| I14 | `test_i14_empty_search_and_bad_sort_rejected` | `search_tasks("   ")`, `sort_tasks(sort_by="random_key")` | `ValidationError` | PASS |
| I15 | `test_i15_invalid_tag_characters_rejected` | `tags=["ok", "bad@tag!"]` | `ValidationError` | PASS |
| I16 | `test_i16_undo_when_nothing_deleted_raises` | `undo_last_delete()` on fresh session | `ValidationError` with hint | PASS |
| I17 | `test_i17_corrupted_json_and_bad_schema` | `"{not valid"` and `'{"foo": "bar"}'` | `StorageError` | PASS |
| I18 | `test_i18_missing_csv_and_missing_required_columns` | Missing path; CSV without `task_id/title/due_date` | `StorageError` | PASS |
| I19 | `test_i19_partial_csv_import_isolates_bad_rows` | 2 valid rows + 1 row with invalid category `Movies` | Imports 2 valid rows; reports `"Row 3"` error without crashing | PASS |

---

## 3. Boundary Value Test Cases (7)

| Test ID | Method | Boundary Tested | Expected Outcome | Status |
|---|---|---|---|---|
| B01 | `test_b01_title_min_and_max_length_boundaries` | Lengths `3`, `120` (pass); `2`, `121` (fail) | Accepts `[3, 120]`, rejects outside | PASS |
| B02 | `test_b02_estimated_and_actual_hours_boundaries` | Est `0.25`/`500.0`, Act `0.0`/`1000.0` vs `0.0`/`0.24`/`500.01`/`1000.01` | Accepts exact bounds, rejects outside | PASS |
| B03 | `test_b03_leap_year_date_and_year_range_boundaries` | `2028-02-29`, `2000-01-01`, `2100-12-31` vs `1999-12-31`, `2101-01-01` | Accepts valid leap day & year range | PASS |
| B04 | `test_b04_same_day_due_is_not_overdue_and_counts_on_time` | `due_date == ref_date == completed_date` | `is_overdue() == False`, `on_time == True` | PASS |
| B05 | `test_b05_max_tags_boundary` | `8` tags (pass) vs `9` tags (fail) | Enforces `MAX_TAGS = 8` | PASS |
| B06 | `test_b06_large_task_id_five_digits` | `TP-10000` | Accepted cleanly by `^TP-\d{4,}$` | PASS |
| B07 | `test_b07_empty_json_file_loads_as_empty_list` | 0-byte JSON file | Returns `[]` without crashing | PASS |

---

## 4. Analytics & Visualization Test Cases (3)

| Test ID | Method | Scenario | Expected Outcome | Status |
|---|---|---|---|---|
| A01 | `test_a01_empty_dataset_analytics_safe` | 0 tasks passed to analyzer & visualizer | Returns safe zeroed KPIs; visualizer raises `AnalyticsError` | PASS |
| A02 | `test_a02_known_kpis_streaks_and_chart_outputs` | 5 curated tasks (3 completed, 1 pending, 1 cancelled) | Exact `75.0%` completion, `66.7%` on-time, `3`-day streak, 6 PNGs + MD created | PASS |
| A03 | `test_a03_all_cancelled_tasks_no_zero_division` | Only 1 `Cancelled` task | Zero-division avoided; `0.0%` rates returned | PASS |
