import os
import json
import shutil
import logging
from datetime import datetime, date
from typing import List, Dict, Any, Tuple, Optional
import pandas as pd
from sqlalchemy.orm import Session
import crud
import models
from database import engine, Base, SessionLocal
from config import DB_PATH, BACKUP_DIR, UPLOAD_DIR, PRIORITIES, CATEGORIES

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

logger = logging.getLogger("utils")

# ----------------------------------------------------
# 1. FILE ATTACHMENTS HELPERS
# ----------------------------------------------------
def save_attachment(uploaded_file) -> Tuple[Optional[str], Optional[str]]:
    """
    Saves an uploaded file to the uploads directory.
    Validates file size (max 5MB).
    Returns (saved_path, original_filename).
    """
    if uploaded_file is None:
        return None, None
    
    # 5MB limit
    MAX_FILE_SIZE = 5 * 1024 * 1024
    if uploaded_file.size > MAX_FILE_SIZE:
        raise ValueError("Attachment size exceeds the 5MB limit.")

    try:
        # Secure filename by prefixing timestamp and removing spaces
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        safe_name = f"{timestamp}_{uploaded_file.name.replace(' ', '_')}"
        save_path = os.path.join(UPLOAD_DIR, safe_name)
        
        with open(save_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
            
        logger.info(f"File attachment saved: {save_path}")
        return save_path, uploaded_file.name
    except Exception as e:
        logger.error(f"Error saving file attachment: {str(e)}")
        raise e

# ----------------------------------------------------
# 2. DATABASE BACKUP, RESTORE & RESET
# ----------------------------------------------------
def backup_database() -> str:
    """
    Copies current database file to the backup directory.
    Returns path of the backup.
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError("Active database file not found for backup.")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = f"todo_backup_{timestamp}.db"
    backup_path = os.path.join(BACKUP_DIR, backup_file)
    
    try:
        shutil.copy2(DB_PATH, backup_path)
        logger.info(f"Database backup created: {backup_path}")
        return backup_path
    except Exception as e:
        logger.error(f"Database backup failed: {str(e)}")
        raise e

def restore_database(backup_path: str) -> bool:
    """
    Restores database from a given backup file.
    """
    if not os.path.exists(backup_path):
        raise FileNotFoundError(f"Backup file not found at: {backup_path}")
    
    try:
        # Dispose engine connections to release locks on SQLite
        engine.dispose()
        
        # Overwrite todo.db
        shutil.copy2(backup_path, DB_PATH)
        logger.info(f"Database restored successfully from: {backup_path}")
        return True
    except Exception as e:
        logger.error(f"Database restoration failed: {str(e)}")
        raise e

def reset_database() -> bool:
    """
    Drops all tables, recreates schema, and initializes database.
    """
    try:
        engine.dispose()
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        logger.info("Database reset: All tables dropped and schema recreated.")
        return True
    except Exception as e:
        logger.error(f"Database reset failed: {str(e)}")
        raise e

# ----------------------------------------------------
# 3. EXPORT FUNCTIONS
# ----------------------------------------------------
def export_tasks_df(tasks: List[models.Task]) -> pd.DataFrame:
    """Converts a list of Task objects into a clean Pandas DataFrame."""
    data = []
    for t in tasks:
        d = t.to_dict()
        # Convert list of tags to comma separated string for tabular data
        d["tags"] = ", ".join(d["tags"])
        data.append(d)
    return pd.DataFrame(data)

def export_to_pdf(tasks: List[models.Task], output_pdf_path: str):
    """
    Generates a beautifully styled PDF task report.
    """
    try:
        doc = SimpleDocTemplate(
            output_pdf_path,
            pagesize=letter,
            rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30
        )
        
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            name="TitleStyle",
            parent=styles["Heading1"],
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#2196F3"),
            alignment=1, # Center
            spaceAfter=15
        )
        
        subtitle_style = ParagraphStyle(
            name="SubtitleStyle",
            parent=styles["Normal"],
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#757575"),
            alignment=1,
            spaceAfter=25
        )
        
        cell_style = ParagraphStyle(
            name="CellStyle",
            parent=styles["Normal"],
            fontSize=9,
            leading=11
        )

        elements = []
        
        # Add Header info
        elements.append(Paragraph("AI To-Do List Application - Tasks Report", title_style))
        elements.append(Paragraph(f"Report Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Total Tasks: {len(tasks)}", subtitle_style))
        elements.append(Spacer(1, 10))

        # Table data
        # Headers
        table_data = [["Title", "Category", "Priority", "Due Date", "Status", "Progress", "Tags"]]
        
        for task in tasks:
            due_str = task.due_date.strftime("%Y-%m-%d") if task.due_date else "N/A"
            tag_str = ", ".join([tag.name for tag in task.tags])
            
            row = [
                Paragraph(task.title[:30] + ("..." if len(task.title) > 30 else ""), cell_style),
                Paragraph(task.category, cell_style),
                Paragraph(task.priority, cell_style),
                Paragraph(due_str, cell_style),
                Paragraph(task.status, cell_style),
                Paragraph(f"{task.progress}%", cell_style),
                Paragraph(tag_str[:20] + ("..." if len(tag_str) > 20 else ""), cell_style)
            ]
            table_data.append(row)

        # Style table
        col_widths = [130, 60, 55, 60, 55, 55, 115] # Total width = 530
        task_table = Table(table_data, colWidths=col_widths, repeatRows=1)
        
        task_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2196F3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor("#F5F5F5"), colors.white]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E0E0E0")),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
        ]))
        
        elements.append(task_table)
        doc.build(elements)
        logger.info(f"PDF Report exported successfully: {output_pdf_path}")
    except Exception as e:
        logger.error(f"Error exporting PDF: {str(e)}")
        raise e

# ----------------------------------------------------
# 4. IMPORT FUNCTIONS
# ----------------------------------------------------
def import_tasks_from_dataframe(df: pd.DataFrame, db: Session) -> Tuple[int, List[str]]:
    """
    Imports tasks from a dataframe. Performs data cleanup and validation.
    Returns (success_count, error_messages).
    """
    errors = []
    success_count = 0
    
    # Required columns validation (title is mandatory)
    if "title" not in df.columns:
        return 0, ["Invalid file: Missing 'title' column."]

    for index, row in df.iterrows():
        try:
            title = str(row["title"]).strip()
            if not title or title == "nan":
                errors.append(f"Row {index+1}: Title is empty.")
                continue

            # Parse attributes safely with defaults
            desc_val = str(row["description"]).strip() if "description" in df.columns and pd.notna(row["description"]) else None
            
            prio = str(row["priority"]).capitalize().strip() if "priority" in df.columns and pd.notna(row["priority"]) else "Medium"
            if prio not in PRIORITIES:
                prio = "Medium"

            cat = str(row["category"]).capitalize().strip() if "category" in df.columns and pd.notna(row["category"]) else "Other"
            if cat not in CATEGORIES:
                cat = "Other"

            # Parse Due Date
            due_val = None
            if "due_date" in df.columns and pd.notna(row["due_date"]):
                val = row["due_date"]
                if isinstance(val, (datetime, date)):
                    due_val = val if isinstance(val, date) else val.date()
                else:
                    try:
                        due_val = pd.to_datetime(str(val)).date()
                    except:
                        errors.append(f"Row {index+1}: Invalid date format '{val}' for task '{title}'. Task imported without due date.")

            # Parse Progress
            prog = 0
            if "progress" in df.columns and pd.notna(row["progress"]):
                try:
                    prog = int(float(row["progress"]))
                    prog = max(0, min(100, prog))
                except:
                    prog = 0

            # Parse tags (supports tags separated by comma or semicolon)
            tags_list = []
            if "tags" in df.columns and pd.notna(row["tags"]):
                raw_tags = str(row["tags"])
                separators = [",", ";", "|"]
                for sep in separators:
                    if sep in raw_tags:
                        tags_list = [t.strip() for t in raw_tags.split(sep) if t.strip()]
                        break
                else:
                    if raw_tags.strip():
                        tags_list = [raw_tags.strip()]

            # Recurrence
            recurrence = "None"
            if "recurrence" in df.columns and pd.notna(row["recurrence"]):
                rec_val = str(row["recurrence"]).capitalize().strip()
                if rec_val in ["Daily", "Weekly", "Monthly", "None"]:
                    recurrence = rec_val

            # Rich Notes
            notes = str(row["notes"]).strip() if "notes" in df.columns and pd.notna(row["notes"]) else None

            # Create Task via CRUD
            crud.create_task(
                db=db,
                title=title,
                description=desc_val,
                priority=prio,
                category=cat,
                due_date=due_val,
                tag_names=tags_list,
                recurrence=recurrence,
                notes=notes,
                progress=prog
            )
            success_count += 1
            
        except Exception as e:
            errors.append(f"Row {index+1} Exception: {str(e)}")
            
    return success_count, errors

# ----------------------------------------------------
# 5. GLOBAL PAGE STATE & CONTROLLER
# ----------------------------------------------------
def inject_keyboard_shortcuts():
    """Injects JavaScript listeners into Streamlit UI for keyboard shortcuts."""
    import streamlit.components.v1 as components
    
    js_code = """
    <script>
    const doc = window.parent.document;
    doc.addEventListener('keydown', function(e) {
        // Ctrl + N (New Task focus or page redirect)
        if (e.ctrlKey && e.key === 'n') {
            e.preventDefault();
            // Try to find custom navigation link or form open button
            const buttons = Array.from(doc.querySelectorAll('button'));
            const newBtn = buttons.find(b => b.textContent.includes('Add Task') || b.textContent.includes('Create Task') || b.textContent.includes('New Task'));
            if (newBtn) {
                newBtn.click();
            } else {
                alert("Ctrl + N: Navigate to Task Manager to create a new task!");
            }
        }
        
        // Ctrl + F (Focus Search input)
        if (e.ctrlKey && e.key === 'f') {
            e.preventDefault();
            const inputs = Array.from(doc.querySelectorAll('input'));
            const searchInput = inputs.find(i => i.placeholder && (i.placeholder.includes('Search') || i.placeholder.includes('Find')));
            if (searchInput) {
                searchInput.focus();
            }
        }
        
        // Ctrl + S (Trigger Save or Add buttons)
        if (e.ctrlKey && e.key === 's') {
            e.preventDefault();
            const buttons = Array.from(doc.querySelectorAll('button'));
            const saveBtn = buttons.find(b => b.textContent.includes('Save') || b.textContent.includes('Submit') || b.textContent.includes('Add Task'));
            if (saveBtn) {
                saveBtn.click();
            }
        }
        
        // Delete Key (Trigger Delete/Trash buttons)
        if (e.key === 'Delete') {
            const buttons = Array.from(doc.querySelectorAll('button'));
            const delBtn = buttons.find(b => b.textContent.includes('Delete') || b.textContent.includes('Trash') || b.textContent.includes('Empty'));
            if (delBtn) {
                delBtn.click();
            }
        }
    });
    </script>
    """
    components.html(js_code, height=0, width=0)

def init_page_state(page_title: str, page_icon: str):
    """
    Initializes standard page state, DB schema, sidebar elements, 
    theme switching, global search, and keyboard shortcuts.
    """
    import streamlit as st
    import database
    from config import CSS_THEMES
    
    # 1. Page Configuration
    st.set_page_config(
        page_title=page_title,
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # 2. Database Auto-Init
    if "db_initialized" not in st.session_state:
        try:
            database.init_db()
            st.session_state.db_initialized = True
        except Exception as e:
            st.error(f"Error connecting to database: {str(e)}")

    # 3. Theme State persistence
    if "theme" not in st.session_state:
        st.session_state.theme = "Dark"

    # 4. Global Search query persistence
    if "global_search" not in st.session_state:
        st.session_state.global_search = ""

    # 5. Inject Theme CSS Stylesheet
    st.markdown(CSS_THEMES[st.session_state.theme], unsafe_allow_html=True)
    
    # 6. Sidebar Custom UI header
    st.sidebar.markdown(f"## 🎯 Task Manager AI")
    
    # Quick Action Theme Toggle
    theme_text = "☀️ Light Mode" if st.session_state.theme == "Dark" else "🌙 Dark Mode"
    if st.sidebar.button(theme_text, use_container_width=True, key="sidebar_theme_toggle_btn"):
        st.session_state.theme = "Light" if st.session_state.theme == "Dark" else "Dark"
        st.rerun()
        
    st.sidebar.markdown("---")

    # Global search input in sidebar (persistent state)
    st.session_state.global_search = st.sidebar.text_input(
        "🔍 Global Search (Across pages)",
        value=st.session_state.global_search,
        placeholder="Search title, desc, tag...",
        key="sidebar_global_search_input"
    )

    # Inject Keyboard Shortcuts listeners
    inject_keyboard_shortcuts()

