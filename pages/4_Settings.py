import streamlit as st
import os
import shutil
import logging
from datetime import datetime
import pandas as pd

from database import get_db, SessionLocal
import crud
import utils
from config import DB_PATH, BACKUP_DIR

logger = logging.getLogger("settings")

def main():
    # Initialize page style, theme and global search
    utils.init_page_state(page_title="Settings", page_icon="⚙️")

    st.markdown("# ⚙️ Settings & System Tools")
    st.markdown("Configure themes, backup/restore data, import/export tasks, or reset the workspace database.")
    st.markdown("---")

    # DB session
    db = SessionLocal()

    # Create layout sections
    tab_theme, tab_db_file, tab_backup, tab_tasks_data = st.tabs([
        "🎨 Interface Theme", 
        "💾 Database File (Export/Import)", 
        "📦 Backups & Recovery", 
        "📥 Tasks Data Exchange (Bulk)"
    ])

    # ----------------------------------------------------
    # 1. THEME CONFIGURATION
    # ----------------------------------------------------
    with tab_theme:
        st.markdown("### 🎨 Interface Color Theme")
        st.markdown("Choose between Light and Dark interface mode. You can also toggle this at any time in the sidebar.")
        
        theme_options = ["Dark", "Light"]
        theme_index = theme_options.index(st.session_state.theme)
        selected_theme = st.radio("Select Theme", theme_options, index=theme_index, horizontal=True)
        
        if selected_theme != st.session_state.theme:
            st.session_state.theme = selected_theme
            st.success(f"Theme switched to {selected_theme}!")
            st.rerun()

    # ----------------------------------------------------
    # 2. DATABASE FILE EXPORT/IMPORT
    # ----------------------------------------------------
    with tab_db_file:
        st.markdown("### 💾 Raw Database Management")
        st.markdown("Download your SQLite database file for external backup, or overwrite the local database by uploading an existing backup.")
        
        col_db1, col_db2 = st.columns(2)
        
        with col_db1:
            st.markdown("#### Export SQLite Database")
            st.markdown("Download the raw `todo.db` file to your local computer.")
            if os.path.exists(DB_PATH):
                try:
                    with open(DB_PATH, "rb") as f:
                        db_bytes = f.read()
                    st.download_button(
                        label="💾 Download Database File",
                        data=db_bytes,
                        file_name="todo.db",
                        mime="application/x-sqlite3",
                        use_container_width=True
                    )
                except Exception as e:
                    st.error(f"Failed to read database file: {str(e)}")
            else:
                st.error("Active SQLite database file not found.")

        with col_db2:
            st.markdown("#### Import SQLite Database")
            st.markdown("Upload a raw `.db` database file to replace the current application database. **Warning: This will overwrite all current tasks!**")
            
            uploaded_db = st.file_uploader("Choose a .db file", type=["db"])
            if uploaded_db is not None:
                if st.button("⚠️ Confirm Database Overwrite", type="primary", use_container_width=True):
                    try:
                        # Write temporarily
                        temp_path = os.path.join(os.path.dirname(DB_PATH), "temp_restore.db")
                        with open(temp_path, "wb") as f:
                            f.write(uploaded_db.getbuffer())
                            
                        # Validate SQLite structure by attempting to open and query
                        from sqlalchemy import create_engine
                        from sqlalchemy.orm import sessionmaker
                        test_engine = create_engine(f"sqlite:///{temp_path}")
                        test_session = sessionmaker(bind=test_engine)()
                        
                        # Test query models table
                        try:
                            # Try querying task count
                            import models
                            test_session.query(models.Task).count()
                            test_session.close()
                            test_engine.dispose()
                            
                            # Success, overwrite
                            utils.restore_database(temp_path)
                            os.remove(temp_path)
                            st.success("🎉 Database file uploaded and restored successfully! Reloading page...")
                            st.rerun()
                        except Exception as test_err:
                            test_session.close()
                            test_engine.dispose()
                            if os.path.exists(temp_path):
                                os.remove(temp_path)
                            st.error(f"❌ Validation Failed: The file is not a valid todo_app database. Error: {str(test_err)}")
                            
                    except Exception as err:
                        st.error(f"❌ Restore Failed: {str(err)}")

    # ----------------------------------------------------
    # 3. BACKUPS & RECOVERY
    # ----------------------------------------------------
    with tab_backup:
        st.markdown("### 📦 Backups & Recovery System")
        st.markdown("Create points-in-time snapshots of your SQLite database inside the workspace backups directory.")
        
        col_b1, col_b2 = st.columns(2)
        
        with col_b1:
            st.markdown("#### Create Backup")
            st.markdown("Create a database copy inside `data/backups/` folder.")
            if st.button("🚀 Create System Backup", use_container_width=True):
                try:
                    backup_path = utils.backup_database()
                    st.success(f"🎉 Success! Backup created at: `{os.path.basename(backup_path)}`")
                except Exception as e:
                    st.error(f"Failed to create backup: {str(e)}")

            st.markdown("---")
            st.markdown("#### 🚨 Factory Reset Workspace")
            st.markdown("Permanently delete all tasks, history logs, and tags. **This action cannot be undone.**")
            if st.button("💥 Reset Workspace Database", type="primary", use_container_width=True):
                if st.checkbox("Yes, I understand this deletes all data permanently"):
                    try:
                        utils.reset_database()
                        st.success("🎉 Database has been reset to factory settings.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to reset database: {str(e)}")

        with col_b2:
            st.markdown("#### Restore Existing Backup")
            st.markdown("Select a database snapshot and restore it.")
            
            # List available backups
            if os.path.exists(BACKUP_DIR):
                backup_files = [f for f in os.listdir(BACKUP_DIR) if f.endswith(".db")]
                backup_files.sort(reverse=True) # Newest first
            else:
                backup_files = []
                
            if not backup_files:
                st.info("No system backups found.")
            else:
                selected_backup = st.selectbox("Select Backup file", backup_files)
                backup_full_path = os.path.join(BACKUP_DIR, selected_backup)
                
                if st.button("🔄 Restore Selected Backup", use_container_width=True):
                    try:
                        utils.restore_database(backup_full_path)
                        st.success("🎉 Database successfully restored from backup! Reloading...")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Restoration failed: {str(e)}")

    # ----------------------------------------------------
    # 4. TASKS DATA EXCHANGE
    # ----------------------------------------------------
    with tab_tasks_data:
        st.markdown("### 📥 Bulk Tasks Exchange")
        
        # Split into Export and Import layouts
        col_exch1, col_exch2 = st.columns(2)
        
        with col_exch1:
            st.markdown("#### Export Active Tasks")
            st.markdown("Export active (non-deleted) tasks into standard sharing formats.")
            
            try:
                active_tasks = db.query(models.Task).filter(models.Task.is_deleted == False).all()
                df_export = utils.export_tasks_df(active_tasks)
            except Exception as e:
                df_export = pd.DataFrame()
                
            if df_export.empty:
                st.warning("No active tasks to export.")
            else:
                # 1. CSV
                csv_bytes = df_export.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📄 Export to CSV",
                    data=csv_bytes,
                    file_name="todo_tasks_export.csv",
                    mime="text/csv",
                    use_container_width=True
                )
                
                # 2. Excel
                try:
                    import io
                    buffer = io.BytesIO()
                    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                        df_export.to_excel(writer, index=False, sheet_name="Tasks")
                    st.download_button(
                        label="📊 Export to Excel",
                        data=buffer.getvalue(),
                        file_name="todo_tasks_export.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                except Exception as ex_err:
                    st.error("Excel export failed.")
                    
                # 3. JSON
                json_bytes = df_export.to_json(orient="records", indent=4)
                st.download_button(
                    label="👾 Export to JSON",
                    data=json_bytes,
                    file_name="todo_tasks_export.json",
                    mime="application/json",
                    use_container_width=True
                )
                
                # 4. PDF
                try:
                    pdf_filename = "todo_tasks_export.pdf"
                    pdf_path = os.path.join(os.path.dirname(DB_PATH), pdf_filename)
                    utils.export_to_pdf(active_tasks, pdf_path)
                    
                    with open(pdf_path, "rb") as pdf_file:
                        pdf_data = pdf_file.read()
                    
                    st.download_button(
                        label="📕 Export to PDF",
                        data=pdf_data,
                        file_name="todo_tasks_export.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
                    
                    # Cleanup generated pdf file from temp workspace location
                    if os.path.exists(pdf_path):
                        os.remove(pdf_path)
                except Exception as pdf_err:
                    st.error(f"PDF export failure: {str(pdf_err)}")

        with col_exch2:
            st.markdown("#### Import Tasks list")
            st.markdown("Bulk load tasks into the database from CSV, Excel, or JSON formats.")
            
            uploaded_tasks_file = st.file_uploader("Choose CSV, Excel or JSON", type=["csv", "xlsx", "json"])
            
            if uploaded_tasks_file is not None:
                try:
                    filename = uploaded_tasks_file.name
                    if filename.endswith(".csv"):
                        df_import = pd.read_csv(uploaded_tasks_file)
                    elif filename.endswith(".xlsx"):
                        df_import = pd.read_excel(uploaded_tasks_file)
                    elif filename.endswith(".json"):
                        df_import = pd.read_json(uploaded_tasks_file)
                    else:
                        st.error("Unsupported file extension.")
                        df_import = pd.DataFrame()
                        
                    if not df_import.empty:
                        st.markdown(f"Detected **{len(df_import)}** rows in file.")
                        if st.button("🚀 Execute Bulk Import", type="primary", use_container_width=True):
                            success_cnt, errors = utils.import_tasks_from_dataframe(df_import, db)
                            if success_cnt > 0:
                                st.success(f"🎉 Successfully imported {success_cnt} tasks!")
                            if errors:
                                with st.expander("⚠️ Import Warnings/Errors Log"):
                                    for err in errors:
                                        st.write(err)
                            st.rerun()
                except Exception as imp_err:
                    st.error(f"Failed to parse import file: {str(imp_err)}")

if __name__ == "__main__":
    main()
