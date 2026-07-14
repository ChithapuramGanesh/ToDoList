import logging
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from config import PRIORITY_COLORS, CATEGORY_COLORS

logger = logging.getLogger("analytics")

def get_statistics(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Computes key performance indicators (KPIs) and productivity stats.
    """
    stats = {
        "most_productive_day": "N/A",
        "completed_this_week": 0,
        "completed_this_month": 0,
        "longest_pending_title": "N/A",
        "longest_pending_days": 0,
        "avg_completion_time_str": "N/A",
        "most_common_category": "N/A",
        "highest_priority_pending": "N/A"
    }

    if df.empty:
        return stats

    # Helper dates
    now = datetime.now()
    start_of_week = now - timedelta(days=now.weekday())
    start_of_week = start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)
    start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # Convert date/time columns
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"])
    if "completed_at" in df.columns:
        df["completed_at"] = pd.to_datetime(df["completed_at"])

    # Completed tasks subset
    completed_df = df[df["status"] == "Completed"]
    pending_df = df[(df["status"] == "Pending") & (df["is_deleted"] == False)]

    # Most common category
    if "category" in df.columns and not df.empty:
        active_cats = df[df["is_deleted"] == False]["category"]
        if not active_cats.empty:
            stats["most_common_category"] = active_cats.mode().iloc[0]

    # Completed calculations
    if not completed_df.empty:
        # Tasks completed this week/month
        stats["completed_this_week"] = len(completed_df[completed_df["completed_at"] >= start_of_week])
        stats["completed_this_month"] = len(completed_df[completed_df["completed_at"] >= start_of_month])

        # Most productive day of week
        completed_df["day_of_week"] = completed_df["completed_at"].dt.day_name()
        stats["most_productive_day"] = completed_df["day_of_week"].mode().iloc[0]

        # Average completion time
        time_diffs = (completed_df["completed_at"] - completed_df["created_at"]).dt.total_seconds()
        avg_seconds = time_diffs.mean()
        if not pd.isna(avg_seconds):
            days = int(avg_seconds // 86400)
            hours = int((avg_seconds % 86400) // 3600)
            minutes = int((avg_seconds % 3600) // 60)
            if days > 0:
                stats["avg_completion_time_str"] = f"{days}d {hours}h"
            elif hours > 0:
                stats["avg_completion_time_str"] = f"{hours}h {minutes}m"
            else:
                stats["avg_completion_time_str"] = f"{minutes}m"

    # Pending calculations
    if not pending_df.empty:
        # Longest pending task
        pending_df["pending_duration"] = (now - pending_df["created_at"]).dt.total_seconds()
        longest_task = pending_df.sort_values(by="pending_duration", ascending=False).iloc[0]
        stats["longest_pending_title"] = longest_task["title"]
        stats["longest_pending_days"] = round(longest_task["pending_duration"] / 86400, 1)

        # Highest priority pending task
        priority_map = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
        pending_df["prio_val"] = pending_df["priority"].map(priority_map)
        highest_prio_df = pending_df.sort_values(by="prio_val", ascending=True)
        if not highest_prio_df.empty:
            stats["highest_priority_pending"] = f"{highest_prio_df.iloc[0]['priority']}: {highest_prio_df.iloc[0]['title']}"

    return stats

def get_priority_distribution(df: pd.DataFrame) -> go.Figure:
    """Pie chart of task priority distribution."""
    if df.empty:
        return px.pie(title="No Task Data Available")
    
    # Filter deleted
    active_df = df[df["is_deleted"] == False]
    if active_df.empty:
        return px.pie(title="No Active Tasks")

    counts = active_df["priority"].value_counts().reset_index()
    counts.columns = ["Priority", "Count"]
    
    # Sort order
    priority_order = ["Critical", "High", "Medium", "Low"]
    counts["Priority"] = pd.Categorical(counts["Priority"], categories=priority_order, ordered=True)
    counts = counts.sort_values("Priority")

    fig = px.pie(
        counts,
        names="Priority",
        values="Count",
        color="Priority",
        color_discrete_map=PRIORITY_COLORS,
        hole=0.4,
        title="Priority Distribution"
    )
    fig.update_traces(textposition='inside', textinfo='percent+label')
    fig.update_layout(showlegend=True, margin=dict(t=40, b=20, l=20, r=20))
    return fig

def get_category_distribution(df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of task categories."""
    if df.empty:
        return px.bar(title="No Task Data Available")
    
    active_df = df[df["is_deleted"] == False]
    if active_df.empty:
        return px.bar(title="No Active Tasks")

    counts = active_df["category"].value_counts().reset_index()
    counts.columns = ["Category", "Count"]

    fig = px.bar(
        counts,
        x="Count",
        y="Category",
        orientation="h",
        color="Category",
        color_discrete_map=CATEGORY_COLORS,
        title="Tasks by Category"
    )
    fig.update_layout(showlegend=False, margin=dict(t=40, b=20, l=20, r=20), yaxis={'categoryorder':'total ascending'})
    return fig

def get_completion_trend(df: pd.DataFrame) -> go.Figure:
    """Line chart showing cumulative task completions over time."""
    if df.empty:
        return px.line(title="No Task Data Available")
        
    completed_df = df[(df["status"] == "Completed") & (df["completed_at"].notna())].copy()
    if completed_df.empty:
        fig = go.Figure()
        fig.update_layout(title="Completion Trend (No completions yet)")
        return fig
    
    completed_df["completed_date"] = pd.to_datetime(completed_df["completed_at"]).dt.date
    daily_completions = completed_df.groupby("completed_date").size().reset_index(name="count")
    daily_completions = daily_completions.sort_values("completed_date")
    daily_completions["cumulative"] = daily_completions["count"].cumsum()

    fig = px.line(
        daily_completions,
        x="completed_date",
        y="cumulative",
        markers=True,
        title="Cumulative Tasks Completed Over Time"
    )
    fig.update_traces(line_color="#2196F3", line_width=3)
    fig.update_layout(xaxis_title="Date", yaxis_title="Completed Tasks", margin=dict(t=40, b=20, l=20, r=20))
    return fig

def get_productivity_by_timeframe(df: pd.DataFrame, timeframe: str = "Daily") -> go.Figure:
    """Bar chart of completions grouped by Daily, Weekly, or Monthly."""
    if df.empty:
        return px.bar(title="No Task Data Available")

    completed_df = df[(df["status"] == "Completed") & (df["completed_at"].notna())].copy()
    if completed_df.empty:
        return px.bar(title=f"Completions {timeframe} (No completions yet)")

    completed_df["completed_at"] = pd.to_datetime(completed_df["completed_at"])

    if timeframe == "Daily":
        completed_df["period"] = completed_df["completed_at"].dt.date
        title = "Daily Tasks Completed"
    elif timeframe == "Weekly":
        completed_df["period"] = completed_df["completed_at"].dt.to_period("W").apply(lambda r: r.start_time.date())
        title = "Weekly Tasks Completed"
    else: # Monthly
        completed_df["period"] = completed_df["completed_at"].dt.to_period("M").apply(lambda r: r.start_time.strftime("%B %Y"))
        title = "Monthly Tasks Completed"

    grouped = completed_df.groupby("period").size().reset_index(name="Count")
    grouped.columns = ["Period", "Count"]
    
    # Sort Period column appropriately
    if timeframe == "Monthly":
        grouped["date_sort"] = pd.to_datetime(grouped["Period"], format="%B %Y")
        grouped = grouped.sort_values("date_sort").drop(columns=["date_sort"])
    else:
        grouped = grouped.sort_values("Period")

    fig = px.bar(
        grouped,
        x="Period",
        y="Count",
        title=title
    )
    fig.update_traces(marker_color="#4CAF50")
    fig.update_layout(xaxis_type='category', yaxis_title="Tasks Completed", margin=dict(t=40, b=20, l=20, r=20))
    return fig

def get_avg_completion_time_by_priority(df: pd.DataFrame) -> go.Figure:
    """Bar chart showing average completion time (in hours) per priority class."""
    if df.empty:
        return px.bar(title="No Task Data Available")

    completed_df = df[(df["status"] == "Completed") & (df["completed_at"].notna())].copy()
    if completed_df.empty:
        return px.bar(title="Average Completion Time (No completions yet)")

    completed_df["created_at"] = pd.to_datetime(completed_df["created_at"])
    completed_df["completed_at"] = pd.to_datetime(completed_df["completed_at"])
    completed_df["duration_hours"] = (completed_df["completed_at"] - completed_df["created_at"]).dt.total_seconds() / 3600

    avg_times = completed_df.groupby("priority")["duration_hours"].mean().reset_index()
    avg_times.columns = ["Priority", "Avg Hours"]
    
    priority_order = ["Critical", "High", "Medium", "Low"]
    avg_times["Priority"] = pd.Categorical(avg_times["Priority"], categories=priority_order, ordered=True)
    avg_times = avg_times.sort_values("Priority")

    fig = px.bar(
        avg_times,
        x="Priority",
        y="Avg Hours",
        color="Priority",
        color_discrete_map=PRIORITY_COLORS,
        title="Average Completion Time (Hours) by Priority"
    )
    fig.update_layout(showlegend=False, yaxis_title="Hours", margin=dict(t=40, b=20, l=20, r=20))
    return fig

def get_completion_heatmap(df: pd.DataFrame) -> go.Figure:
    """Heatmap showing tasks completed by Day of Week vs. Hour of Day."""
    if df.empty:
        return go.Figure(layout=dict(title="Completion Heatmap (No Data)"))

    completed_df = df[(df["status"] == "Completed") & (df["completed_at"].notna())].copy()
    if completed_df.empty:
        return go.Figure(layout=dict(title="Completion Heatmap (No completions yet)"))

    completed_df["completed_at"] = pd.to_datetime(completed_df["completed_at"])
    completed_df["hour"] = completed_df["completed_at"].dt.hour
    completed_df["day"] = completed_df["completed_at"].dt.day_name()

    days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    hours_order = list(range(24))

    # Pivot table count
    pivot = completed_df.groupby(["day", "hour"]).size().reset_index(name="count")
    
    # Fill in zeros for missing cells
    full_idx = pd.MultiIndex.from_product([days_order, hours_order], names=["day", "hour"])
    pivot = pivot.set_index(["day", "hour"]).reindex(full_idx, fill_value=0).reset_index()
    
    pivot_matrix = pivot.pivot(index="day", columns="hour", values="count").loc[days_order]

    # Convert column labels to friendly formats (e.g. 12 AM, 1 PM)
    def hr_fmt(h):
        if h == 0: return "12 AM"
        if h == 12: return "12 PM"
        return f"{h} AM" if h < 12 else f"{h-12} PM"

    fig = go.Figure(data=go.Heatmap(
        z=pivot_matrix.values,
        x=[hr_fmt(h) for h in pivot_matrix.columns],
        y=pivot_matrix.index,
        colorscale="Viridis",
        hoverongaps=False
    ))
    
    fig.update_layout(
        title="Productivity Heatmap (Completions by Hour & Day)",
        xaxis_title="Hour of Day",
        yaxis_title="Day of Week",
        margin=dict(t=40, b=20, l=20, r=20)
    )
    return fig
