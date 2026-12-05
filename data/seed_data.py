"""Deterministic generator for realistic sample records (36 tasks across Oct–Dec 2026)."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from taskpulse.config import DEFAULT_CSV_PATH, DEFAULT_JSON_PATH
from taskpulse.models import Task
from taskpulse.storage import StorageManager


SAMPLE_RECORDS: list[dict] = [
    # Week 1: Oct 12–18, 2026
    dict(task_id="TP-0001", title="Review Python Loops and Functions", description="Revise unit 1 notes on control flow, recursion, and function scope.", category="Academics", priority="High", status="Completed", created_date="2026-10-12", due_date="2026-10-15", completed_date="2026-10-14", estimated_hours=2.5, actual_hours=2.25, tags=["cse101", "python", "revision"], notes="Solved 15 practice problems."),
    dict(task_id="TP-0002", title="Configure Git and GitHub SSH Keys", description="Set up local Git identity and SSH authentication for lab repos.", category="Coding", priority="Medium", status="Completed", created_date="2026-10-12", due_date="2026-10-16", completed_date="2026-10-15", estimated_hours=1.0, actual_hours=1.25, tags=["git", "setup"], notes="Verified push to test repo."),
    dict(task_id="TP-0003", title="Draft Monthly Student Budget Sheet", description="Track hostel, transport, books, and food allowances for October.", category="Finance", priority="Medium", status="Completed", created_date="2026-10-13", due_date="2026-10-18", completed_date="2026-10-17", estimated_hours=1.5, actual_hours=1.5, tags=["budget", "october"], notes="Saved 12% buffer."),
    dict(task_id="TP-0004", title="Morning 5K Run & Mobility Session", description="Baseline endurance run around campus track.", category="Health", priority="Low", status="Completed", created_date="2026-10-14", due_date="2026-10-18", completed_date="2026-10-18", estimated_hours=1.0, actual_hours=1.0, tags=["fitness", "cardio"], notes="Pace 6:10/km."),

    # Week 2: Oct 19–25, 2026
    dict(task_id="TP-0005", title="Build CLI Expense Splitter Mini-App", description="Practice dictionaries and file I/O using a roommate bill splitter.", category="Coding", priority="Medium", status="Completed", created_date="2026-10-19", due_date="2026-10-23", completed_date="2026-10-22", estimated_hours=3.0, actual_hours=3.5, tags=["python", "cli", "practice"], notes="Added JSON save option."),
    dict(task_id="TP-0006", title="Complete Linear Algebra Problem Set 2", description="Matrix multiplication, determinants, and row echelon form exercises.", category="Academics", priority="High", status="Completed", created_date="2026-10-19", due_date="2026-10-24", completed_date="2026-10-25", estimated_hours=4.0, actual_hours=4.75, tags=["math", "assignment"], notes="Submitted 1 day late; tough proofs."),
    dict(task_id="TP-0007", title="Update LinkedIn Headline & Coursework", description="Add B.Tech first-semester coursework and skills summary.", category="Career", priority="Low", status="Completed", created_date="2026-10-20", due_date="2026-10-26", completed_date="2026-10-24", estimated_hours=1.0, actual_hours=0.75, tags=["linkedin", "profile"], notes="Added GitHub link."),
    dict(task_id="TP-0008", title="Organize Laptop Study Folders", description="Sort lecture PDFs by course code and back up to cloud drive.", category="Personal", priority="Low", status="Completed", created_date="2026-10-21", due_date="2026-10-25", completed_date="2026-10-23", estimated_hours=1.0, actual_hours=1.0, tags=["organization", "backup"], notes="Freed 4.2 GB."),

    # Week 3: Oct 26–Nov 1, 2026
    dict(task_id="TP-0009", title="Prepare CSE101 Mid-Term Revision Notes", description="Summarize lists, tuples, sets, dicts, strings, and comprehensions.", category="Academics", priority="Urgent", status="Completed", created_date="2026-10-26", due_date="2026-10-30", completed_date="2026-10-29", estimated_hours=4.5, actual_hours=4.0, tags=["cse101", "exam", "notes"], notes="Created 6-page cheat sheet."),
    dict(task_id="TP-0010", title="Solve 20 HackerRank Python Challenges", description="Focus on string parsing, nested lists, and collections module.", category="Coding", priority="High", status="Completed", created_date="2026-10-27", due_date="2026-11-01", completed_date="2026-10-31", estimated_hours=5.0, actual_hours=5.5, tags=["dsa", "python", "hackerrank"], notes="Earned silver badge."),
    dict(task_id="TP-0011", title="Attend Campus AI & Data Science Seminar", description="Take structured notes on ML career roadmaps.", category="Career", priority="Medium", status="Completed", created_date="2026-10-27", due_date="2026-10-30", completed_date="2026-10-30", estimated_hours=2.0, actual_hours=2.0, tags=["seminar", "ai"], notes="Connected with 2 speakers."),
    dict(task_id="TP-0012", title="Annual Eye Checkup Appointment", description="Verify anti-glare prescription before mid-term exams.", category="Health", priority="Medium", status="Cancelled", created_date="2026-10-28", due_date="2026-11-02", completed_date=None, estimated_hours=1.5, actual_hours=None, tags=["checkup"], notes="Rescheduled to winter break."),

    # Week 4: Nov 2–8, 2026
    dict(task_id="TP-0013", title="Submit AML001 Data Cleaning Lab", description="Handle missing values, outliers, and type conversions in Pandas.", category="Academics", priority="High", status="Completed", created_date="2026-11-02", due_date="2026-11-06", completed_date="2026-11-05", estimated_hours=3.5, actual_hours=3.25, tags=["aml001", "pandas", "lab"], notes="Passed all rubric checks."),
    dict(task_id="TP-0014", title="Build Reusable CSV Validator Script", description="Practice csv.DictReader, try-except blocks, and custom exceptions.", category="Coding", priority="High", status="Completed", created_date="2026-11-03", due_date="2026-11-07", completed_date="2026-11-06", estimated_hours=2.5, actual_hours=3.0, tags=["python", "csv", "testing"], notes="Reused concepts in TaskPulse."),
    dict(task_id="TP-0015", title="Pay Exam Fee & Save Digital Receipt", description="Complete semester portal fee payment before late penalty.", category="Finance", priority="Urgent", status="Completed", created_date="2026-11-03", due_date="2026-11-05", completed_date="2026-11-04", estimated_hours=0.5, actual_hours=0.5, tags=["fees", "receipt"], notes="Stored PDF receipt in Drive."),
    dict(task_id="TP-0016", title="3-Day Strength & Core Workout Plan", description="Log push/pull/legs sessions across the week.", category="Health", priority="Medium", status="Completed", created_date="2026-11-02", due_date="2026-11-08", completed_date="2026-11-08", estimated_hours=3.0, actual_hours=2.75, tags=["fitness", "gym"], notes="Completed all 3 days."),

    # Week 5: Nov 9–15, 2026
    dict(task_id="TP-0017", title="Complete Matplotlib Plotting Lab", description="Create bar, line, scatter, and histogram charts with proper labels.", category="Academics", priority="High", status="Completed", created_date="2026-11-09", due_date="2026-11-13", completed_date="2026-11-12", estimated_hours=3.0, actual_hours=2.75, tags=["matplotlib", "aml001", "lab"], notes="Exported 300-DPI images."),
    dict(task_id="TP-0018", title="Design First-Year Technical Resume", description="Draft single-page ATS-friendly resume highlighting Python projects.", category="Career", priority="High", status="Completed", created_date="2026-11-10", due_date="2026-11-15", completed_date="2026-11-17", estimated_hours=3.0, actual_hours=3.75, tags=["resume", "career"], notes="Took extra review cycle with mentor."),
    dict(task_id="TP-0019", title="Refactor CSE103 Portfolio HTML/CSS", description="Improve mobile responsiveness and accessibility labels.", category="Coding", priority="Medium", status="Completed", created_date="2026-11-11", due_date="2026-11-16", completed_date="2026-11-15", estimated_hours=4.0, actual_hours=4.25, tags=["cse103", "web", "portfolio"], notes="Clean Lighthouse score."),
    dict(task_id="TP-0020", title="Book Winter Train Tickets Home", description="Reserve return ticket for semester break before prices surge.", category="Personal", priority="High", status="Completed", created_date="2026-11-12", due_date="2026-11-14", completed_date="2026-11-13", estimated_hours=0.5, actual_hours=0.75, tags=["travel", "home"], notes="Confirmed berth."),

    # Week 6: Nov 16–22, 2026
    dict(task_id="TP-0021", title="Practice OOP & Dataclasses Workshop", description="Implement inheritance, composition, and dunder methods in Python.", category="Coding", priority="High", status="Completed", created_date="2026-11-16", due_date="2026-11-20", completed_date="2026-11-19", estimated_hours=3.5, actual_hours=3.0, tags=["python", "oop", "cse101"], notes="Clear mental model of dataclasses."),
    dict(task_id="TP-0022", title="Write CSE101 Unit 4 Quiz Preparation", description="Focus on exception handling, file modes, and standard library modules.", category="Academics", priority="Urgent", status="Completed", created_date="2026-11-17", due_date="2026-11-21", completed_date="2026-11-20", estimated_hours=2.5, actual_hours=2.5, tags=["cse101", "quiz"], notes="Scored 19/20."),
    dict(task_id="TP-0023", title="Cancel Unused Cloud Trial Subscription", description="Audit bank statement and terminate unused hosting trial.", category="Finance", priority="Medium", status="Completed", created_date="2026-11-18", due_date="2026-11-22", completed_date="2026-11-21", estimated_hours=0.5, actual_hours=0.5, tags=["subscriptions", "finance"], notes="Avoided renewal charge."),
    dict(task_id="TP-0024", title="Order Ergonomic Desk Lamp", description="Compare warm LED study lamps under budget.", category="Personal", priority="Low", status="Cancelled", created_date="2026-11-19", due_date="2026-11-25", completed_date=None, estimated_hours=0.5, actual_hours=None, tags=["desk", "shopping"], notes="Borrowed spare lamp from roommate."),

    # Week 7: Nov 23–29, 2026
    dict(task_id="TP-0025", title="Phase 1: TaskPulse Architecture Plan", description="Define 14 task fields, 6 categories, priority weights, and storage schema.", category="Coding", priority="Urgent", status="Completed", created_date="2026-11-24", due_date="2026-11-27", completed_date="2026-11-27", estimated_hours=3.0, actual_hours=2.75, tags=["capstone", "design", "cse101"], notes="Approved modular layout."),
    dict(task_id="TP-0026", title="Review Sleep Hygiene & Hydration Log", description="Maintain 7.5+ hrs sleep and 3L water intake before project week.", category="Health", priority="Medium", status="Completed", created_date="2026-11-24", due_date="2026-11-29", completed_date="2026-11-29", estimated_hours=1.0, actual_hours=1.0, tags=["health", "habits"], notes="Averaged 7.6 hrs/night."),
    dict(task_id="TP-0027", title="Submit CSE103 Portfolio Capstone", description="Finalize README, screenshots, and upload report to Zosima AI.", category="Academics", priority="Urgent", status="Completed", created_date="2026-11-25", due_date="2026-11-29", completed_date="2026-12-01", estimated_hours=5.0, actual_hours=6.0, tags=["cse103", "capstone"], notes="Submitted after extra polish."),

    # Week 8: Nov 30–Dec 6, 2026 (includes streak ending Dec 4 + active/overdue realistic backlog)
    dict(task_id="TP-0028", title="Phase 2: Implement CRUD & JSON Storage", description="Build models, atomic JSON save with backups, and CSV import/export.", category="Coding", priority="Urgent", status="Completed", created_date="2026-11-30", due_date="2026-12-03", completed_date="2026-12-02", estimated_hours=5.0, actual_hours=5.25, tags=["capstone", "python", "storage"], notes="Atomic os.replace + .bak backup."),
    dict(task_id="TP-0029", title="Phase 3: Pandas Productivity Analyzer", description="Compute completion rate, on-time %, streaks, and weekly trends.", category="Coding", priority="High", status="Completed", created_date="2026-12-01", due_date="2026-12-04", completed_date="2026-12-03", estimated_hours=4.0, actual_hours=3.75, tags=["capstone", "pandas", "analytics"], notes="Added composite 0-100 score."),
    dict(task_id="TP-0030", title="Log November Expense Summary", description="Reconcile UPI transactions and categorize dining vs supplies.", category="Finance", priority="Medium", status="Completed", created_date="2026-12-01", due_date="2026-12-05", completed_date="2026-12-04", estimated_hours=1.5, actual_hours=1.25, tags=["budget", "november"], notes="Under budget by 8%."),
    dict(task_id="TP-0031", title="Revise Discrete Math Graph Theory", description="Review BFS, DFS, trees, and shortest-path definitions.", category="Academics", priority="High", status="Pending", created_date="2026-11-28", due_date="2026-12-03", completed_date=None, estimated_hours=3.0, actual_hours=None, tags=["math", "exam"], notes="Overdue — finish before next quiz."),
    dict(task_id="TP-0032", title="Schedule Peer Mock Technical Interview", description="Book 45-minute Python problem-solving session with study partner.", category="Career", priority="Medium", status="Pending", created_date="2026-11-29", due_date="2026-12-04", completed_date=None, estimated_hours=1.5, actual_hours=None, tags=["interview", "career"], notes="Overdue — send calendar invite."),
    dict(task_id="TP-0033", title="Phase 4: Run Edge-Case & Unit Tests", description="Execute valid, invalid, and boundary test suites across all modules.", category="Coding", priority="Urgent", status="In Progress", created_date="2026-12-03", due_date="2026-12-05", completed_date=None, estimated_hours=2.5, actual_hours=1.5, tags=["capstone", "testing", "pytest"], notes="40+ cases planned."),
    dict(task_id="TP-0034", title="Phase 5: Finalize Capstone PDF & Repo", description="Embed charts, CLI output traces, viva guide, and push to GitHub.", category="Academics", priority="Urgent", status="In Progress", created_date="2026-12-04", due_date="2026-12-07", completed_date=None, estimated_hours=3.0, actual_hours=1.0, tags=["capstone", "report", "cse101"], notes="Review before Zosima upload."),
    dict(task_id="TP-0035", title="Start AML001 Feature Engineering Plan", description="Explore dataset schema and feature scaling strategy for AML001.", category="Academics", priority="High", status="Pending", created_date="2026-12-04", due_date="2026-12-11", completed_date=None, estimated_hours=4.0, actual_hours=None, tags=["aml001", "capstone"], notes="Next milestone after CSE101."),
    dict(task_id="TP-0036", title="Evening Badminton & Recovery Stretch", description="Play 1 hour doubles match and stretch shoulders/hamstrings.", category="Health", priority="Low", status="Pending", created_date="2026-12-05", due_date="2026-12-09", completed_date=None, estimated_hours=1.5, actual_hours=None, tags=["fitness", "sports"], notes="Book court on campus app."),
]


def seed() -> None:
    storage = StorageManager()
    tasks = [Task.from_dict(record) for record in SAMPLE_RECORDS]
    storage.save_json(tasks, DEFAULT_JSON_PATH, create_backup=False)
    storage.export_csv(tasks, DEFAULT_CSV_PATH)
    print(f"[OK] Seeded {len(tasks)} sample tasks to:")
    print(f"     JSON: {DEFAULT_JSON_PATH}")
    print(f"     CSV : {DEFAULT_CSV_PATH}")


if __name__ == "__main__":
    seed()
