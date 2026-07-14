import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session
from sqlalchemy import case, or_, and_, desc
import models
from config import PRIORITIES

logger = logging.getLogger("crud")

def log_action(db: Session, action: str, task_id: Optional[str] = None, task_name: Optional[str] = None, details: Optional[str] = None) -> models.ActionLog:
    """Logs an action to the action_logs table."""
    try:
        log_entry = models.ActionLog(
            action=action,
            task_id=task_id,
            task_name=task_name,
            details=details,
            timestamp=datetime.now()
        )
        db.add(log_entry)
        db.commit()
        return log_entry
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to log action '{action}': {str(e)}")
        # Do not raise here to prevent logger failure from crashing user action
        return None

def get_or_create_tag(db: Session, name: str) -> models.Tag:
    """Gets an existing tag or creates a new one if it doesn't exist."""
    name_clean = name.strip()
    tag = db.query(models.Tag).filter(models.Tag.name == name_clean).first()
    if not tag:
        tag = models.Tag(name=name_clean)
        db.add(tag)
        db.commit()
        db.refresh(tag)
    return tag

def get_all_tags(db: Session) -> List[str]:
    """Retrieves all unique tag names."""
    tags = db.query(models.Tag).all()
    return [t.name for t in tags]

def create_task(
    db: Session,
    title: str,
    description: Optional[str] = None,
    priority: str = "Medium",
    category: str = "Other",
    due_date: Optional[date] = None,
    tag_names: Optional[List[str]] = None,
    recurrence: str = "None",
    notes: Optional[str] = None,
    attachment_path: Optional[str] = None,
    attachment_name: Optional[str] = None,
    progress: int = 0
) -> models.Task:
    """Creates a new task and registers the action in history."""
    try:
        task = models.Task(
            title=title,
            description=description,
            priority=priority,
            category=category,
            due_date=due_date,
            recurrence=recurrence,
            notes=notes,
            attachment_path=attachment_path,
            attachment_name=attachment_name,
            progress=progress,
            status="Completed" if progress == 100 else "Pending",
            completed_at=datetime.now() if progress == 100 else None
        )
        
        if tag_names:
            for name in tag_names:
                tag = get_or_create_tag(db, name)
                task.tags.append(tag)

        db.add(task)
        db.commit()
        db.refresh(task)
        
        log_action(
            db, 
            action="Task Created", 
            task_id=task.id, 
            task_name=task.title, 
            details=f"Priority: {priority}, Category: {category}, Recurrence: {recurrence}"
        )
        return task
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating task: {str(e)}")
        raise e

def get_task(db: Session, task_id: str) -> Optional[models.Task]:
    """Retrieves a single task by its UUID."""
    return db.query(models.Task).filter(models.Task.id == task_id).first()

def get_tasks(
    db: Session,
    status: Optional[str] = None,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    search_query: Optional[str] = None,
    due_start: Optional[date] = None,
    due_end: Optional[date] = None,
    favorite: Optional[bool] = None,
    archived: Optional[bool] = False,
    is_deleted: Optional[bool] = False,
    sort_by: str = "due_date",
    sort_desc: bool = False,
    limit: int = 20,
    offset: int = 0
) -> Tuple[List[models.Task], int]:
    """
    Retrieves filtered and sorted tasks along with the total count.
    Used for paginated listings.
    """
    query = db.query(models.Task)
    
    # Filtering
    if is_deleted is not None:
        query = query.filter(models.Task.is_deleted == is_deleted)
    if archived is not None:
        query = query.filter(models.Task.archived == archived)
    if favorite is not None:
        query = query.filter(models.Task.favorite == favorite)
    if status:
        query = query.filter(models.Task.status == status)
    if category:
        query = query.filter(models.Task.category == category)
    if priority:
        query = query.filter(models.Task.priority == priority)
        
    if due_start:
        query = query.filter(models.Task.due_date >= due_start)
    if due_end:
        query = query.filter(models.Task.due_date <= due_end)
        
    if search_query:
        search_query_clean = f"%{search_query.lower()}%"
        # Search title, description, notes, or tag names
        query = query.filter(
            or_(
                models.Task.title.ilike(search_query_clean),
                models.Task.description.ilike(search_query_clean),
                models.Task.notes.ilike(search_query_clean),
                models.Task.tags.any(models.Tag.name.ilike(search_query_clean))
            )
        )
        
    total_count = query.distinct().count()

    # Sorting
    if sort_by == "due_date":
        # Sort due_date nulls last
        nulls_order = case((models.Task.due_date.is_(None), 1), else_=0)
        if sort_desc:
            query = query.order_by(nulls_order, desc(models.Task.due_date))
        else:
            query = query.order_by(nulls_order, models.Task.due_date)
    elif sort_by == "priority":
        # Critical=0, High=1, Medium=2, Low=3
        priority_case = case(
            (models.Task.priority == "Critical", 0),
            (models.Task.priority == "High", 1),
            (models.Task.priority == "Medium", 2),
            (models.Task.priority == "Low", 3),
            else_=4
        )
        if sort_desc:
            query = query.order_by(desc(priority_case))
        else:
            query = query.order_by(priority_case)
    elif sort_by == "created_at":
        if sort_desc:
            query = query.order_by(desc(models.Task.created_at))
        else:
            query = query.order_by(models.Task.created_at)
    elif sort_by == "title":
        if sort_desc:
            query = query.order_by(desc(models.Task.title))
        else:
            query = query.order_by(models.Task.title)
    else:
        query = query.order_by(desc(models.Task.created_at))

    # Pagination
    tasks = query.distinct().offset(offset).limit(limit).all()
    return tasks, total_count

