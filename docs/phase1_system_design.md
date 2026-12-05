# Phase 1 — Task Management Design and Planning

**Project:** TaskPulse — Integrated Python Productivity Management System  
**Course:** CSE101 — Programming for Problem Solving Using Python (Sec-C)  
**Student:** Vivan (`2601060013`) | **Academic Year:** 2026–27  
**Instructor:** Vibha Kushwaha | **Coordinator:** Lucky Verma

---

## 1. Problem Statement & Objectives

> *Design an integrated Python-based productivity management system that helps users manage tasks, analyze productivity trends and generate visual insights.*

### Pain Points Addressed
1. **Scattered tasks:** Students track labs, exams, coding practice, personal chores, and finances across sticky notes and chats without priorities or deadline visibility.
2. **No trend feedback:** Basic to-do lists only tick boxes—they do not measure on-time delivery, weekly output, category imbalances, or time estimation accuracy.
3. **Fragile manual tracking:** Unvalidated spreadsheets often break on bad dates, duplicate IDs, or negative hours.

### System Objectives
- Deliver **one unified Python application** (`main.py`) supporting interactive menu operation and reproducible CLI flags.
- Implement full **task lifecycle management** (Add, View, Update, Delete + Undo, Status Transitions, Search, Multi-filter, Sort, Overdue Alerts).
- Persist data reliably via **atomic JSON storage** with automatic `.bak` backups and **CSV import/export**.
- Analyze historical task performance with **Pandas** and produce **6 clearly labelled Matplotlib visual insights**.
- Enforce **strict validation and custom exception handling** backed by **40 automated unit tests** covering valid, invalid, and boundary inputs.

---

## 2. System Architecture

```text
+-----------------------------------------------------------------------+
|                       main.py (Unified Entry Point)                   |
|        Interactive CLI (TaskPulseCLI)   |   Scripted CLI Flags        |
+-----------------------------------+-----------------------------------+
                                    |
        +---------------------------+---------------------------+
        v                           v                           v
+------------------+     +---------------------+     +--------------------+
|   manager.py     |     |    analytics.py     |     |   visualizer.py    |
|  (TaskManager)   |     |(ProductivityAnalyzer)|    |(ProductivityVisual)|
| CRUD, Search,    |     | Pandas DataFrame,   |     | 6 High-DPI Charts  |
| Filter, Sort,    |     | KPIs, Streaks,      |     | (PNG via Agg),     |
| Undo, Alerts     |     | Weekly Trends,      |     | Exec Dashboard     |
+--------+---------+     | Auto Insights       |     +--------------------+
         |               +---------------------+
         v
+------------------+     +---------------------+
|    models.py     |     |     storage.py      |
| (Task dataclass) |<--->|  (StorageManager)   |
| Strict field &   |     | Atomic JSON + .bak  |
| cross-field rules|     | CSV Import / Export |
+--------+---------+     +----------+----------+
         |                          |
         v                          v
+------------------+     +---------------------+
|  exceptions.py   |     | data/sample_tasks.* |
| Custom Exception |     | (JSON & CSV files)  |
| Hierarchy + Hints|     +---------------------+
+------------------+
```

---

## 3. Task Data Dictionary (14 Fields)

| # | Field Name | Python Type | Required | Constraints / Rules | Example |
|---|---|---|---|---|---|
| 1 | `task_id` | `str` | Auto / Yes | Unique, matches `^TP-\d{4,}$`, case-normalized | `TP-0001` |
| 2 | `title` | `str` | Yes | 3–120 chars after whitespace collapse | `Prepare CSE101 Revision Notes` |
| 3 | `description` | `str` | No | 0–500 chars | `Summarize lists, dicts, sets.` |
| 4 | `category` | `str` | Yes | Enum of 6 valid categories (case-insensitive input) | `Academics` |
| 5 | `priority` | `str` | Yes | `Urgent`, `High`, `Medium`, `Low` | `High` |
| 6 | `status` | `str` | Yes | `Pending`, `In Progress`, `Completed`, `Cancelled` | `Completed` |
| 7 | `created_date` | `str` | Yes | Strict `YYYY-MM-DD`, year `2000–2100` | `2026-10-12` |
| 8 | `due_date` | `str` | Yes | Strict `YYYY-MM-DD`, must be `>= created_date` | `2026-10-15` |
| 9 | `completed_date` | `Optional[str]` | Conditional | Required when `Completed` (`>= created_date`); must be `None` otherwise | `2026-10-14` |
| 10 | `estimated_hours` | `float` | Yes | Finite number in `[0.25, 500.0]`, rounded to 2 decimals | `2.5` |
| 11 | `actual_hours` | `Optional[float]` | No | Finite number in `[0.0, 1000.0]` or `None` | `2.25` |
| 12 | `tags` | `list[str]` | No | Max 8 unique tags; each `<= 24` chars (`[a-z0-9_-]`) | `["cse101", "python"]` |
| 13 | `notes` | `str` | No | 0–500 chars | `Solved 15 practice problems.` |
| 14 | `updated_at` | `str` | Auto | Local ISO-8601 timestamp (`YYYY-MM-DDTHH:MM:SS`) | `2026-12-05T16:30:00` |

