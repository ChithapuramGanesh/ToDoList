import streamlit as st
from datetime import datetime, date, timedelta
import pandas as pd
import json
import logging

from database import get_db, SessionLocal
import crud
import utils

logger = logging.getLogger("history")

def main():
    # Initialize page style, theme and global search
    utils.init_page_state(page_title="History", page_icon="📜")

    st.markdown("# 📜 Action History & Audit Log")
    st.markdown("Track and audit all changes, completions, creations, and deletions performed across the workspace.")
    st.markdown("---")

    # DB connection
    db = SessionLocal()

    # Filter Section
    st.markdown("### 🔍 Filter History")
    col_h1, col_h2, col_h3 = st.columns(3)
    
    with col_h1:
        action_filter = st.selectbox(
            "Action Type",
            [
                "All", "Task Created", "Task Updated", "Task Deleted", 
                "Task Completed", "Task Archived", "Task Restored", 
                "Task Favorite Added", "Task Favorite Removed", 
                "Trash Emptied", "Recurring Task Spawned"
            ]
        )
    with col_h2:
        date_range_type = st.selectbox(
            "Timeframe",
            ["All Time", "Today", "Yesterday", "Last 7 Days", "Custom Range"]
        )
    with col_h3:
        sort_order = st.radio("Sort Time", ["Newest First", "Oldest First"], horizontal=True)

    # Date calculations
    start_dt, end_dt = None, None
    if date_range_type == "Today":
        start_dt = datetime.combine(date.today(), datetime.min.time())
        end_dt = datetime.combine(date.today(), datetime.max.time())
    elif date_range_type == "Yesterday":
        yesterday = date.today() - timedelta(days=1)
        start_dt = datetime.combine(yesterday, datetime.min.time())
        end_dt = datetime.combine(yesterday, datetime.max.time())
    elif date_range_type == "Last 7 Days":
        start_dt = datetime.combine(date.today() - timedelta(days=7), datetime.min.time())
        end_dt = datetime.now()
    elif date_range_type == "Custom Range":
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            start_date = st.date_input("Start Date", value=date.today() - timedelta(days=30))
            start_dt = datetime.combine(start_date, datetime.min.time())
        with col_c2:
            end_date = st.date_input("End Date", value=date.today())
            end_dt = datetime.combine(end_date, datetime.max.time())

    # Map filter selections
    db_action = None if action_filter == "All" else action_filter
    db_sort_desc = (sort_order == "Newest First")
    
    # Text Search (Integrate with global sidebar search)
    local_search = st.text_input("🔍 Search History Logs", placeholder="Search by task name, action name, or edit details...")
    search_query = local_search if local_search else (st.session_state.global_search if st.session_state.global_search else None)

    # Pagination setup for logs (to avoid loading massive data)
    ITEMS_PER_PAGE = 25
    if "hist_page_offset" not in st.session_state:
        st.session_state.hist_page_offset = 0

    # Fetch History
    logs, total_logs = crud.get_action_logs(
        db=db,
        action_filter=db_action,
        search_query=search_query,
        start_date=start_dt,
        end_date=end_dt,
        sort_desc=db_sort_desc,
        limit=ITEMS_PER_PAGE,
        offset=st.session_state.hist_page_offset
    )

    st.markdown(f"**Found {total_logs} logged actions**")

    # Export Section
    if total_logs > 0:
        # Fetch *all* filtered history logs (without pagination limits) for exporting
        all_export_logs, _ = crud.get_action_logs(
            db=db,
            action_filter=db_action,
            search_query=search_query,
            start_date=start_dt,
            end_date=end_dt,
            sort_desc=db_sort_desc,
            limit=100000, # Large limit to export all matching logs
            offset=0
        )
        
        # Build Export DataFrame
        log_dicts = [l.to_dict() for l in all_export_logs]
        export_df = pd.DataFrame(log_dicts)
        
        # Convert timestamp to string for serialization comfort
        if "timestamp" in export_df.columns:
            export_df["timestamp"] = export_df["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")

        st.markdown("#### 📥 Export Audit Log")
        col_e1, col_e2, col_e3 = st.columns(3)
        
        with col_e1:
            csv_data = export_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download CSV",
                data=csv_data,
                file_name=f"todo_history_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True
            )
        with col_e2:
            # Excel export (requires openpyxl)
            try:
                import io
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                    export_df.to_excel(writer, index=False, sheet_name="ActionLogs")
                excel_data = buffer.getvalue()
                st.download_button(
                    label="📥 Download Excel",
                    data=excel_data,
                    file_name=f"todo_history_{datetime.now().strftime('%Y%m%d')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
            except Exception as e:
                st.error("Excel exporter unavailable (check openpyxl configuration).")

        with col_e3:
            json_str = export_df.to_json(orient="records", indent=4)
            st.download_button(
                label="📥 Download JSON",
                data=json_str,
                file_name=f"todo_history_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json",
                use_container_width=True
            )
        
        st.markdown("---")

        # Display history in a clean, visual format
        st.markdown(
            """
            <div style="font-weight: bold; padding: 10px; border-bottom: 2px solid #2196F3; margin-bottom: 10px;">
                <div style="display: flex; justify-content: space-between;">
                    <span style="flex: 1.2;">Timestamp</span>
                    <span style="flex: 1.2;">Action</span>
                    <span style="flex: 1.8;">Task Title</span>
                    <span style="flex: 3.8;">Details</span>
                </div>
            </div>
            """, 
            unsafe_allow_html=True
        )

        for log in logs:
            time_str = log.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            task_title = log.task_name if log.task_name else "N/A"
            details = log.details if log.details else ""
            
            st.markdown(
                f"""
                <div style="padding: 10px; border-bottom: 1px solid rgba(255,255,255,0.05);">
                    <div style="display: flex; justify-content: space-between; align-items: top;">
                        <span style="flex: 1.2; font-size: 13px;">{time_str}</span>
                        <span style="flex: 1.2; font-size: 13px; font-weight: 500;">{log.action}</span>
                        <span style="flex: 1.8; font-size: 13px; font-weight: bold;">{task_title}</span>
                        <span style="flex: 3.8; font-size: 13px; color: var(--text-muted);">{details}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        # Pagination controls
        st.markdown("---")
        col_hp1, col_hp2, col_hp3 = st.columns([1, 2, 1])
        with col_hp1:
            if st.button("⬅️ Previous", disabled=(st.session_state.hist_page_offset == 0), key="hist_prev"):
                st.session_state.hist_page_offset = max(0, st.session_state.hist_page_offset - ITEMS_PER_PAGE)
                st.rerun()
        with col_hp2:
            curr_h_page = (st.session_state.hist_page_offset // ITEMS_PER_PAGE) + 1
            max_h_page = max(1, (total_logs + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
            st.markdown(f"<div style='text-align: center;'>Page <b>{curr_h_page}</b> of <b>{max_h_page}</b></div>", unsafe_allow_html=True)
        with col_hp3:
            if st.button("Next ➡️", disabled=(st.session_state.hist_page_offset + ITEMS_PER_PAGE >= total_logs), key="hist_next"):
                st.session_state.hist_page_offset += ITEMS_PER_PAGE
                st.rerun()
    else:
        st.info("No action history logs found matching the filters.")

if __name__ == "__main__":
    main()
