import streamlit as st
from datetime import datetime, date, timedelta
import os
import logging

from database import get_db, SessionLocal
import models
import crud
import utils
import config

logger = logging.getLogger("task_manager")

def main():
    # Initialize page style, theme and global search
    utils.init_page_state(page_title="Task Manager", page_icon="📋")

    st.markdown("# 📋 Task Manager")
    st.markdown("Create, search, filter, and modify your tasks below. Supports advanced attributes, tags, attachments, and recurring tasks.")
    st.markdown("---")

    # DB connection helper
    db = SessionLocal()

    # Create/Trash Tabs
    tab_active, tab_trash = st.tabs(["📋 Active Tasks", "🗑️ Trash Bin"])

    with tab_active:
        # Create Task Panel
        with st.expander("➕ **Create New Task**", expanded=False):
            with st.form("create_task_form", clear_on_submit=True):
                col_t1, col_t2 = st.columns([2, 1])
                with col_t1:
                    title_input = st.text_input("Task Title *", placeholder="What needs to be done?", key="new_task_title")
                with col_t2:
                    category_input = st.selectbox("Category", ["Personal", "Work", "Study", "Shopping", "Health", "Other"], index=5)

                desc_input = st.text_area("Description", placeholder="Add short task details here...", height=60)

                col_t3, col_t4, col_t5 = st.columns(3)
                with col_t3:
                    priority_input = st.selectbox("Priority", ["Low", "Medium", "High", "Critical"], index=1)
                with col_t4:
                    due_date_input = st.date_input("Due Date (Optional)", value=None, min_value=date.today())
                with col_t5:
                    recurrence_input = st.selectbox("Recurrence", ["None", "Daily", "Weekly", "Monthly"])

                col_t6, col_t7 = st.columns([2, 1])
                with col_t6:
                    tags_input = st.text_input("Tags (separated by commas)", placeholder="e.g. Python, Exam, Urgent")
                with col_t7:
                    progress_input = st.slider("Initial Progress %", min_value=0, max_value=100, value=0, step=10)

                notes_input = st.text_area("Rich Notes (Markdown supported)", placeholder="Detail steps, subtasks, or markdown lists...", height=100)
                
                attachment_input = st.file_uploader("Attach File (Max 5MB)", type=None)

                # Form Buttons
                col_btn1, col_btn2 = st.columns([1, 6])
                with col_btn1:
                    submit_task = st.form_submit_button("Add Task", use_container_width=True)
                with col_btn2:
                    clear_btn = st.form_submit_button("Clear", type="secondary")

                if submit_task:
                    if not title_input.strip():
                        st.error("⚠️ Validation Error: Task Title cannot be empty!")
                    else:
                        try:
                            # Handle attachment
                            attach_path, attach_name = None, None
                            if attachment_input is not None:
                                attach_path, attach_name = utils.save_attachment(attachment_input)

                            # Parse tags
                            tag_list = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []

                            # Create
                            crud.create_task(
                                db=db,
                                title=title_input.strip(),
                                description=desc_input.strip() if desc_input.strip() else None,
                                priority=priority_input,
                                category=category_input,
                                due_date=due_date_input,
                                tag_names=tag_list,
                                recurrence=recurrence_input,
                                notes=notes_input.strip() if notes_input.strip() else None,
                                attachment_path=attach_path,
                                attachment_name=attach_name,
                                progress=progress_input
                            )
                            st.success(f"🎉 Success: Task '{title_input}' created successfully!")
                            st.rerun()
                        except Exception as e:
                            logger.error(f"Error creating task in UI: {str(e)}")
                            st.error(f"❌ Failed to create task: {str(e)}")

        st.markdown("### 🔍 Filters & Sorting")
        
        # Filtering Controls (Horizontal Layout)
        col_f1, col_f2, col_f3, col_f4 = st.columns(4)
        with col_f1:
            status_filter = st.selectbox("Status Filter", ["All", "Pending", "Completed"])
        with col_f2:
            priority_filter = st.selectbox("Priority Filter", ["All", "Low", "Medium", "High", "Critical"])
        with col_f3:
            category_filter = st.selectbox("Category Filter", ["All", "Personal", "Work", "Study", "Shopping", "Health", "Other"])
        with col_f4:
            sort_by_filter = st.selectbox("Sort By", ["Due Date", "Priority", "Created Date", "Alphabetically"])

        col_f5, col_f6 = st.columns([2, 1])
        with col_f5:
            date_filter_type = st.selectbox("Due Date Range", ["All Time", "Today", "This Week", "Custom Range"])
        with col_f6:
            sort_order = st.radio("Sort Order", ["Ascending", "Descending"], horizontal=True)

        due_start, due_end = None, None
        if date_filter_type == "Today":
            due_start = date.today()
            due_end = date.today()
        elif date_filter_type == "This Week":
            due_start = date.today()
            due_end = due_start + timedelta(days=7)
        elif date_filter_type == "Custom Range":
            col_date1, col_date2 = st.columns(2)
            with col_date1:
                due_start = st.date_input("Start Date", value=date.today())
            with col_date2:
                due_end = st.date_input("End Date", value=date.today() + timedelta(days=30))

        # Convert dropdown filter selections to model equivalents
        db_status = None if status_filter == "All" else status_filter
        db_priority = None if priority_filter == "All" else priority_filter
        db_category = None if category_filter == "All" else category_filter
        
        db_sort_map = {
            "Due Date": "due_date",
            "Priority": "priority",
            "Created Date": "created_at",
            "Alphabetically": "title"
        }
        db_sort_by = db_sort_map[sort_by_filter]
        db_sort_desc = (sort_order == "Descending")

        # Capture Global Sidebar Search and join with local search if necessary
        search_query = st.session_state.global_search if st.session_state.global_search else None

        # Pagination parameters (Lazy loading configuration)
        ITEMS_PER_PAGE = 10
        if "page_offset" not in st.session_state:
            st.session_state.page_offset = 0

        # Query Database
        tasks, total_tasks = crud.get_tasks(
            db=db,
            status=db_status,
            category=db_category,
            priority=db_priority,
            search_query=search_query,
            due_start=due_start,
            due_end=due_end,
            is_deleted=False,
            archived=False, # standard active board doesn't show archived
            sort_by=db_sort_by,
            sort_desc=db_sort_desc,
            limit=ITEMS_PER_PAGE,
            offset=st.session_state.page_offset
        )

        st.markdown(f"**Found {total_tasks} active tasks**")

        # Edit task overlay trigger
        if "editing_task_id" not in st.session_state:
            st.session_state.editing_task_id = None

        # Display Editing Form if triggered
        if st.session_state.editing_task_id:
            task_to_edit = crud.get_task(db, st.session_state.editing_task_id)
            if task_to_edit:
                st.markdown("---")
                st.markdown(f"#### ✏️ Edit Task: *{task_to_edit.title}*")
                with st.form("edit_task_form"):
                    col_e1, col_e2 = st.columns([2, 1])
                    with col_e1:
                        edit_title = st.text_input("Title", value=task_to_edit.title)
                    with col_e2:
                        edit_cat = st.selectbox("Category", ["Personal", "Work", "Study", "Shopping", "Health", "Other"], index=["Personal", "Work", "Study", "Shopping", "Health", "Other"].index(task_to_edit.category))

                    edit_desc = st.text_area("Description", value=task_to_edit.description if task_to_edit.description else "")

                    col_e3, col_e4, col_e5 = st.columns(3)
                    with col_e3:
                        edit_prio = st.selectbox("Priority", ["Low", "Medium", "High", "Critical"], index=["Low", "Medium", "High", "Critical"].index(task_to_edit.priority))
                    with col_e4:
                        edit_due = st.date_input("Due Date", value=task_to_edit.due_date)
                    with col_e5:
                        edit_recurrence = st.selectbox("Recurrence", ["None", "Daily", "Weekly", "Monthly"], index=["None", "Daily", "Weekly", "Monthly"].index(task_to_edit.recurrence))

                    col_e6, col_e7 = st.columns([2, 1])
                    with col_e6:
                        tags_str = ", ".join([tag.name for tag in task_to_edit.tags])
                        edit_tags = st.text_input("Tags (comma separated)", value=tags_str)
                    with col_e7:
                        edit_prog = st.slider("Progress %", 0, 100, int(task_to_edit.progress), step=10)

                    edit_notes = st.text_area("Rich Notes (Markdown)", value=task_to_edit.notes if task_to_edit.notes else "")

                    col_ebtn1, col_ebtn2 = st.columns(2)
                    with col_ebtn1:
                        save_changes = st.form_submit_button("Save Changes")
                    with col_ebtn2:
                        cancel_edit = st.form_submit_button("Cancel")

                    if save_changes:
                        if not edit_title.strip():
                            st.error("Title cannot be empty!")
                        else:
                            update_fields = {
                                "title": edit_title.strip(),
                                "description": edit_desc.strip() if edit_desc.strip() else None,
                                "priority": edit_prio,
                                "category": edit_cat,
                                "due_date": edit_due,
                                "recurrence": edit_recurrence,
                                "progress": edit_prog,
                                "notes": edit_notes.strip() if edit_notes.strip() else None
                            }
                            # Auto status completion trigger is handled in crud.py
                            tag_list = [t.strip() for t in edit_tags.split(",") if t.strip()] if edit_tags else []
                            
                            crud.update_task(db, task_to_edit.id, update_fields, tag_list)
                            st.success("Task updated successfully!")
                            st.session_state.editing_task_id = None
                            st.rerun()

                    if cancel_edit:
                        st.session_state.editing_task_id = None
                        st.rerun()
                st.markdown("---")

        # Render Tasks List
        if not tasks:
            st.info("No active tasks found matching the criteria.")
        else:
            # Table Header Simulation
            st.markdown(
                """
                <div style="font-weight: bold; padding: 10px; border-bottom: 2px solid #666; margin-bottom: 10px;">
                    <div style="display: flex; justify-content: space-between;">
                        <span style="flex: 0.5;">Status</span>
                        <span style="flex: 2;">Title</span>
                        <span style="flex: 1;">Category</span>
                        <span style="flex: 1;">Priority</span>
                        <span style="flex: 1;">Due Date</span>
                        <span style="flex: 1;">Progress</span>
                        <span style="flex: 2; text-align: right;">Actions</span>
                    </div>
                </div>
                """, 
                unsafe_allow_html=True
            )

            # Task list mapping
            for task in tasks:
                # Format Priority Color Badge
                prio_col = config.PRIORITY_COLORS.get(task.priority, "#FFF")
                cat_col = config.CATEGORY_COLORS.get(task.category, "#FFF")
                
                # Checkbox status toggle
                is_completed = (task.status == "Completed")
                
                # Container layout for item
                with st.container():
                    col_chk, col_title, col_cat, col_prio, col_due, col_prog, col_actions = st.columns([0.5, 2, 1, 1, 1, 1, 2])
                    
                    with col_chk:
                        # Complete toggle checkbox
                        completed_toggle = st.checkbox("", value=is_completed, key=f"chk_{task.id}")
                        if completed_toggle != is_completed:
                            # Update DB
                            new_status = "Completed" if completed_toggle else "Pending"
                            crud.update_task(db, task.id, {"status": new_status, "progress": 100 if completed_toggle else 0})
                            st.success(f"Task status updated to {new_status}!")
                            st.rerun()

                    with col_title:
                        # Star favorite representation
                        fav_star = "⭐ " if task.favorite else ""
                        task_name_disp = f"~~{task.title}~~" if is_completed else task.title
                        st.markdown(f"**{fav_star}{task_name_disp}**")

                    with col_cat:
                        st.markdown(f"<span style='background-color: {cat_col}; color: white; padding: 3px 8px; border-radius: 4px; font-size: 11px;'>{task.category}</span>", unsafe_allow_html=True)

                    with col_prio:
                        st.markdown(f"<span style='background-color: {prio_col}; color: white; padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: bold;'>{task.priority}</span>", unsafe_allow_html=True)

                    with col_due:
                        if task.due_date:
                            # Highlight Overdue in Red
                            is_overdue = (task.due_date < date.today() and task.status == "Pending")
                            due_color = "red" if is_overdue else ("orange" if task.due_date == date.today() else "inherit")
                            due_weight = "bold" if (is_overdue or task.due_date == date.today()) else "normal"
                            st.markdown(f"<span style='color: {due_color}; font-weight: {due_weight};'>{task.due_date.strftime('%Y-%m-%d')}</span>", unsafe_allow_html=True)
                        else:
                            st.text("No Date")

                    with col_prog:
                        st.text(f"{task.progress}%")

                    with col_actions:
                        # Inline Quick Actions
                        action_cols = st.columns(5)
                        
                        with action_cols[0]:
                            # Edit Button
                            if st.button("✏️", key=f"edit_btn_{task.id}", help="Edit Task"):
                                st.session_state.editing_task_id = task.id
                                st.rerun()
                                
                        with action_cols[1]:
                            # Favorite Button
                            fav_icon = "⭐" if task.favorite else "☆"
                            if st.button(fav_icon, key=f"fav_btn_{task.id}", help="Toggle Favorite"):
                                crud.toggle_favorite(db, task.id)
                                st.rerun()

                        with action_cols[2]:
                            # Archive Button
                            if st.button("📦", key=f"arch_btn_{task.id}", help="Move to Archive"):
                                crud.toggle_archive(db, task.id)
                                st.success("Task archived!")
                                st.rerun()

                        with action_cols[3]:
                            # Soft Delete / Move to Trash
                            if st.button("🗑️", key=f"del_btn_{task.id}", help="Move to Trash"):
                                crud.delete_task(db, task.id, soft=True)
                                st.warning("Task moved to Trash Bin.")
                                st.rerun()

                        with action_cols[4]:
                            # Expand Details toggle indicator
                            details_shown = st.toggle("🔍", key=f"det_btn_{task.id}", help="View Details")

                    # Expand Details Box below task row
                    if details_shown:
                        st.markdown(
                            f"""
                            <div style="background-color: rgba(33,150,243,0.05); padding: 15px; border-radius: 8px; border-left: 4px solid #2196F3; margin: 10px 0 20px 0;">
                                <strong>Description:</strong> {task.description if task.description else 'No Description'} <br>
                                <strong>Recurrence:</strong> {task.recurrence} | 
                                <strong>Created At:</strong> {task.created_at.strftime('%Y-%m-%d %H:%M:%S')} | 
                                <strong>Tags:</strong> {', '.join([t.name for t in task.tags]) if task.tags else 'None'}
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
                        if task.notes:
                            st.markdown("**Rich Notes (Markdown):**")
                            st.info(task.notes)
                            
                        if task.attachment_name:
                            st.markdown(f"📁 **Attachment:** `{task.attachment_name}`")
                            # Create a download button for local file
                            if os.path.exists(str(task.attachment_path)):
                                with open(str(task.attachment_path), "rb") as file_bytes:
                                    st.download_button(
                                        label="Download Attached File",
                                        data=file_bytes.read(),
                                        file_name=task.attachment_name,
                                        key=f"dl_{task.id}"
                                    )
                            else:
                                st.error("Attached file not found on local drive.")

                    st.markdown("<hr style='margin: 4px 0; opacity: 0.2;' />", unsafe_allow_html=True)

            # Lazy Pagination controls
            st.markdown("---")
            col_page1, col_page2, col_page3 = st.columns([1, 2, 1])
            with col_page1:
                if st.button("⬅️ Previous Page", disabled=(st.session_state.page_offset == 0)):
                    st.session_state.page_offset = max(0, st.session_state.page_offset - ITEMS_PER_PAGE)
                    st.rerun()
            with col_page2:
                current_page = (st.session_state.page_offset // ITEMS_PER_PAGE) + 1
                max_page = max(1, (total_tasks + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
                st.markdown(f"<div style='text-align: center;'>Page <b>{current_page}</b> of <b>{max_page}</b></div>", unsafe_allow_html=True)
            with col_page3:
                if st.button("Next Page ➡️", disabled=(st.session_state.page_offset + ITEMS_PER_PAGE >= total_tasks)):
                    st.session_state.page_offset += ITEMS_PER_PAGE
                    st.rerun()

    # ----------------------------------------------------
    # TAB: TRASH BIN
    # ----------------------------------------------------
    with tab_trash:
        # Load deleted tasks
        deleted_tasks, total_deleted = crud.get_tasks(db=db, is_deleted=True, archived=None, limit=100)
        
        st.markdown("### 🗑️ Trash Bin")
        st.markdown("These tasks are soft-deleted and will not show up on your dashboard. You can restore them or permanently delete them.")
        
        if total_deleted > 0:
            col_trash_ctrl1, col_trash_ctrl2 = st.columns([4, 1])
            with col_trash_ctrl2:
                # Empty Trash Button
                if st.button("💥 Empty Trash Bin", type="primary", use_container_width=True, help="Permanently delete all trash tasks"):
                    count = crud.empty_trash(db)
                    st.success(f"Permanently deleted {count} tasks from trash.")
                    st.rerun()
            
            # Display Trash List
            st.markdown(
                """
                <div style="font-weight: bold; padding: 10px; border-bottom: 2px solid #ff4b4b; margin-bottom: 10px;">
                    <div style="display: flex; justify-content: space-between;">
                        <span style="flex: 2;">Title</span>
                        <span style="flex: 1;">Category</span>
                        <span style="flex: 1.5;">Deleted Date</span>
                        <span style="flex: 1.5; text-align: right;">Actions</span>
                    </div>
                </div>
                """, 
                unsafe_allow_html=True
            )

            for t in deleted_tasks:
                del_str = t.deleted_at.strftime("%Y-%m-%d %H:%M") if t.deleted_at else "N/A"
                with st.container():
                    col_t_title, col_t_cat, col_t_del, col_t_actions = st.columns([2, 1, 1.5, 1.5])
                    
                    with col_t_title:
                        st.markdown(f"**{t.title}**")
                    with col_t_cat:
                        st.text(t.category)
                    with col_t_del:
                        st.text(del_str)
                    with col_t_actions:
                        col_act1, col_act2 = st.columns(2)
                        with col_act1:
                            # Restore Task Action
                            if st.button("🔄 Restore", key=f"rest_{t.id}", help="Restore Task to Active Board"):
                                crud.restore_task(db, t.id)
                                st.success("Task restored!")
                                st.rerun()
                        with col_act2:
                            # Permanent Delete Action
                            if st.button("❌ Perm", key=f"perm_{t.id}", help="Permanently delete from database"):
                                crud.delete_task(db, t.id, soft=False)
                                st.warning("Task permanently removed.")
                                st.rerun()
                                
                    st.markdown("<hr style='margin: 4px 0; opacity: 0.1;' />", unsafe_allow_html=True)
        else:
            st.info("🗑️ Trash is empty! Good job keeping the workspace clean.")

if __name__ == "__main__":
    main()
