import os
import logging

# Base directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

# Create required directories if they don't exist
for folder in [DATA_DIR, BACKUP_DIR, UPLOAD_DIR]:
    os.makedirs(folder, exist_ok=True)

# Database path
DB_PATH = os.path.join(DATA_DIR, "todo.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

# Logger configuration
LOG_FILE = os.path.join(BASE_DIR, "application.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

# Lists for validation
PRIORITIES = ["Low", "Medium", "High", "Critical"]
CATEGORIES = ["Personal", "Work", "Study", "Shopping", "Health", "Other"]
RECURRENCE_OPTIONS = ["None", "Daily", "Weekly", "Monthly"]

# Visual Colors for styling
PRIORITY_COLORS = {
    "Low": "#00ADB5",      # Ocean Teal
    "Medium": "#FFC107",   # Golden Amber
    "High": "#FF5722",     # Sunset Orange
    "Critical": "#FF2E63"  # Neon Pink/Red
}

CATEGORY_COLORS = {
    "Personal": "#9C27B0", # Purple
    "Work": "#2196F3",     # Blue
    "Study": "#4CAF50",    # Green
    "Shopping": "#E91E63", # Pink
    "Health": "#00BCD4",   # Cyan
    "Other": "#9E9E9E"     # Grey
}

CSS_THEMES = {
    "Dark": """
        <style>
        :root {
            --bg-color: #0E1117;
            --card-bg: #1E2630;
            --card-border: #2D3748;
            --text-color: #FFFFFF;
            --text-muted: #A0AEC0;
            --accent-color: #2196F3;
        }
        .stApp {
            background-color: var(--bg-color);
            color: var(--text-color);
        }
        .kpi-card {
            background-color: var(--card-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3) !important;
            text-align: center;
            margin-bottom: 20px;
        }
        .kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 12px rgba(33, 150, 243, 0.25) !important;
            border-color: var(--accent-color) !important;
            transition: all 0.2s ease;
        }
        .kpi-title {
            color: var(--text-muted) !important;
            font-size: 13px !important;
            font-weight: 500 !important;
            margin-bottom: 5px !important;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .kpi-value {
            color: var(--text-color) !important;
            font-size: 28px !important;
            font-weight: 700 !important;
        }
        </style>
    """,
    "Light": """
        <style>
        :root {
            --bg-color: #F7FAFC;
            --card-bg: #FFFFFF;
            --card-border: #E2E8F0;
            --text-color: #2D3748;
            --text-muted: #718096;
            --accent-color: #2196F3;
        }
        .stApp {
            background-color: var(--bg-color);
            color: var(--text-color);
        }
        .kpi-card {
            background-color: var(--card-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05) !important;
            text-align: center;
            margin-bottom: 20px;
        }
        .kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 12px rgba(33, 150, 243, 0.15) !important;
            border-color: var(--accent-color) !important;
            transition: all 0.2s ease;
        }
        .kpi-title {
            color: var(--text-muted) !important;
            font-size: 13px !important;
            font-weight: 500 !important;
            margin-bottom: 5px !important;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .kpi-value {
            color: var(--text-color) !important;
            font-size: 28px !important;
            font-weight: 700 !important;
        }
        </style>
    """
}

