# TaskPulse — Integrated Python Productivity Management System

> **CSE101 Capstone Project** — *Programming for Problem Solving Using Python (Sec-C)*  
> **Institution:** K.R. Mangalam University | **Academic Year:** 2026–27  
> **Student:** Vivan (`2601060013`) | **Instructor:** Vibha Kushwaha | **Coordinator:** Lucky Verma

TaskPulse is a single, modular Python application that helps users **manage tasks**, **persist records safely using JSON & CSV**, **analyze productivity trends with Pandas**, **generate labelled visual insights with Matplotlib**, and **handle invalid inputs reliably** through strict validation and custom exceptions.

---

## Key Features

- **Unified Application (`main.py`):** Menu-driven interactive CLI (options `0–15`) plus scripted flags (`--list`, `--analyze`, `--charts`, `--report`, `--export-csv`, `--all`, `--demo-errors`, `--run-tests`).
- **Complete Task Lifecycle (Phase 2):** Add, view (sorted ASCII table & detail card), update (atomic validation), change status / mark complete, delete with single-step undo, keyword search, multi-criteria filter, overdue/due-soon alerts, and dynamic **urgency scoring (0–90)**.
- **Reliable Dual File Storage (Phase 2):**
  - Primary **JSON** storage with atomic write (`.tmp` -> `fsync` -> `os.replace`), automatic `.bak` backup, and backup restoration.
  - Portable **CSV** export & row-validated CSV import (isolates bad rows with line numbers without crashing).
- **Pandas Productivity Analytics (Phase 3):** Completion rate (excluding cancelled), on-time delivery rate, average days early/late, estimated vs. actual hours, estimation accuracy %, consecutive-day streaks, peak weekday, category/priority breakdowns, weekly trends, composite **Productivity Score (0–100)**, and automated plain-English insights.
- **6 High-Resolution Visual Charts (Phase 3):** Status donut + priority bars, weekly creation vs. completion trend with cumulative curve, category completion + weekday pattern, estimated vs. actual hours + parity scatter plot, Category × Priority workload heatmap, and an Executive Dashboard.
- **Robust Testing & Error Handling (Phase 4):** Custom exception hierarchy (`TaskPulseError` -> `ValidationError`, `TaskNotFoundError`, `DuplicateTaskError`, `StorageError`, `AnalyticsError`) with actionable CLI hints and **40 automated tests** (`valid`, `invalid`, `boundary`, and `analytics`).

---

## Project Structure

```text
taskpulse_capstone/
├── main.py                                          # Unified entry point (interactive + CLI flags)
├── requirements.txt                                 # Python dependencies
├── README.md                                        # Setup, usage, rubric map, and viva guide
├── TaskPulse_Capstone_Report_Vivan_2601060013.pdf   # Final PDF submission report
├── taskpulse/
│   ├── __init__.py                                  # Package metadata
│   ├── config.py                                    # Categories, priorities, boundaries, palette
│   ├── exceptions.py                                # Custom domain exception hierarchy
│   ├── models.py                                    # Task dataclass & strict validation helpers
│   ├── storage.py                                   # Atomic JSON (+ .bak) & CSV import/export
│   ├── manager.py                                   # TaskManager (CRUD, search, filter, sort, undo)
│   ├── analytics.py                                 # Pandas ProductivityAnalyzer & insight engine
│   ├── visualizer.py                                # Matplotlib 6-chart generator
│   └── cli.py                                       # Menu UI & aligned ASCII table formatters
├── data/
│   ├── sample_tasks.json                            # 36 realistic tasks (Oct–Dec 2026)
│   ├── sample_tasks.csv                             # Mirrored CSV dataset
│   └── seed_data.py                                 # Deterministic sample data generator
├── tests/
│   └── test_taskpulse.py                            # 40 unit tests (valid / invalid / boundary)
├── docs/
│   ├── phase1_system_design.md                      # Phase 1 design plan & data dictionary
│   ├── test_case_log.md                             # Phase 4 structured test case matrix
│   ├── output_traces.txt                            # Captured real CLI execution traces
│   ├── build_report.py                              # Reproducible evidence & PDF report builder
│   └── report.html                                  # Styled HTML source for PDF report
└── outputs/
    ├── summary_report.md                            # Auto-generated Pandas Markdown summary
    ├── charts/                                      # 6 generated PNG visualizations (220 DPI)
    └── traces/                                      # Rendered terminal screenshots of real runs
```