def _add_months(sourcedate: date, months: int) -> date:
    """Helper to add calendar months to a date."""
    month = sourcedate.month - 1 + months
    year = sourcedate.year + month // 12
    month = month % 12 + 1
    # Handle months with different lengths (e.g. leap year, 30 vs 31 days)
    day = min(sourcedate.day, [31,
        29 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 28,
        31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month-1])
    return date(year, month, day)

def _spawn_recurring_task(db: Session, task: models.Task) -> Optional[models.Task]:
    """Helper to spawn the next task instance for recurring tasks."""
    if not task.due_date:
        reference_date = date.today()
    else:
        reference_date = task.due_date

    # Determine next due date
    if task.recurrence == "Daily":
        next_due = reference_date + timedelta(days=1)
    elif task.recurrence == "Weekly":
        next_due = reference_date + timedelta(weeks=1)
    elif task.recurrence == "Monthly":
        next_due = _add_months(reference_date, 1)
    else:
        return None

    # Spawn new task
    new_task = models.Task(
        title=task.title,
        description=task.description,
        priority=task.priority,
        category=task.category,
        status="Pending",
        progress=0,
        due_date=next_due,
        recurrence=task.recurrence,
        notes=task.notes,
        attachment_path=task.attachment_path,
        attachment_name=task.attachment_name,
        favorite=task.favorite
    )

    # Copy tags
    for tag in task.tags:
        new_task.tags.append(tag)

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    log_action(
        db,
        action="Recurring Task Spawned",
        task_id=new_task.id,
        task_name=new_task.title,
        details=f"Spawned from parent {task.id}. Next due date: {new_task.due_date}"
    )
    return new_task

def update_task(db: Session, task_id: str, update_fields: Dict[str, Any], tag_names: Optional[List[str]] = None) -> Optional[models.Task]:
    """Updates fields of a task, handles recurrence triggers if task gets completed, and records log."""
    try:
        task = get_task(db, task_id)
        if not task:
            return None

        # Tracks if task is being completed in this transaction
        became_completed = False
        if "status" in update_fields and update_fields["status"] == "Completed" and task.status != "Completed":
            became_completed = True
            update_fields["completed_at"] = datetime.now()
            update_fields["progress"] = 100
        elif "progress" in update_fields and update_fields["progress"] == 100 and task.progress != 100:
            became_completed = True
            update_fields["status"] = "Completed"
            update_fields["completed_at"] = datetime.now()
        elif "progress" in update_fields and update_fields["progress"] < 100 and task.progress == 100:
            # Reverted completion
            update_fields["status"] = "Pending"
            update_fields["completed_at"] = None

        # Apply updates
        for field, value in update_fields.items():
            if hasattr(task, field):
                setattr(task, field, value)

        # Update Tags
        if tag_names is not None:
            task.tags.clear()
            for name in tag_names:
                tag = get_or_create_tag(db, name)
                task.tags.append(tag)

        task.updated_at = datetime.now()
        db.commit()
        db.refresh(task)

        # Log change
        changes = ", ".join([f"{k}={v}" for k, v in update_fields.items()])
        log_action(db, action="Task Updated", task_id=task.id, task_name=task.title, details=changes)

        # Trigger recurrence if task became completed
        if became_completed and task.recurrence != "None" and not task.is_deleted:
            _spawn_recurring_task(db, task)

        return task
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating task {task_id}: {str(e)}")
        raise e