---

## 4. Category Logic

| Category | Scope / Typical Tasks | Chart Accent |
|---|---|---|
| `Academics` | Lectures, lab assignments, exam prep, capstone reports, quizzes | Navy `#1E3A5F` |
| `Coding` | Software engineering projects, DSA practice, Git/tooling, refactoring | Royal Blue `#2563EB` |
| `Career` | Resume drafting, LinkedIn updates, seminars, mock interviews | Violet `#7C3AED` |
| `Health` | Running, gym workouts, sports, sleep hygiene, checkups | Emerald `#059669` |
| `Personal` | Travel booking, laptop organization, errands, room setup | Amber `#D97706` |
| `Finance` | Monthly budgets, tuition/exam fees, subscription audits, expense logs | Teal `#0D9488` |

---

## 5. Priority Rules & Dynamic Urgency Score

To rank active (`Pending` / `In Progress`) tasks intelligently, TaskPulse computes a **Dynamic Urgency Score (0–90)**:

```text
urgency_score = base_priority_weight + deadline_proximity_bonus
(Completed and Cancelled tasks receive score 0)
```

| Priority Level | Base Weight | Recommended SLA | Use Case |
|---|---|---|---|
| `Urgent` | `40` | Same day – 1 day | Imminent exams, fee deadlines, critical capstones |
| `High` | `30` | 2 – 3 days | Graded labs, core coding milestones, key bookings |
| `Medium` | `20` | 4 – 7 days | Weekly workouts, budgets, skill practice |
| `Low` | `10` | Flexible (> 7 days) | Routine organization, optional reading |

| Days Until Due (`due_date - ref_date`) | Proximity Bonus |
|---|---|
| `< 0` (Overdue) | `+50` |
| `0` (Due Today) | `+35` |
| `1 – 2` days | `+25` |
| `3 – 5` days | `+15` |
| `6 – 10` days | `+5` |
| `> 10` days | `+0` |

---

## 6. Task Status Lifecycle

```text
                 +-------------+
       +-------->|   Pending   |<--------+
       |         +------+------+         |
   (reopen)             |            (reopen)
       |                v                |
       |         +-------------+         |
       +---------+ In Progress +---------+
       |         +---+-----+---+         |
       |             |     |             |
       |  (complete) v     v (cancel)    |
       |      +-----------+ +----------+ |
       +------+ Completed | |Cancelled +-+
              +-----------+ +----------+
          (sets completed_date)  (clears completed_date)
```

---

## 7. Storage Format Decision (JSON vs. CSV)

| Criterion | JSON (Primary Store) | CSV (Interchange / Export) |
|---|---|---|
| Nested types (`tags` list, `null`) | Native support | Requires delimiter (`;`) & empty-string mapping |
| Metadata envelope (`schema_version`, `saved_at`, `record_count`) | Supported | Not native |
| Spreadsheet / Excel readability | Requires import | Opens directly |
| Crash safety | Atomic `.tmp` + `fsync` + `os.replace` + `.bak` backup | Atomic `.tmp` + `os.replace` |
| Partial error recovery on import | Strict full-file validation + `.bak` restore | Row-by-row validation with line-level error log |

**Decision:** Use **JSON** (`data/sample_tasks.json`) as the authoritative primary store for type fidelity and backup recovery, paired with built-in **CSV export/import** (`data/sample_tasks.csv`) for spreadsheet portability.

---

## 8. Composite Productivity Score Formula (Phase 3)

```text
Score = clip(0, 100,
    0.45 * Completion_Rate_%
  + 0.35 * On_Time_Delivery_%
  + 0.20 * Estimation_Accuracy_%
  - min(15, (Overdue_Active / Total_Active) * 20)
)
```

- **Completion Rate (%):** `Completed / (Total - Cancelled) * 100`
- **On-Time Delivery (%):** `Completed_On_Or_Before_Due / Completed * 100`
- **Estimation Accuracy (%):** `max(0, (1 - mean(|actual - est| / est)) * 100)` across completed tasks with logged hours
- **Overdue Penalty:** Up to `-15` points proportional to the fraction of active tasks currently overdue.

---

## 9. Expected Output Formats

1. **Interactive Tabular CLI View:** Aligned fixed-width ASCII table (`ID | Title | Category | Priority | Status | Due Date | Est/Act h | Urg`) with `!` flag marking overdue items.
2. **Terminal Analytics Dashboard:** Structured KPI summary, category & priority tables, and numbered plain-English insights.
3. **Visual Insights (PNG, 220 DPI):** 6 labelled charts saved under `outputs/charts/`.
4. **Exported Reports:** Markdown report (`outputs/summary_report.md`), CSV table (`data/sample_tasks.csv`), and final submission PDF (`TaskPulse_Capstone_Report_Vivan_2601060013.pdf`).
