"""Pandas-based productivity analytics engine and insight generator for TaskPulse."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

from .config import (
    ACTIVE_STATUSES,
    VALID_CATEGORIES,
    VALID_PRIORITIES,
    VALID_STATUSES,
)
from .exceptions import AnalyticsError
from .models import Task, current_timestamp


class ProductivityAnalyzer:
    """Computes KPIs, breakdowns, completion trends, and automated insights using Pandas."""

    WEEKDAY_ORDER: tuple[str, ...] = (
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    )

    def __init__(
        self,
        tasks: list[Task],
        *,
        reference_date: Optional[date] = None,
    ) -> None:
        self.tasks = list(tasks)
        self.reference_date = reference_date or date.today()
        self.df = self._build_dataframe(self.tasks, self.reference_date)

    @staticmethod
    def _build_dataframe(tasks: list[Task], ref_date: date) -> pd.DataFrame:
        """Convert Task objects into a typed Pandas DataFrame with derived columns."""
        columns = [
            "task_id",
            "title",
            "category",
            "priority",
            "status",
            "created_date",
            "due_date",
            "completed_date",
            "estimated_hours",
            "actual_hours",
            "tag_count",
            "is_overdue",
            "on_time",
            "days_variance",
            "hours_variance",
            "urgency_score",
        ]
        if not tasks:
            return pd.DataFrame(columns=columns)

        rows: list[dict[str, Any]] = []
        for task in tasks:
            rows.append(
                {
                    "task_id": task.task_id,
                    "title": task.title,
                    "category": task.category,
                    "priority": task.priority,
                    "status": task.status,
                    "created_date": task.created_date,
                    "due_date": task.due_date,
                    "completed_date": task.completed_date,
                    "estimated_hours": float(task.estimated_hours),
                    "actual_hours": np.nan if task.actual_hours is None else float(task.actual_hours),
                    "tag_count": len(task.tags),
                    "is_overdue": task.is_overdue(ref_date),
                    "on_time": task.is_completed_on_time(),
                    "urgency_score": task.urgency_score(ref_date),
                }
            )

        df = pd.DataFrame(rows)
        df["created_dt"] = pd.to_datetime(df["created_date"])
        df["due_dt"] = pd.to_datetime(df["due_date"])
        df["completed_dt"] = pd.to_datetime(df["completed_date"], errors="coerce")

        # Negative days_variance means completed early; positive means completed late
        df["days_variance"] = (df["completed_dt"] - df["due_dt"]).dt.days
        # Positive hours_variance means task took longer than estimated
        df["hours_variance"] = df["actual_hours"] - df["estimated_hours"]
        return df

    def compute_streaks(self) -> dict[str, int]:
        """Compute longest and current consecutive-day completion streaks."""
        if self.df.empty:
            return {"longest_streak_days": 0, "current_streak_days": 0}

        completed_dates = sorted(
            {
                ts.date()
                for ts in self.df.loc[self.df["status"] == "Completed", "completed_dt"].dropna()
            }
        )
        if not completed_dates:
            return {"longest_streak_days": 0, "current_streak_days": 0}

        longest = 1
        running = 1
        for prev_dt, curr_dt in zip(completed_dates, completed_dates[1:]):
            if (curr_dt - prev_dt).days == 1:
                running += 1
                longest = max(longest, running)
            else:
                running = 1

        # Current streak counts backwards from reference_date (or yesterday if nothing done today yet)
        date_set = set(completed_dates)
        cursor = self.reference_date
        if cursor not in date_set and (cursor - timedelta(days=1)) in date_set:
            cursor = cursor - timedelta(days=1)
        current = 0
        while cursor in date_set:
            current += 1
            cursor -= timedelta(days=1)

        return {"longest_streak_days": longest, "current_streak_days": current}

    def summary_kpis(self) -> dict[str, Any]:
        """Calculate top-level productivity KPIs and a composite 0-100 productivity score."""
        total = len(self.df)
        if total == 0:
            return {
                "reference_date": self.reference_date.isoformat(),
                "total_tasks": 0,
                "completed_tasks": 0,
                "in_progress_tasks": 0,
                "pending_tasks": 0,
                "cancelled_tasks": 0,
                "active_tasks": 0,
                "overdue_tasks": 0,
                "completion_rate_pct": 0.0,
                "on_time_count": 0,
                "late_count": 0,
                "on_time_rate_pct": 0.0,
                "total_estimated_hours": 0.0,
                "total_actual_hours": 0.0,
                "completed_estimated_hours": 0.0,
                "avg_estimated_hours": 0.0,
                "avg_actual_hours": 0.0,
                "estimation_accuracy_pct": 0.0,
                "avg_days_variance": 0.0,
                "longest_streak_days": 0,
                "current_streak_days": 0,
                "peak_weekday": "N/A",
                "productivity_score": 0.0,
                "date_span": "No records",
            }

        counts = self.df["status"].value_counts().to_dict()
        completed = int(counts.get("Completed", 0))
        in_progress = int(counts.get("In Progress", 0))
        pending = int(counts.get("Pending", 0))
        cancelled = int(counts.get("Cancelled", 0))
        active = in_progress + pending
        overdue = int(self.df["is_overdue"].sum())

        non_cancelled = total - cancelled
        completion_rate = (completed / non_cancelled * 100.0) if non_cancelled > 0 else 0.0

        comp_df = self.df[self.df["status"] == "Completed"]
        on_time_count = int((comp_df["on_time"] == True).sum())  # noqa: E712
        late_count = int((comp_df["on_time"] == False).sum())  # noqa: E712
        on_time_rate = (on_time_count / completed * 100.0) if completed > 0 else 0.0

        total_est = float(self.df["estimated_hours"].sum())
        logged_df = self.df.dropna(subset=["actual_hours"])
        total_act = float(logged_df["actual_hours"].sum()) if not logged_df.empty else 0.0

        comp_logged = comp_df.dropna(subset=["actual_hours"])
        comp_est = float(comp_logged["estimated_hours"].sum()) if not comp_logged.empty else 0.0
        comp_act = float(comp_logged["actual_hours"].sum()) if not comp_logged.empty else 0.0

        if not comp_logged.empty and comp_est > 0:
            rel_err = (comp_logged["actual_hours"] - comp_logged["estimated_hours"]).abs() / comp_logged["estimated_hours"]
            est_accuracy = float(max(0.0, (1.0 - rel_err.mean()) * 100.0))
        else:
            est_accuracy = 0.0

        avg_days_var = (
            float(comp_df["days_variance"].dropna().mean())
            if not comp_df["days_variance"].dropna().empty
            else 0.0
        )

        # Peak completion weekday
        if not comp_df["completed_dt"].dropna().empty:
            weekday_counts = comp_df["completed_dt"].dt.day_name().value_counts()
            peak_weekday = f"{weekday_counts.index[0]} ({int(weekday_counts.iloc[0])})"
        else:
            peak_weekday = "N/A"

        streaks = self.compute_streaks()

        # Composite Productivity Score (0-100):
        # 45% Completion Rate + 35% On-Time Delivery + 20% Estimation Accuracy - Overdue Penalty (max 15)
        overdue_ratio = (overdue / active) if active > 0 else 0.0
        overdue_penalty = min(15.0, overdue_ratio * 20.0)
        raw_score = (
            0.45 * completion_rate
            + 0.35 * on_time_rate
            + 0.20 * est_accuracy
            - overdue_penalty
        )
        score = max(0.0, min(100.0, raw_score))

        min_date = self.df["created_dt"].min().strftime("%Y-%m-%d")
        max_date = self.df["due_dt"].max().strftime("%Y-%m-%d")

        return {
            "reference_date": self.reference_date.isoformat(),
            "total_tasks": total,
            "completed_tasks": completed,
            "in_progress_tasks": in_progress,
            "pending_tasks": pending,
            "cancelled_tasks": cancelled,
            "active_tasks": active,
            "overdue_tasks": overdue,
            "completion_rate_pct": round(completion_rate, 1),
            "on_time_count": on_time_count,
            "late_count": late_count,
            "on_time_rate_pct": round(on_time_rate, 1),
            "total_estimated_hours": round(total_est, 2),
            "total_actual_hours": round(total_act, 2),
            "completed_estimated_hours": round(comp_est, 2),
            "completed_actual_hours": round(comp_act, 2),
            "avg_estimated_hours": round(float(self.df["estimated_hours"].mean()), 2),
            "avg_actual_hours": round(float(comp_logged["actual_hours"].mean()), 2) if not comp_logged.empty else 0.0,
            "estimation_accuracy_pct": round(est_accuracy, 1),
            "avg_days_variance": round(avg_days_var, 2),
            "longest_streak_days": streaks["longest_streak_days"],
            "current_streak_days": streaks["current_streak_days"],
            "peak_weekday": peak_weekday,
            "productivity_score": round(score, 1),
            "date_span": f"{min_date} to {max_date}",
        }

    def status_breakdown(self) -> pd.DataFrame:
        """Return task counts and share percentage by status."""
        if self.df.empty:
            return pd.DataFrame(columns=["status", "count", "share_pct"])
        counts = self.df["status"].value_counts().reindex(VALID_STATUSES, fill_value=0)
        total = max(len(self.df), 1)
        return pd.DataFrame(
            {
                "status": counts.index,
                "count": counts.values.astype(int),
                "share_pct": np.round(counts.values / total * 100.0, 1),
            }
        )

    def category_summary(self) -> pd.DataFrame:
        """Aggregate task counts, completion %, on-time %, and hours per category."""
        cols = [
            "category",
            "total",
            "completed",
            "active",
            "overdue",
            "completion_rate_pct",
            "on_time_rate_pct",
            "est_hours",
            "actual_hours",
        ]
        if self.df.empty:
            return pd.DataFrame(columns=cols)

        rows: list[dict[str, Any]] = []
        for cat in VALID_CATEGORIES:
            sub = self.df[self.df["category"] == cat]
            if sub.empty:
                continue
            total = len(sub)
            completed_sub = sub[sub["status"] == "Completed"]
            completed = len(completed_sub)
            cancelled = int((sub["status"] == "Cancelled").sum())
            active = int(sub["status"].isin(ACTIVE_STATUSES).sum())
            overdue = int(sub["is_overdue"].sum())
            denom = total - cancelled
            comp_rate = (completed / denom * 100.0) if denom > 0 else 0.0
            on_time = int((completed_sub["on_time"] == True).sum())  # noqa: E712
            on_time_rate = (on_time / completed * 100.0) if completed > 0 else 0.0
            rows.append(
                {
                    "category": cat,
                    "total": total,
                    "completed": completed,
                    "active": active,
                    "overdue": overdue,
                    "completion_rate_pct": round(comp_rate, 1),
                    "on_time_rate_pct": round(on_time_rate, 1),
                    "est_hours": round(float(sub["estimated_hours"].sum()), 2),
                    "actual_hours": round(float(sub["actual_hours"].fillna(0.0).sum()), 2),
                }
            )
        return pd.DataFrame(rows, columns=cols).sort_values(
            by=["completion_rate_pct", "total"], ascending=[False, False]
        ).reset_index(drop=True)

    def priority_summary(self) -> pd.DataFrame:
        """Aggregate task counts, completion %, overdue counts, and hours per priority level."""
        cols = [
            "priority",
            "total",
            "completed",
            "active",
            "overdue",
            "completion_rate_pct",
            "avg_est_hours",
        ]
        if self.df.empty:
            return pd.DataFrame(columns=cols)

        rows: list[dict[str, Any]] = []
        for prio in VALID_PRIORITIES:
            sub = self.df[self.df["priority"] == prio]
            total = len(sub)
            completed = int((sub["status"] == "Completed").sum())
            cancelled = int((sub["status"] == "Cancelled").sum())
            active = int(sub["status"].isin(ACTIVE_STATUSES).sum())
            overdue = int(sub["is_overdue"].sum())
            denom = total - cancelled
            comp_rate = (completed / denom * 100.0) if denom > 0 else 0.0
            avg_est = float(sub["estimated_hours"].mean()) if total > 0 else 0.0
            rows.append(
                {
                    "priority": prio,
                    "total": total,
                    "completed": completed,
                    "active": active,
                    "overdue": overdue,
                    "completion_rate_pct": round(comp_rate, 1),
                    "avg_est_hours": round(avg_est, 2),
                }
            )
        return pd.DataFrame(rows, columns=cols)

    def weekly_trends(self) -> pd.DataFrame:
        """Compute weekly tasks created, completed, cumulative completed, and hours logged."""
        cols = [
            "week_start",
            "week_label",
            "created",
            "completed",
            "cumulative_completed",
            "hours_completed",
        ]
        if self.df.empty:
            return pd.DataFrame(columns=cols)

        created_weeks = self.df["created_dt"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
        created_series = created_weeks.value_counts()

        comp_df = self.df[self.df["status"] == "Completed"].dropna(subset=["completed_dt"]).copy()
        if not comp_df.empty:
            comp_df["comp_week"] = comp_df["completed_dt"].dt.to_period("W-SUN").apply(
                lambda p: p.start_time
            )
            completed_series = comp_df.groupby("comp_week").size()
            hours_series = comp_df.groupby("comp_week")["actual_hours"].sum().fillna(0.0)
        else:
            completed_series = pd.Series(dtype=int)
            hours_series = pd.Series(dtype=float)

        all_dates = list(created_series.index) + list(completed_series.index)
        if not all_dates:
            return pd.DataFrame(columns=cols)

        start = min(all_dates)
        end = max(all_dates)
        week_range = pd.date_range(start=start, end=end, freq="W-MON")
        if start not in week_range:
            week_range = week_range.union(pd.DatetimeIndex([start])).sort_values()

        rows: list[dict[str, Any]] = []
        running_total = 0
        for wk in week_range:
            c_cnt = int(created_series.get(wk, 0))
            d_cnt = int(completed_series.get(wk, 0))
            hrs = float(hours_series.get(wk, 0.0))
            running_total += d_cnt
            rows.append(
                {
                    "week_start": wk.strftime("%Y-%m-%d"),
                    "week_label": wk.strftime("%d %b"),
                    "created": c_cnt,
                    "completed": d_cnt,
                    "cumulative_completed": running_total,
                    "hours_completed": round(hrs, 2),
                }
            )
        return pd.DataFrame(rows, columns=cols)

    def weekday_completions(self) -> pd.DataFrame:
        """Count completed tasks grouped by weekday (Monday through Sunday)."""
        if self.df.empty:
            return pd.DataFrame({"weekday": list(self.WEEKDAY_ORDER), "completed": [0] * 7})
        comp_dt = self.df.loc[self.df["status"] == "Completed", "completed_dt"].dropna()
        counts = comp_dt.dt.day_name().value_counts().reindex(self.WEEKDAY_ORDER, fill_value=0)
        return pd.DataFrame({"weekday": counts.index, "completed": counts.values.astype(int)})

    def category_priority_matrix(self) -> pd.DataFrame:
        """Create a pivot matrix of task counts (categories x priorities)."""
        if self.df.empty:
            return pd.DataFrame(0, index=list(VALID_CATEGORIES), columns=list(VALID_PRIORITIES))
        pivot = pd.pivot_table(
            self.df,
            values="task_id",
            index="category",
            columns="priority",
            aggfunc="count",
            fill_value=0,
        )
        return pivot.reindex(index=VALID_CATEGORIES, columns=VALID_PRIORITIES, fill_value=0)

    def completed_hours_comparison(self) -> pd.DataFrame:
        """Return completed tasks that have both estimated and actual hours logged."""
        cols = ["task_id", "title", "category", "priority", "estimated_hours", "actual_hours", "hours_variance"]
        if self.df.empty:
            return pd.DataFrame(columns=cols)
        sub = self.df[
            (self.df["status"] == "Completed") & (self.df["actual_hours"].notna())
        ][cols].copy()
        return sub.reset_index(drop=True)

    def generate_insights(self) -> list[str]:
        """Produce actionable, plain-English observations from analyzed metrics."""
        kpis = self.summary_kpis()
        if kpis["total_tasks"] == 0:
            return ["No tasks found yet. Add tasks or import sample records to unlock productivity insights."]

        insights: list[str] = []

        # 1. Overall health
        score = kpis["productivity_score"]
        tier = (
            "Excellent" if score >= 80
            else "Strong" if score >= 65
            else "Moderate" if score >= 50
            else "Needs Attention"
        )
        insights.append(
            f"Overall productivity score is {score}/100 ({tier}) with a "
            f"{kpis['completion_rate_pct']}% completion rate ({kpis['completed_tasks']} of "
            f"{kpis['total_tasks'] - kpis['cancelled_tasks']} active-scope tasks completed)."
        )

        # 2. On-time delivery
        if kpis["completed_tasks"] > 0:
            avg_var = kpis["avg_days_variance"]
            timing = (
                f"{abs(avg_var):.1f} day(s) early on average"
                if avg_var < 0
                else f"{avg_var:.1f} day(s) late on average"
                if avg_var > 0
                else "right on the due date on average"
            )
            insights.append(
                f"On-time delivery stands at {kpis['on_time_rate_pct']}% "
                f"({kpis['on_time_count']} on time, {kpis['late_count']} late); "
                f"tasks finish {timing}."
            )

        # 3. Category leader & laggard
        cat_df = self.category_summary()
        if len(cat_df) >= 2:
            top_cat = cat_df.iloc[0]
            low_cat = cat_df.iloc[-1]
            insights.append(
                f"Top-performing category is '{top_cat['category']}' "
                f"({top_cat['completion_rate_pct']}% completed, {top_cat['completed']}/{top_cat['total']}), "
                f"while '{low_cat['category']}' trails at {low_cat['completion_rate_pct']}%."
            )

        # 4. Time estimation calibration
        comp_hrs = self.completed_hours_comparison()
        if not comp_hrs.empty:
            total_var = float(comp_hrs["hours_variance"].sum())
            direction = "overestimated" if total_var < 0 else "underestimated"
            insights.append(
                f"Time estimation accuracy is {kpis['estimation_accuracy_pct']}%. "
                f"Completed tasks were {direction} by {abs(total_var):.1f} total hour(s) "
                f"({kpis['completed_actual_hours']:.1f}h actual vs {kpis['completed_estimated_hours']:.1f}h estimated)."
            )

        # 5. Overdue alert
        if kpis["overdue_tasks"] > 0:
            overdue_cats = self.df[self.df["is_overdue"]]["category"].value_counts()
            top_overdue_cat = overdue_cats.index[0]
            insights.append(
                f"Action required: {kpis['overdue_tasks']} active task(s) are currently overdue "
                f"(most concentrated in '{top_overdue_cat}'). Prioritize highest urgency scores first."
            )
        else:
            insights.append("Zero active tasks are overdue — schedule buffer is healthy.")

        # 6. Consistency / peak weekday
        if kpis["longest_streak_days"] > 0:
            insights.append(
                f"Peak completion day is {kpis['peak_weekday']}. "
                f"Longest consecutive completion streak: {kpis['longest_streak_days']} day(s) "
                f"(current streak: {kpis['current_streak_days']} day(s))."
            )

        return insights

    def export_markdown_summary(self, output_path: Path | str) -> Path:
        """Write a structured Markdown productivity summary report to disk."""
        out = Path(output_path)
        kpis = self.summary_kpis()
        cat_df = self.category_summary()
        prio_df = self.priority_summary()
        week_df = self.weekly_trends()
        insights = self.generate_insights()

        lines: list[str] = [
            "# TaskPulse — Productivity Summary Report",
            "",
            f"- **Generated At:** {current_timestamp()}",
            f"- **Reference Date:** {kpis['reference_date']}",
            f"- **Dataset Span:** {kpis['date_span']}",
            "",
            "## 1. Key Performance Indicators",
            "",
            "| Metric | Value |",
            "|---|---|",
            f"| Total Tasks | {kpis['total_tasks']} |",
            f"| Completed Tasks | {kpis['completed_tasks']} |",
            f"| In Progress | {kpis['in_progress_tasks']} |",
            f"| Pending | {kpis['pending_tasks']} |",
            f"| Cancelled | {kpis['cancelled_tasks']} |",
            f"| Overdue Active Tasks | {kpis['overdue_tasks']} |",
            f"| Completion Rate (excl. Cancelled) | {kpis['completion_rate_pct']}% |",
            f"| On-Time Delivery Rate | {kpis['on_time_rate_pct']}% ({kpis['on_time_count']}/{kpis['completed_tasks']}) |",
            f"| Estimation Accuracy | {kpis['estimation_accuracy_pct']}% |",
            f"| Total Estimated Hours | {kpis['total_estimated_hours']} h |",
            f"| Total Actual Logged Hours | {kpis['total_actual_hours']} h |",
            f"| Longest / Current Streak | {kpis['longest_streak_days']} / {kpis['current_streak_days']} day(s) |",
            f"| Peak Completion Weekday | {kpis['peak_weekday']} |",
            f"| **Composite Productivity Score** | **{kpis['productivity_score']} / 100** |",
            "",
            "## 2. Automated Insights",
            "",
        ]
        for bullet in insights:
            lines.append(f"- {bullet}")

        lines.extend(["", "## 3. Category Breakdown", ""])
        if cat_df.empty:
            lines.append("_No category records available._")
        else:
            lines.append("| Category | Total | Completed | Active | Overdue | Completion % | On-Time % | Est. Hrs | Actual Hrs |")
            lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
            for _, row in cat_df.iterrows():
                lines.append(
                    f"| {row['category']} | {row['total']} | {row['completed']} | "
                    f"{row['active']} | {row['overdue']} | {row['completion_rate_pct']}% | "
                    f"{row['on_time_rate_pct']}% | {row['est_hours']} | {row['actual_hours']} |"
                )

        lines.extend(["", "## 4. Priority Breakdown", ""])
        if prio_df.empty:
            lines.append("_No priority records available._")
        else:
            lines.append("| Priority | Total | Completed | Active | Overdue | Completion % | Avg Est. Hrs |")
            lines.append("|---|---:|---:|---:|---:|---:|---:|")
            for _, row in prio_df.iterrows():
                lines.append(
                    f"| {row['priority']} | {row['total']} | {row['completed']} | "
                    f"{row['active']} | {row['overdue']} | {row['completion_rate_pct']}% | "
                    f"{row['avg_est_hours']} |"
                )

        lines.extend(["", "## 5. Weekly Trend", ""])
        if week_df.empty:
            lines.append("_No weekly trend records available._")
        else:
            lines.append("| Week Starting | Created | Completed | Cumulative Completed | Hours Completed |")
            lines.append("|---|---:|---:|---:|---:|")
            for _, row in week_df.iterrows():
                lines.append(
                    f"| {row['week_start']} | {row['created']} | {row['completed']} | "
                    f"{row['cumulative_completed']} | {row['hours_completed']} |"
                )

        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        except OSError as exc:
            raise AnalyticsError(f"Could not write summary report to '{out}': {exc}") from exc
        return out
