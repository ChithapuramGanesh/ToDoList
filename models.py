import uuid
from datetime import datetime
from sqlalchemy import Table, Column, String, Integer, Text, Boolean, DateTime, Date, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

# Association table for Task <-> Tag many-to-many relationship
task_tags = Table(
    "task_tags",
    Base.metadata,
    Column("task_id", String(36), ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)
)

class Task(Base):
    __tablename__ = "tasks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    priority = Column(String(20), default="Medium")
    category = Column(String(50), default="Other")
    status = Column(String(20), default="Pending") # "Pending" or "Completed"
    progress = Column(Integer, default=0) # 0 to 100
    
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    due_date = Column(Date, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    archived = Column(Boolean, default=False)
    favorite = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)
    deleted_at = Column(DateTime, nullable=True)
    
    recurrence = Column(String(20), default="None") # "None", "Daily", "Weekly", "Monthly"
    notes = Column(Text, nullable=True)
    
    attachment_path = Column(String(300), nullable=True)
    attachment_name = Column(String(150), nullable=True)

    # Relationships
    tags = relationship("Tag", secondary=task_tags, back_populates="tasks", lazy="joined")

    def to_dict(self):
        """Converts task database record to a standard Python dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "category": self.category,
            "status": self.status,
            "progress": self.progress,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "due_date": self.due_date,
            "completed_at": self.completed_at,
            "archived": self.archived,
            "favorite": self.favorite,
            "is_deleted": self.is_deleted,
            "deleted_at": self.deleted_at,
            "recurrence": self.recurrence,
            "notes": self.notes,
            "attachment_path": self.attachment_path,
            "attachment_name": self.attachment_name,
            "tags": [tag.name for tag in self.tags]
        }

class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False)

    # Relationships
    tasks = relationship("Task", secondary=task_tags, back_populates="tags")

class ActionLog(Base):
    __tablename__ = "action_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.now)
    action = Column(String(50), nullable=False) # e.g. "Task Created", "Task Completed", etc.
    task_id = Column(String(36), nullable=True)
    task_name = Column(String(150), nullable=True)
    details = Column(Text, nullable=True)

    def to_dict(self):
        """Converts history action log to a standard Python dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "action": self.action,
            "task_id": self.task_id,
            "task_name": self.task_name,
            "details": self.details
        }
