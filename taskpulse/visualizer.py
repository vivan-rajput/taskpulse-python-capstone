"""Matplotlib visualization suite producing clean, labelled productivity charts."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Safe headless backend for CLI, tests, and servers

import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np

from .analytics import ProductivityAnalyzer
from .config import (
    CATEGORY_COLORS,
    CHARTS_DIR,
    PALETTE,
    PRIORITY_COLORS,
    STATUS_COLORS,
)
from .exceptions import AnalyticsError


class ProductivityVisualizer:
    """Generates high-resolution (220 DPI) labelled productivity charts via Matplotlib."""

    def __init__(self, analyzer: ProductivityAnalyzer, *, dpi: int = 220) -> None:
        self.analyzer = analyzer
        self.dpi = dpi
        self._configure_style()

    @staticmethod
    def _configure_style() -> None:
        plt.rcParams.update(
            {
                "figure.facecolor": "white",
                "axes.facecolor": PALETTE["light_bg"],
                "axes.edgecolor": "#CBD5E1",
                "axes.linewidth": 0.9,
                "axes.titlesize": 12,
                "axes.titleweight": "bold",
                "axes.titlecolor": PALETTE["text"],
                "axes.labelsize": 10,
                "axes.labelcolor": PALETTE["text"],
                "xtick.color": PALETTE["muted"],
                "ytick.color": PALETTE["muted"],
                "xtick.labelsize": 9,
                "ytick.labelsize": 9,
                "grid.color": "#E2E8F0",
                "grid.linestyle": "--",
                "grid.linewidth": 0.7,
                "font.family": "DejaVu Sans",
                "legend.frameon": True,
                "legend.facecolor": "white",
                "legend.edgecolor": "#CBD5E1",
                "legend.fontsize": 8.8,
            }
        )

    def _require_data(self) -> None:
        if self.analyzer.df.empty:
            raise AnalyticsError(
                "Cannot generate charts because there are no tasks in the dataset.",
                hint="Add tasks or load sample_tasks.json first.",
            )

    def generate_all_charts(self, output_dir: Path | str = CHARTS_DIR) -> list[Path]:
        """Generate all six productivity charts and return their saved file paths."""
        self._require_data()
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        return [
            self.plot_status_and_priority_overview(out / "01_status_and_priority_overview.png"),
            self.plot_weekly_completion_trend(out / "02_completion_trend_weekly.png"),
            self.plot_category_performance(out / "03_category_performance.png"),
            self.plot_estimated_vs_actual_hours(out / "04_estimated_vs_actual_hours.png"),
            self.plot_category_priority_heatmap(out / "05_priority_completion_heatmap.png"),
            self.plot_executive_dashboard(out / "06_productivity_dashboard.png"),
        ]

    def plot_status_and_priority_overview(self, output_path: Path) -> Path:
        """Chart 1: Donut chart of task statuses + grouped priority completion bars."""
        self._require_data()
        kpis = self.analyzer.summary_kpis()
        status_df = self.analyzer.status_breakdown()
        status_nonzero = status_df[status_df["count"] > 0]
        prio_df = self.analyzer.priority_summary()

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8))
        fig.suptitle(
            "Task Distribution by Status & Priority",
            fontsize=14,
            fontweight="bold",
            color=PALETTE["navy"],
            y=0.98,
        )

        # Left panel: Donut chart
        colors = [STATUS_COLORS[s] for s in status_nonzero["status"]]
        wedges, texts, autotexts = ax1.pie(
            status_nonzero["count"],
            labels=status_nonzero["status"],
            autopct=lambda pct: f"{pct:.1f}%\n({int(round(pct * kpis['total_tasks'] / 100.0))})",
            startangle=135,
            colors=colors,
            pctdistance=0.73,
            wedgeprops={"width": 0.46, "edgecolor": "white", "linewidth": 2},
            textprops={"fontsize": 8.8, "color": PALETTE["text"]},
        )
        for auto in autotexts:
            auto.set_color("white")
            auto.set_fontweight("bold")
            auto.set_fontsize(8)
        ax1.text(
            0,
            0.05,
            f"{kpis['total_tasks']}",
            ha="center",
            va="center",
            fontsize=20,
            fontweight="bold",
            color=PALETTE["navy"],
        )
        ax1.text(
            0,
            -0.14,
            "Total Tasks",
            ha="center",
            va="center",
            fontsize=8.5,
            color=PALETTE["muted"],
        )
        ax1.set_title("Status Breakdown", pad=12)

        # Right panel: Priority Total vs Completed vs Overdue
        x = np.arange(len(prio_df))
        width = 0.27
        b1 = ax2.bar(x - width, prio_df["total"], width, label="Total", color=PALETTE["navy"])
        b2 = ax2.bar(x, prio_df["completed"], width, label="Completed", color=PALETTE["emerald"])
        b3 = ax2.bar(x + width, prio_df["overdue"], width, label="Overdue", color=PALETTE["crimson"])

        for bars in (b1, b2, b3):
            for bar in bars:
                val = int(bar.get_height())
                if val > 0:
                    ax2.text(
                        bar.get_x() + bar.get_width() / 2,
                        val + 0.2,
                        str(val),
                        ha="center",
                        va="bottom",
                        fontsize=8,
                        fontweight="bold",
                        color=PALETTE["text"],
                    )

        ax2.set_xticks(x)
        ax2.set_xticklabels(prio_df["priority"])
        ax2.set_ylabel("Number of Tasks")
        ax2.set_xlabel("Priority Level")
        ax2.set_title("Tasks by Priority Level", pad=12)
        ax2.set_ylim(0, max(int(prio_df["total"].max()), 1) + 2.5)
        ax2.grid(axis="y")
        ax2.set_axisbelow(True)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        ax2.legend(loc="upper right")

        fig.text(
            0.5,
            0.01,
            f"Reference Date: {kpis['reference_date']}  |  Span: {kpis['date_span']}  |  Source: TaskPulse",
            ha="center",
            fontsize=8,
            color=PALETTE["muted"],
        )
        fig.tight_layout(rect=[0, 0.03, 1, 0.93])
        fig.savefig(output_path, dpi=self.dpi)
        plt.close(fig)
        return output_path

    def plot_weekly_completion_trend(self, output_path: Path) -> Path:
        """Chart 2: Weekly created vs completed tasks plus cumulative completion line."""
        self._require_data()
        week_df = self.analyzer.weekly_trends()
        kpis = self.analyzer.summary_kpis()

        fig, ax1 = plt.subplots(figsize=(11, 5.0))
        x = np.arange(len(week_df))
        width = 0.36

        bars_created = ax1.bar(
            x - width / 2,
            week_df["created"],
            width,
            label="Tasks Created",
            color="#93C5FD",
            edgecolor=PALETTE["blue"],
            linewidth=0.8,
        )
        bars_done = ax1.bar(
            x + width / 2,
            week_df["completed"],
            width,
            label="Tasks Completed",
            color=PALETTE["teal"],
            edgecolor="#0F766E",
            linewidth=0.8,
        )

        for bar in list(bars_created) + list(bars_done):
            h = int(bar.get_height())
            if h > 0:
                ax1.text(
                    bar.get_x() + bar.get_width() / 2,
                    h + 0.15,
                    str(h),
                    ha="center",
                    va="bottom",
                    fontsize=8,
                    fontweight="bold",
                )

        ax1.set_xticks(x)
        ax1.set_xticklabels(week_df["week_label"], rotation=25, ha="right")
        ax1.set_xlabel("Week Starting (Monday)")
        ax1.set_ylabel("Weekly Task Count")
        max_bar = max(int(week_df[["created", "completed"]].max().max()), 1)
        ax1.set_ylim(0, max_bar + 2.5)
        ax1.grid(axis="y")
        ax1.set_axisbelow(True)
        ax1.spines["top"].set_visible(False)

        ax2 = ax1.twinx()
        line = ax2.plot(
            x,
            week_df["cumulative_completed"],
            color=PALETTE["navy"],
            marker="o",
            linewidth=2.4,
            markersize=6,
            label="Cumulative Completed",
        )
        for xi, yi in zip(x, week_df["cumulative_completed"]):
            ax2.text(
                xi,
                yi + 0.9,
                str(int(yi)),
                ha="center",
                va="bottom",
                fontsize=7.8,
                color=PALETTE["navy"],
                fontweight="bold",
            )
        ax2.set_ylabel("Cumulative Completed Tasks", color=PALETTE["navy"])
        ax2.tick_params(axis="y", labelcolor=PALETTE["navy"])
        ax2.set_ylim(0, max(int(week_df["cumulative_completed"].max()), 1) + 5)
        ax2.spines["top"].set_visible(False)

        handles1, labels1 = ax1.get_legend_handles_labels()
        handles2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper left", ncol=3)

        ax1.set_title(
            "Weekly Task Creation vs. Completion Trend (with Cumulative Output)",
            fontsize=13,
            color=PALETTE["navy"],
            pad=14,
        )
        fig.text(
            0.5,
            0.01,
            f"Longest Streak: {kpis['longest_streak_days']} day(s)  |  "
            f"Peak Weekday: {kpis['peak_weekday']}  |  On-Time Rate: {kpis['on_time_rate_pct']}%",
            ha="center",
            fontsize=8.2,
            color=PALETTE["muted"],
        )
        fig.tight_layout(rect=[0, 0.03, 1, 0.96])
        fig.savefig(output_path, dpi=self.dpi)
        plt.close(fig)
        return output_path

    def plot_category_performance(self, output_path: Path) -> Path:
        """Chart 3: Horizontal completion rate bars + weekday productivity pattern."""
        self._require_data()
        cat_df = self.analyzer.category_summary().sort_values("completion_rate_pct", ascending=True)
        wk_df = self.analyzer.weekday_completions()

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.9))
        fig.suptitle(
            "Category Completion Performance & Weekday Focus Pattern",
            fontsize=14,
            fontweight="bold",
            color=PALETTE["navy"],
            y=0.98,
        )

        # Left: Horizontal completion % by category
        colors = [CATEGORY_COLORS.get(c, PALETTE["blue"]) for c in cat_df["category"]]
        y = np.arange(len(cat_df))
        bars = ax1.barh(y, cat_df["completion_rate_pct"], color=colors, height=0.6)
        ax1.set_yticks(y)
        ax1.set_yticklabels(cat_df["category"])
        ax1.set_xlim(0, 118)
        ax1.set_xlabel("Completion Rate (%) — excl. Cancelled")
        ax1.set_title("Completion Rate by Category", pad=10)
        ax1.grid(axis="x")
        ax1.set_axisbelow(True)
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)

        for bar, (_, row) in zip(bars, cat_df.iterrows()):
            pct = row["completion_rate_pct"]
            ax1.text(
                pct + 1.8,
                bar.get_y() + bar.get_height() / 2,
                f"{pct:.1f}% ({int(row['completed'])}/{int(row['total'])})",
                va="center",
                fontsize=8.3,
                fontweight="bold",
                color=PALETTE["text"],
            )

        # Right: Weekday completion bars
        short_days = [d[:3] for d in wk_df["weekday"]]
        max_w = max(int(wk_df["completed"].max()), 1)
        wk_colors = [
            PALETTE["emerald"] if val == max_w and val > 0 else PALETTE["blue"]
            for val in wk_df["completed"]
        ]
        wbars = ax2.bar(short_days, wk_df["completed"], color=wk_colors, width=0.6)
        for bar in wbars:
            h = int(bar.get_height())
            if h > 0:
                ax2.text(
                    bar.get_x() + bar.get_width() / 2,
                    h + 0.14,
                    str(h),
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                    fontweight="bold",
                )
        ax2.set_ylabel("Completed Tasks")
        ax2.set_xlabel("Day of Week (Green = Peak Day)")
        ax2.set_title("Completed Tasks by Weekday", pad=10)
        ax2.set_ylim(0, max_w + 1.8)
        ax2.grid(axis="y")
        ax2.set_axisbelow(True)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)

        fig.tight_layout(rect=[0, 0.02, 1, 0.93])
        fig.savefig(output_path, dpi=self.dpi)
        plt.close(fig)
        return output_path

    def plot_estimated_vs_actual_hours(self, output_path: Path) -> Path:
        """Chart 4: Estimated vs Actual hours per category + scatter parity check."""
        self._require_data()
        cat_df = self.analyzer.category_summary().sort_values("est_hours", ascending=False)
        comp_df = self.analyzer.completed_hours_comparison()

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.9))
        fig.suptitle(
            "Time Effort & Estimation Accuracy Analysis",
            fontsize=14,
            fontweight="bold",
            color=PALETTE["navy"],
            y=0.98,
        )

        # Left: Grouped bars of total estimated vs actual hours per category
        x = np.arange(len(cat_df))
        width = 0.36
        b_est = ax1.bar(x - width / 2, cat_df["est_hours"], width, label="Estimated Hours", color=PALETTE["navy"])
        b_act = ax1.bar(x + width / 2, cat_df["actual_hours"], width, label="Logged Actual Hours", color=PALETTE["amber"])
        for bar in list(b_est) + list(b_act):
            val = bar.get_height()
            if val > 0:
                ax1.text(
                    bar.get_x() + bar.get_width() / 2,
                    val + 0.35,
                    f"{val:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=7.5,
                    fontweight="bold",
                )
        ax1.set_xticks(x)
        ax1.set_xticklabels(cat_df["category"], rotation=20, ha="right")
        ax1.set_ylabel("Hours")
        ax1.set_title("Total Hours by Category", pad=10)
        max_h = max(float(cat_df[["est_hours", "actual_hours"]].max().max()), 1.0)
        ax1.set_ylim(0, max_h * 1.18)
        ax1.grid(axis="y")
        ax1.set_axisbelow(True)
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)
        ax1.legend()

        # Right: Completed task scatter (Estimated vs Actual with y=x parity line)
        if not comp_df.empty:
            for prio, group in comp_df.groupby("priority"):
                ax2.scatter(
                    group["estimated_hours"],
                    group["actual_hours"],
                    s=70,
                    alpha=0.88,
                    label=prio,
                    color=PRIORITY_COLORS.get(str(prio), PALETTE["blue"]),
                    edgecolor="white",
                    linewidth=0.9,
                )
            limit = max(float(comp_df["estimated_hours"].max()), float(comp_df["actual_hours"].max())) * 1.12
            ax2.plot([0, limit], [0, limit], "--", color=PALETTE["slate"], linewidth=1.3, label="Perfect Estimate (y = x)")
            ax2.set_xlim(0, limit)
            ax2.set_ylim(0, limit)
            ax2.legend(loc="upper left", fontsize=8)
        else:
            ax2.text(0.5, 0.5, "No completed tasks with actual hours yet.", ha="center", va="center")

        ax2.set_xlabel("Estimated Hours")
        ax2.set_ylabel("Actual Hours")
        ax2.set_title("Completed Tasks: Estimated vs. Actual", pad=10)
        ax2.grid(True)
        ax2.set_axisbelow(True)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)

        fig.tight_layout(rect=[0, 0.02, 1, 0.93])
        fig.savefig(output_path, dpi=self.dpi)
        plt.close(fig)
        return output_path

    def plot_category_priority_heatmap(self, output_path: Path) -> Path:
        """Chart 5: Heatmap of task density across Categories x Priorities."""
        self._require_data()
        matrix = self.analyzer.category_priority_matrix()

        fig, ax = plt.subplots(figsize=(8.6, 5.0))
        data = matrix.values.astype(float)
        im = ax.imshow(data, cmap="YlGnBu", aspect="auto", vmin=0)

        ax.set_xticks(np.arange(len(matrix.columns)))
        ax.set_xticklabels(matrix.columns, fontsize=10, fontweight="bold")
        ax.set_yticks(np.arange(len(matrix.index)))
        ax.set_yticklabels(matrix.index, fontsize=10, fontweight="bold")
        ax.set_xlabel("Priority Level", labelpad=10)
        ax.set_ylabel("Task Category", labelpad=10)
        ax.set_title(
            "Workload Concentration Matrix (Category × Priority)",
            fontsize=13,
            color=PALETTE["navy"],
            pad=14,
        )

        threshold = data.max() * 0.55 if data.max() > 0 else 1
        for i in range(data.shape[0]):
            for j in range(data.shape[1]):
                val = int(data[i, j])
                text_color = "white" if val >= threshold else PALETTE["text"]
                ax.text(
                    j,
                    i,
                    str(val),
                    ha="center",
                    va="center",
                    fontsize=11,
                    fontweight="bold",
                    color=text_color,
                )

        # Clean cell grid borders
        ax.set_xticks(np.arange(-0.5, len(matrix.columns), 1), minor=True)
        ax.set_yticks(np.arange(-0.5, len(matrix.index), 1), minor=True)
        ax.grid(which="minor", color="white", linestyle="-", linewidth=2)
        ax.tick_params(which="minor", bottom=False, left=False)

        cbar = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.04)
        cbar.set_label("Task Count", fontsize=9.5)

        fig.tight_layout()
        fig.savefig(output_path, dpi=self.dpi)
        plt.close(fig)
        return output_path

    def plot_executive_dashboard(self, output_path: Path) -> Path:
        """Chart 6: Combined 1-page visual executive productivity dashboard."""
        self._require_data()
        kpis = self.analyzer.summary_kpis()
        status_df = self.analyzer.status_breakdown()
        status_nz = status_df[status_df["count"] > 0]
        cat_df = self.analyzer.category_summary().sort_values("completion_rate_pct", ascending=True)
        week_df = self.analyzer.weekly_trends()

        fig = plt.figure(figsize=(13.2, 7.6), facecolor="white")
        gs = gridspec.GridSpec(
            3,
            4,
            height_ratios=[0.95, 2.0, 2.0],
            hspace=0.45,
            wspace=0.30,
            left=0.06,
            right=0.96,
            top=0.88,
            bottom=0.115,
        )

        fig.text(
            0.06,
            0.94,
            "TaskPulse — Executive Productivity Dashboard",
            fontsize=17,
            fontweight="bold",
            color=PALETTE["navy"],
        )
        fig.text(
            0.06,
            0.91,
            f"Reference Date: {kpis['reference_date']}   |   Dataset Span: {kpis['date_span']}   |   Student: Vivan (CSE101 Capstone)",
            fontsize=9.5,
            color=PALETTE["muted"],
        )

        # Row 0: 4 KPI cards
        cards = [
            ("PRODUCTIVITY SCORE", f"{kpis['productivity_score']}/100", PALETTE["navy"], f"Streak: {kpis['longest_streak_days']}d best"),
            ("COMPLETION RATE", f"{kpis['completion_rate_pct']}%", PALETTE["emerald"], f"{kpis['completed_tasks']}/{kpis['total_tasks'] - kpis['cancelled_tasks']} done"),
            ("ON-TIME DELIVERY", f"{kpis['on_time_rate_pct']}%", PALETTE["blue"], f"{kpis['on_time_count']} early/on-time"),
            ("OVERDUE ACTIVE", f"{kpis['overdue_tasks']}", PALETTE["crimson"] if kpis["overdue_tasks"] else PALETTE["teal"], f"{kpis['active_tasks']} active total"),
        ]
        for idx, (label, big_val, accent, subtext) in enumerate(cards):
            ax_card = fig.add_subplot(gs[0, idx])
            ax_card.set_facecolor("#F8FAFC")
            ax_card.set_xticks([])
            ax_card.set_yticks([])
            for spine in ax_card.spines.values():
                spine.set_edgecolor("#CBD5E1")
                spine.set_linewidth(1.0)
            ax_card.axhspan(0.86, 1.0, color=accent, xmin=0, xmax=1)
            ax_card.set_xlim(0, 1)
            ax_card.set_ylim(0, 1)
            ax_card.text(0.5, 0.66, label, ha="center", va="center", fontsize=8.3, fontweight="bold", color=PALETTE["muted"])
            ax_card.text(0.5, 0.38, big_val, ha="center", va="center", fontsize=19, fontweight="bold", color=accent)
            ax_card.text(0.5, 0.14, subtext, ha="center", va="center", fontsize=8, color=PALETTE["muted"])

        # Row 1 Left (cols 0-2): Weekly trend
        ax_week = fig.add_subplot(gs[1, :3])
        x = np.arange(len(week_df))
        ax_week.bar(x - 0.18, week_df["created"], 0.34, label="Created", color="#93C5FD")
        ax_week.bar(x + 0.18, week_df["completed"], 0.34, label="Completed", color=PALETTE["teal"])
        ax_week.set_xticks(x)
        ax_week.set_xticklabels(week_df["week_label"], fontsize=8.3)
        ax_week.set_ylabel("Tasks")
        ax_week.set_title("Weekly Task Flow (Created vs. Completed)", loc="left", fontsize=11)
        ax_week.grid(axis="y")
        ax_week.set_axisbelow(True)
        ax_week.spines["top"].set_visible(False)
        ax_week.spines["right"].set_visible(False)
        ax_week.legend(loc="upper left", ncol=2, fontsize=8)

        # Row 1 Right (col 3): Status donut
        ax_donut = fig.add_subplot(gs[1, 3])
        ax_donut.pie(
            status_nz["count"],
            labels=status_nz["status"],
            colors=[STATUS_COLORS[s] for s in status_nz["status"]],
            autopct="%1.0f%%",
            startangle=130,
            pctdistance=0.72,
            wedgeprops={"width": 0.45, "edgecolor": "white", "linewidth": 1.6},
            textprops={"fontsize": 7.5},
        )
        ax_donut.set_title("Status Split", fontsize=11)

        # Row 2 Left (cols 0-1): Category completion %
        ax_cat = fig.add_subplot(gs[2, :2])
        cy = np.arange(len(cat_df))
        bars = ax_cat.barh(
            cy,
            cat_df["completion_rate_pct"],
            color=[CATEGORY_COLORS.get(c, PALETTE["blue"]) for c in cat_df["category"]],
            height=0.6,
        )
        ax_cat.set_yticks(cy)
        ax_cat.set_yticklabels(cat_df["category"], fontsize=8.8)
        ax_cat.set_xlim(0, 118)
        ax_cat.set_xlabel("Completion Rate (%)")
        ax_cat.set_title("Completion Rate by Category", loc="left", fontsize=11)
        ax_cat.grid(axis="x")
        ax_cat.set_axisbelow(True)
        ax_cat.spines["top"].set_visible(False)
        ax_cat.spines["right"].set_visible(False)
        for bar, pct in zip(bars, cat_df["completion_rate_pct"]):
            ax_cat.text(pct + 1.5, bar.get_y() + bar.get_height() / 2, f"{pct:.0f}%", va="center", fontsize=8, fontweight="bold")

        # Row 2 Right (cols 2-3): Hours Comparison
        ax_hrs = fig.add_subplot(gs[2, 2:])
        cat_hrs = self.analyzer.category_summary().sort_values("est_hours", ascending=False)
        hx = np.arange(len(cat_hrs))
        ax_hrs.bar(hx - 0.18, cat_hrs["est_hours"], 0.34, label="Estimated", color=PALETTE["navy"])
        ax_hrs.bar(hx + 0.18, cat_hrs["actual_hours"], 0.34, label="Actual Logged", color=PALETTE["amber"])
        ax_hrs.set_xticks(hx)
        ax_hrs.set_xticklabels(cat_hrs["category"], rotation=18, ha="right", fontsize=8.3)
        ax_hrs.set_ylabel("Hours")
        ax_hrs.set_title(f"Hours by Category (Accuracy: {kpis['estimation_accuracy_pct']}%)", loc="left", fontsize=11)
        ax_hrs.grid(axis="y")
        ax_hrs.set_axisbelow(True)
        ax_hrs.spines["top"].set_visible(False)
        ax_hrs.spines["right"].set_visible(False)
        ax_hrs.legend(fontsize=8)

        fig.text(
            0.5,
            0.015,
            "Score Formula: 0.45×Completion% + 0.35×On-Time% + 0.20×EstimationAccuracy% − OverduePenalty (max 15)",
            ha="center",
            fontsize=8,
            color=PALETTE["muted"],
        )
        fig.savefig(output_path, dpi=self.dpi)
        plt.close(fig)
        return output_path
