import streamlit as st
import pandas as pd
import logging

from database import get_db, SessionLocal
import models
import utils
import analytics

logger = logging.getLogger("analytics_page")

def main():
    # Initialize page style, theme and global search
    utils.init_page_state(page_title="Analytics", page_icon="📈")

    st.markdown("# 📈 Productivity Analytics & Reports")
    st.markdown("Dive deep into your completion statistics, productivity heatmaps, and category workloads to optimize your scheduling.")
    st.markdown("---")

    # DB session
    db = SessionLocal()

    try:
        # Query active tasks (both completed and pending)
        all_tasks = db.query(models.Task).filter(models.Task.is_deleted == False).all()
        df = utils.export_tasks_df(all_tasks)
    except Exception as e:
        logger.error(f"Error loading analytics: {str(e)}")
        st.error("Failed to load workspace data for analysis.")
        return

    if df.empty:
        st.info("📊 **No statistics available yet.** Create tasks and mark them complete in the **Task Manager** to view productivity dashboards.")
        return

    # Compute Statistics
    stats = analytics.get_statistics(df)

    st.markdown("### 🏆 Workspace Statistics")
    
    # Render KPI cards for stats
    col_s1, col_s2, col_s3, col_s4 = st.columns(4)
    with col_s1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">🔥 Most Productive Day</div>
            <div class="kpi-value" style="font-size: 20px !important;">{stats["most_productive_day"]}</div>
        </div>
        """, unsafe_allow_html=True)
    with col_s2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">📅 Completed This Week</div>
            <div class="kpi-value">{stats["completed_this_week"]}</div>
        </div>
        """, unsafe_allow_html=True)
    with col_s3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">🗓️ Completed This Month</div>
            <div class="kpi-value">{stats["completed_this_month"]}</div>
        </div>
        """, unsafe_allow_html=True)
    with col_s4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">⏱️ Avg Completion Time</div>
            <div class="kpi-value">{stats["avg_completion_time_str"]}</div>
        </div>
        """, unsafe_allow_html=True)

    col_s5, col_s6, col_s7 = st.columns([1.5, 1, 1.5])
    with col_s5:
        st.info(f"🏷️ **Most Common Category:** `{stats['most_common_category']}`")
    with col_s6:
        st.warning(f"🦕 **Longest Pending:** {stats['longest_pending_days']} days (`{stats['longest_pending_title'][:20] + ('...' if len(stats['longest_pending_title']) > 20 else '')}`)")
    with col_s7:
        st.error(f"⚡ **Highest Priority Pending:** `{stats['highest_priority_pending'][:35] + ('...' if len(stats['highest_priority_pending']) > 35 else '')}`")

    st.markdown("---")

    # 1. Productivity over time
    st.markdown("### 📅 Completion Productivity Trends")
    timeframe_select = st.selectbox("Productivity Interval Grouping", ["Daily", "Weekly", "Monthly"])
    fig_prod = analytics.get_productivity_by_timeframe(df, timeframe_select)
    st.plotly_chart(fig_prod, use_container_width=True)

    st.markdown("---")

    # 2. Heatmap & Distributions
    col_row1_1, col_row1_2 = st.columns([3, 2])
    with col_row1_1:
        # Completion Heatmap
        fig_heat = analytics.get_completion_heatmap(df)
        st.plotly_chart(fig_heat, use_container_width=True)
    with col_row1_2:
        # Priority Distribution
        fig_prio = analytics.get_priority_distribution(df)
        st.plotly_chart(fig_prio, use_container_width=True)

    st.markdown("---")

    # 3. Category & Completion durations
    col_row2_1, col_row2_2 = st.columns(2)
    with col_row2_1:
        # Category Workloads
        fig_cat = analytics.get_category_distribution(df)
        st.plotly_chart(fig_cat, use_container_width=True)
    with col_row2_2:
        # Average completion time by Priority
        fig_dur = analytics.get_avg_completion_time_by_priority(df)
        st.plotly_chart(fig_dur, use_container_width=True)

    st.markdown("---")

    # 4. Cumulative timeline
    st.markdown("### 📈 Cumulative Completions Timeline")
    fig_cum = analytics.get_completion_trend(df)
    st.plotly_chart(fig_cum, use_container_width=True)

if __name__ == "__main__":
    main()