---

## Setup & Execution Steps

### 1. Create Virtual Environment & Install Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate          # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Launch the Interactive Application
```bash
python main.py
```

### 3. Useful Non-Interactive Commands
```bash
# Display all tasks sorted by dynamic urgency score
python main.py --list --ref-date 2026-12-05

# Print full Pandas analytics & automated insights
python main.py --analyze --ref-date 2026-12-05

# Generate all 6 PNG charts in outputs/charts/
python main.py --charts --ref-date 2026-12-05

# Run analytics + charts + Markdown report + CSV sync in one step
python main.py --all --ref-date 2026-12-05

# Run live non-destructive exception-handling demonstration (10 cases)
python main.py --demo-errors

# Run automated unit tests
python main.py --run-tests
# or with pytest:
pytest -v

# Regenerate the 36 sample records if modified during testing
python data/seed_data.py
```

---

## Capstone Rubric Alignment (100 Marks)

| Phase | Title | Marks | Key Evidence Files |
|---|---|---:|---|
| Phase 1 | Task Management Design and Planning | 20 | `docs/phase1_system_design.md`, `taskpulse/config.py`, PDF Section 2 |
| Phase 2 | Task Implementation and File Storage | 20 | `taskpulse/models.py`, `storage.py`, `manager.py`, `cli.py`, `main.py`, `data/sample_tasks.*` |
| Phase 3 | Productivity Analysis and Visualization | 20 | `taskpulse/analytics.py`, `visualizer.py`, `outputs/charts/*.png`, `outputs/summary_report.md` |
| Phase 4 | Testing and Exception Handling | 20 | `taskpulse/exceptions.py`, `tests/test_taskpulse.py`, `docs/test_case_log.md`, `--demo-errors` |
| Phase 5 | Final Report and Demonstration | 20 | `README.md`, `docs/output_traces.txt`, `outputs/traces/*.png`, `TaskPulse_Capstone_Report_Vivan_2601060013.pdf` |

---

## Generated Charts Gallery

1. `outputs/charts/01_status_and_priority_overview.png` — Status donut & grouped priority breakdown
2. `outputs/charts/02_completion_trend_weekly.png` — Weekly created vs. completed + cumulative trend
3. `outputs/charts/03_category_performance.png` — Category completion rate & weekday productivity
4. `outputs/charts/04_estimated_vs_actual_hours.png` — Effort hours comparison & parity scatter plot
5. `outputs/charts/05_priority_completion_heatmap.png` — Workload matrix (`Category × Priority`)
6. `outputs/charts/06_productivity_dashboard.png` — Combined 1-page Executive Dashboard

---

## Viva Quick-Reference (Key Python Concepts Used)

- **Dataclasses (`@dataclass` + `__post_init__`):** `Task` automatically invokes `self.validate()` whenever an object is instantiated, ensuring invalid states cannot exist in memory.
- **Custom Exception Inheritance:** All domain errors inherit from `TaskPulseError`, allowing the CLI loop to catch `TaskPulseError` in one place and print user-friendly `[ERROR]` + `Hint:` guidance.
- **Atomic File Writes (`os.fsync` + `os.replace`):** Writing to a `.tmp` file first and replacing atomically guarantees the primary JSON file is never left half-written on crash.
- **Atomic Updates in `TaskManager.update_task`:** A candidate copy (`Task.from_dict(data)`) is validated *before* replacing the entry in `self._tasks`, preventing partial mutation on invalid edits.
- **Pandas Vectorization & `to_period("W-SUN")`:** Dates are parsed with `pd.to_datetime`, variances are vectorized (`completed_dt - due_dt`), and weekly/pivot tables use `groupby` and `pd.pivot_table`.
- **Headless Matplotlib (`matplotlib.use("Agg")`):** Allows chart generation in any terminal, test runner, or server without requiring a GUI window.
