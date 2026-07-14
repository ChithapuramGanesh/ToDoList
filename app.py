import streamlit as st
import pandas as pd
from datetime import date
import logging

from database import get_db
import models
import crud
import utils
import analytics

# Set up logging for app
logger = logging.getLogger("app")

def main():
    # Initialize global state, load DB, themes, custom CSS and global search
    utils.init_page_state(page_title="Dashboard", page_icon="📊")

    st.markdown("# 📊 AI To-Do List Dashboard")
    st.markdown("Welcome to your production-ready, intelligent task organizer. Get a snapshot of your productivity below.")
    st.markdown("---")

    # Fetch tasks data
    try:
        with get_db() as db:
            # Query active tasks (non-deleted)
            active_tasks = db.query(models.Task).filter(models.Task.is_deleted == False).all()
            
            # Map database records to DataFrame
            df = utils.export_tasks_df(active_tasks)
            
            # Retrieve overdue tasks separately for highlight
            today_val = date.today()
            overdue_tasks = db.query(models.Task).filter(
                models.Task.is_deleted == False,
                models.Task.status == "Pending",
                models.Task.due_date < today_val
            ).all()

    except Exception as e:
        logger.error(f"Error loading dashboard metrics: {str(e)}")
        st.error("Failed to load dashboard data. Please try resetting the database in Settings if the issue persists.")
        return

    # Calculate metrics
    total_tasks = len(active_tasks)
    completed_tasks = len([t for t in active_tasks if t.status == "Completed"])
    pending_tasks = total_tasks - completed_tasks
    overdue_count = len(overdue_tasks)
    
    completion_percentage = 0.0
    if total_tasks > 0:
        completion_percentage = (completed_tasks / total_tasks) * 100

    # Display KPI Cards
    kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5 = st.columns(5)
    
    with kpi_col1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">🗂️ Total Tasks</div>
            <div class="kpi-value">{total_tasks}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with kpi_col2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">⏳ Pending Tasks</div>
            <div class="kpi-value">{pending_tasks}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with kpi_col3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">✅ Completed Tasks</div>
            <div class="kpi-value">{completed_tasks}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with kpi_col4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">🚨 Overdue Tasks</div>
            <div class="kpi-value">{overdue_count}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with kpi_col5:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">📈 Completion %</div>
            <div class="kpi-value">{completion_percentage:.1f}%</div>
        </div>
        """, unsafe_allow_html=True)

    # Global search action message (if query exists)
    if st.session_state.global_search:
        st.info(f"🔍 Global Search filter is active: **'{st.session_state.global_search}'**. Go to Task Manager to see filtered tasks.")

    # Highlight Overdue Tasks
    if overdue_count > 0:
        with st.expander(f"⚠️ **Attention Needed: You have {overdue_count} Overdue Task(s)!**", expanded=True):
            for t in overdue_tasks:
                due_str = t.due_date.strftime("%Y-%m-%d") if t.due_date else ""
                st.markdown(f"- **{t.title}** (Due: `{due_str}` | Priority: `{t.priority}` | Category: `{t.category}`) ")

    st.markdown("### 📈 Analytics Overview")

    if df.empty:
        st.info("💡 **Welcome to your new workspace!** Navigate to the **Task Manager** in the sidebar to create your first task and see interactive charts.")
    else:
        # Display Row 1 of charts (Priority & Category)
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            fig_prio = analytics.get_priority_distribution(df)
            st.plotly_chart(fig_prio, use_container_width=True)
            
        with col_chart2:
            fig_cat = analytics.get_category_distribution(df)
            st.plotly_chart(fig_cat, use_container_width=True)
            
        # Display Row 2 of charts (Timeline)
        st.markdown("---")
        fig_trend = analytics.get_completion_trend(df)
        st.plotly_chart(fig_trend, use_container_width=True)

if __name__ == "__main__":
    main()