def delete_task(db: Session, task_id: str, soft: bool = True) -> bool:
    """Deletes task. If soft=True, moves to trash, else deletes permanently."""
    try:
        task = get_task(db, task_id)
        if not task:
            return False

        if soft:
            task.is_deleted = True
            task.deleted_at = datetime.now()
            db.commit()
            log_action(db, action="Task Deleted", task_id=task.id, task_name=task.title, details="Soft deleted (moved to trash)")
        else:
            title = task.title
            db.delete(task)
            db.commit()
            log_action(db, action="Task Permanently Deleted", task_id=task_id, task_name=title, details="Removed from database")
        return True
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting task {task_id}: {str(e)}")
        raise e

def restore_task(db: Session, task_id: str) -> Optional[models.Task]:
    """Restores a task from the Trash section."""
    try:
        task = get_task(db, task_id)
        if not task:
            return None

        task.is_deleted = False
        task.deleted_at = None
        db.commit()
        db.refresh(task)
        
        log_action(db, action="Task Restored", task_id=task.id, task_name=task.title, details="Restored from trash")
        return task
    except Exception as e:
        db.rollback()
        logger.error(f"Error restoring task {task_id}: {str(e)}")
        raise e

def empty_trash(db: Session) -> int:
    """Permanently deletes all tasks that are marked as deleted."""
    try:
        deleted_tasks = db.query(models.Task).filter(models.Task.is_deleted == True).all()
        count = len(deleted_tasks)
        for task in deleted_tasks:
            db.delete(task)
        db.commit()
        log_action(db, action="Trash Emptied", details=f"Permanently deleted {count} tasks")
        return count
    except Exception as e:
        db.rollback()
        logger.error(f"Error emptying trash: {str(e)}")
        raise e

def toggle_favorite(db: Session, task_id: str) -> Optional[models.Task]:
    """Toggles task's favorite status."""
    task = get_task(db, task_id)
    if not task:
        return None
    new_fav = not task.favorite
    task.favorite = new_fav
    db.commit()
    db.refresh(task)
    action = "Task Favorite Added" if new_fav else "Task Favorite Removed"
    log_action(db, action=action, task_id=task.id, task_name=task.title)
    return task

def toggle_archive(db: Session, task_id: str) -> Optional[models.Task]:
    """Toggles task's archived status."""
    task = get_task(db, task_id)
    if not task:
        return None
    new_archived = not task.archived
    task.archived = new_archived
    db.commit()
    db.refresh(task)
    action = "Task Archived" if new_archived else "Task Restored" # Wait, restoring from archive is a task restore/unarchived
    log_action(db, action=action, task_id=task.id, task_name=task.title, details=f"Archived state set to {new_archived}")
    return task

def get_action_logs(
    db: Session,
    action_filter: Optional[str] = None,
    search_query: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    sort_desc: bool = True,
    limit: int = 50,
    offset: int = 0
) -> Tuple[List[models.ActionLog], int]:
    """Retrieves and paginates history action logs."""
    query = db.query(models.ActionLog)

    if action_filter:
        query = query.filter(models.ActionLog.action == action_filter)
    if start_date:
        query = query.filter(models.ActionLog.timestamp >= start_date)
    if end_date:
        query = query.filter(models.ActionLog.timestamp <= end_date)
    if search_query:
        search_query_clean = f"%{search_query.lower()}%"
        query = query.filter(
            or_(
                models.ActionLog.task_name.ilike(search_query_clean),
                models.ActionLog.action.ilike(search_query_clean),
                models.ActionLog.details.ilike(search_query_clean)
            )
        )

    total_count = query.count()
    
    if sort_desc:
        query = query.order_by(desc(models.ActionLog.timestamp))
    else:
        query = query.order_by(models.ActionLog.timestamp)

    logs = query.offset(offset).limit(limit).all()
    return logs, total_count
