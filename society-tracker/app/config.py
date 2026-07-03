import os
from dotenv import load_dotenv

# Load .env for local development only; do NOT override real environment variables
load_dotenv()

# SESSION_SECRET is the Replit-managed secret; SECRET_KEY is the fallback name
SECRET_KEY = (
    os.getenv("SESSION_SECRET")
    or os.getenv("SECRET_KEY")
    or "dev-secret-key-change-in-production"
)

_raw_db_url = os.getenv("DATABASE_URL", "sqlite:///./society_tracker.db")
# SQLAlchemy 2.x requires "postgresql://" — Replit sometimes provides "postgres://"
DATABASE_URL = _raw_db_url.replace("postgres://", "postgresql://", 1) if _raw_db_url.startswith("postgres://") else _raw_db_url

OVERDUE_DAYS = int(os.getenv("OVERDUE_DAYS", "5"))

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@society.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
ADMIN_NAME = os.getenv("ADMIN_NAME", "Society Admin")

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "")

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
