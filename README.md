# AI To-Do List Application

A production-ready, feature-rich, and visually stunning **To-Do List Application** built with Python, Streamlit, and SQLite. The application includes advanced organization tools, dynamic analytics charts, system backup controls, and an interactive database command center.

---

## 🌟 Key Features

### 📋 Task Manager & Board
- **Quick Creation Form**: Tasks contain titles, descriptions, due dates, categories (Personal, Work, etc.), priorities (Low to Critical), multi-tag support, rich markdown notes, progress tracking (0-100%), and file attachments (max 5MB).
- **Interactive Listings**: Quick inline checkbox toggling, star-marking favorites, moving tasks to archive or trash.
- **Dynamic Search & Filtering**: Instant title, note, and tag query matching (integrated with the global sidebar search), priority filters, category filters, and due date range selectors (Today, This Week, Custom).
- **Server-Side Pagination**: Optimised performance supporting over 50,000 tasks without frontend lag.

### 🗑️ Smart Trash Bin (Safety Net)
- Soft-deletion mechanics prevent data loss.
- Trash dashboard displays deletion datetime.
- Restore tasks instantly, permanently delete items, or empty the entire trash bin with one click.

### 🔄 Recurring Tasks Engine
- Set tasks to repeat **Daily**, **Weekly**, or **Monthly**.
- Completing a recurring task automatically spawns the next occurrence with the adjusted future due date and resets progress to 0% while archiving the completed parent.

### 📈 Productivity Analytics
- KPI card dashboard highlighting active, pending, completed, and overdue tasks.
- **Completion Trend**: Cumulative line charts tracking productivity progress over time.
- **Heatmap Grid**: Analysis showing completed tasks by hour-of-day vs. day-of-week.
- **Priority & Category Distributions**: Dynamic Plotly donut charts and horizontal bar graphs.
- **Productivity Intervals**: View completions grouped daily, weekly, or monthly.
- **Advanced Stats**: Average completion speed, longest pending task, and most common workload category.

### 📜 History & Audit Logs
- Automatically registers a timestamped log for every action (creation, updates, completions, deletions, restores).
- Log search, action-type filters, and sorting.
- Export audit logs to **CSV**, **Excel**, or **JSON**.

### ⚙️ Settings & Data Exchange
- **Theme Selection**: Toggle between custom glassmorphic Dark and Light modes.
- **Database Backups**: Make point-in-time SQLite db copies, list backups, and restore snapshots.
- **Bulk Tasks Import**: Load task lists using CSV, Excel, or JSON files (with validation).
- **Bulk Tasks Export**: Export tasks to CSV, Excel, JSON, and ReportLab PDF task lists.
- **Factory Reset**: Wipe database schema and start fresh.

### ⌨️ Global Keyboard Shortcuts
- `Ctrl + N`: Focus / Create task
- `Ctrl + F`: Focus Global Search input
- `Ctrl + S`: Trigger Save / Submit form
- `Delete`: Soft delete selected task

---

## 📂 Folder Structure

```
todo_app/
│
├── app.py                     # Main Streamlit app (Dashboard view)
├── config.py                  # Colors, paths, CSS themes config
├── database.py                # SQLAlchemy connections & Session creation
├── models.py                  # DB Tables (Task, Tag, task_tags, ActionLog)
├── crud.py                    # Database CRUD operations, logs & recurrence
├── utils.py                   # File Uploads, PDF builders, DB backups, JS shortcuts
├── analytics.py               # Plotly figure generator & KPI compilers
│
├── pages/                     # Streamlit multi-page setup
│   ├── 1_Task_Manager.py      # Tasks creation, edit, quick actions & Trash
│   ├── 2_History.py           # Log auditor & format exporters
│   ├── 3_Analytics.py         # Plots & productivity heatmaps
│   ├── 4_Settings.py          # Themes, Backups, Reset, PDF reports & Imports
│
├── data/                      # Database storage path
│   ├── todo.db                # SQLite Database file
│   └── backups/               # SQLite database backup snapshots
│
├── uploads/                   # Folder storing task attachments
└── requirements.txt           # Python dependency file
```

---

## 🛠️ Technologies Used
- **Python 3.11+**
- **Streamlit**: Web Frontend Engine
- **SQLAlchemy ORM**: Database Transactions & Schema Definitions
- **SQLite**: Local relational database
- **Pandas**: Structured dataset exports & imports
- **Plotly**: Data visualization
- **ReportLab**: PDF Generator
- **OpenPyXL**: Excel sheets processing

---

## 🚀 How to Run

### 1. Clone the project and install requirements
Ensure python 3.11+ is installed, then run:
```bash
pip install -r requirements.txt
```

### 2. Run the Automated Tests (Verification)
Verify database creation, CRUD actions, and pagination integrity:
```bash
python verify_app.py
```

### 3. Run the Streamlit Application
Start the server:
```bash
streamlit run app.py
```
This will automatically launch the browser. If not, open [http://localhost:8501](http://localhost:8501) in your browser.

---

## 🔮 Future Improvements
- **AI Task Description Auto-complete**: Integrate OpenAI/Gemini APIs to suggest descriptions, tags, and step-by-step subtasks based on the task title.
- **Collaborative Workspaces**: Add authentication layers (OAuth/JWT) to support multiple shared project boards.
- **Browser Push Notifications**: Integrate web-push standards to trigger browser-level alert reminders when tasks are near due dates.
