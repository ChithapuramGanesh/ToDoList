import os
import sys
import uuid
import shutil
from datetime import datetime, date, timedelta
import pandas as pd

# Append current directory to import modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import init_db, get_db, engine, Base
import models
import crud
import utils

def run_tests():
    print("==================================================")
    print("[RUNNING] Starting Automated Test Validation for AI To-Do App")
    print("==================================================")

    # 1. Initialize Database
    try:
        init_db()
        print("[PASS] DB Schema Initialization")
    except Exception as e:
        print(f"[FAIL] DB Schema Initialization ({str(e)})")
        sys.exit(1)

    # Clean any leftover test records (using Base metadata reset)
    try:
        engine.dispose()
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        print("[PASS] DB Re-initialization Clean")
    except Exception as e:
        print(f"[FAIL] DB Re-initialization Clean ({str(e)})")
        sys.exit(1)

    # Wrap operations inside get_db() context block
    with get_db() as db:
        # 3. Create Task
        try:
            task_title = "Learn Streamlit Pair Programming"
            task_desc = "Implement high quality apps with antigravity subagent."
            task = crud.create_task(
                db=db,
                title=task_title,
                description=task_desc,
                priority="Critical",
                category="Study",
                due_date=date.today(),
                tag_names=["Python", "AI", "Dev"],
                recurrence="Weekly",
                notes="## Study guide\n- Review Streamlit session state.\n- Check SQLite locks.",
                progress=20
            )
            assert task.title == task_title
            assert task.priority == "Critical"
            assert task.category == "Study"
            assert len(task.tags) == 3
            assert task.recurrence == "Weekly"
            assert task.progress == 20
            assert task.status == "Pending"
            print("[PASS] Task Creation with custom tags, recurrence, notes")
        except Exception as e:
            print(f"[FAIL] Task Creation ({str(e)})")
            sys.exit(1)

        # Save created task ID
        task_id = task.id

        # 4. Action Log Verification
        try:
            # Check action logs table
            logs, total = crud.get_action_logs(db, limit=5)
            assert total >= 1
            # Check if the latest log is about the task creation
            assert logs[0].action == "Task Created"
            assert logs[0].task_id == task_id
            print("[PASS] Action History Log recording")
        except Exception as e:
            print(f"[FAIL] Action History Log check ({str(e)})")
            sys.exit(1)

        # 5. Retrieve Task
        try:
            fetched = crud.get_task(db, task_id)
            assert fetched is not None
            assert fetched.title == "Learn Streamlit Pair Programming"
            print("[PASS] Task Retrieval by ID")
        except Exception as e:
            print(f"[FAIL] Task Retrieval ({str(e)})")
            sys.exit(1)

        # 6. Update Task & Trigger Recurrence
        try:
            # Update progress to 100% which will mark task as Completed and trigger recurrence spawn
            updated = crud.update_task(
                db=db,
                task_id=task_id,
                update_fields={"progress": 100},
                tag_names=["Python", "AI", "Completed"]
            )
            assert updated.status == "Completed"
            assert updated.progress == 100
            assert updated.completed_at is not None
            
            # Verify the new tags are mapped
            tags = [t.name for t in updated.tags]
            assert "Completed" in tags
            assert "Dev" not in tags # Replaced tags list

            # Verification of recurring task spawning
            # There should now be a NEW task with title "Learn Streamlit Pair Programming" that is Pending, 
            # and has a due date 7 days from now (Weekly recurrence)
            tasks, total_active = crud.get_tasks(db, status="Pending", is_deleted=False)
            assert total_active == 1
            spawned_task = tasks[0]
            assert spawned_task.id != task_id
            assert spawned_task.title == "Learn Streamlit Pair Programming"
            assert spawned_task.status == "Pending"
            assert spawned_task.recurrence == "Weekly"
            assert spawned_task.due_date == date.today() + timedelta(days=7)
            print("[PASS] Task Update & Recurrence Auto-Spawn Logic")
        except Exception as e:
            print(f"[FAIL] Task Update & Recurrence ({str(e)})")
            sys.exit(1)

        # 7. Soft Delete (Move to Trash) and Restore
        try:
            spawned_id = spawned_task.id
            # Delete task soft
            crud.delete_task(db, spawned_id, soft=True)
            
            # Verify active tasks count drops from 2 to 1
            _, active_count = crud.get_tasks(db, is_deleted=False)
            assert active_count == 1
            
            # Verify trash count rises to 1
            _, trash_count = crud.get_tasks(db, is_deleted=True)
            assert trash_count == 1
            
            # Restore task
            crud.restore_task(db, spawned_id)
            
            # Verify active tasks count rises back to 2
            _, active_count = crud.get_tasks(db, is_deleted=False)
            assert active_count == 2
            print("[PASS] Task Soft Delete (Trash) and Restore")
        except Exception as e:
            print(f"[FAIL] Soft Delete & Restore ({str(e)})")
            sys.exit(1)

        # 8. Pagination Verification (Optimized for 50,000 tasks load testing helper)
        try:
            print("[INFO] Inserting 60 tasks to test pagination filters...")
            for i in range(60):
                crud.create_task(
                    db=db,
                    title=f"Bulk Task Item {i}",
                    priority="Medium" if i % 2 == 0 else "Low",
                    category="Personal"
                )
            
            # Query page 1 (limit 25)
            page1_tasks, total_bulk = crud.get_tasks(db, limit=25, offset=0, is_deleted=False)
            assert len(page1_tasks) == 25
            
            # Query page 2 (limit 25)
            page2_tasks, _ = crud.get_tasks(db, limit=25, offset=25, is_deleted=False)
            assert len(page2_tasks) == 25
            
            # Query page 3 (remaining items)
            page3_tasks, _ = crud.get_tasks(db, limit=25, offset=50, is_deleted=False)
            assert len(page3_tasks) == 12 # 2 completed (original, spawned) + 60 bulk = 62. page 3 has 12 items (62 - 50 = 12)
            
            print("[PASS] Pagination Query performance limits")
        except Exception as e:
            print(f"[FAIL] Pagination logic ({str(e)})")
            sys.exit(1)

        # 9. Task Export Dataframe Round-Trip
        try:
            active_list, count_active = crud.get_tasks(db, limit=100, is_deleted=False)
            df = utils.export_tasks_df(active_list)
            
            assert isinstance(df, pd.DataFrame)
            assert not df.empty
            assert "title" in df.columns
            assert "tags" in df.columns
            print("[PASS] Export Tasks to Pandas DataFrame")
        except Exception as e:
            print(f"[FAIL] Dataframe Export ({str(e)})")
            sys.exit(1)

        # 10. Database Backup and Restore
        try:
            backup_path = utils.backup_database()
            assert os.path.exists(backup_path)
            
            # Perform restoration
            restore_result = utils.restore_database(backup_path)
            assert restore_result is True
            print("[PASS] Database Backup and Restore filesystem cycle")
            
            # Cleanup backup test file
            if os.path.exists(backup_path):
                os.remove(backup_path)
        except Exception as e:
            print(f"[FAIL] Backup & Restore ({str(e)})")
            sys.exit(1)

    print("==================================================")
    print("[SUCCESS] All automated validation tests PASSED successfully!")
    print("==================================================")

if __name__ == "__main__":
    run_tests()
