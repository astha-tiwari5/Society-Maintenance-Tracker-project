# Society Maintenance Tracker

A full-stack web application for managing residential society maintenance complaints, notices, and admin workflows.

## Tech Stack

- **Backend:** FastAPI (Python) + SQLAlchemy ORM
- **Database:** SQLite (dev) / PostgreSQL (prod, via `DATABASE_URL` env var)
- **Frontend:** Server-rendered HTML with Jinja2 templates — no JavaScript
- **Auth:** Session-cookie based, role-based (resident / admin)
- **File uploads:** Stored on local disk at `app/static/uploads/`
- **Email:** SMTP via `smtplib` — failures are logged, never crash the request

---

## Setup & Run

### 1. Install dependencies

```bash
cd society-tracker
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env as needed — at minimum change SECRET_KEY
```

### 3. Seed the admin user

```bash
python seed_admin.py
```

Default admin credentials: `admin@society.com` / `admin123` (change after first login).

### 4. Run the application

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Visit `http://localhost:8000`.

---

## .env Fields

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | (random) | Session signing secret — **change in production** |
| `DATABASE_URL` | `sqlite:///./society_tracker.db` | DB URL; swap for `postgresql://...` in prod |
| `OVERDUE_DAYS` | `5` | Days before an open/in-progress complaint is flagged overdue |
| `ADMIN_EMAIL` | `admin@society.com` | Default admin email (used by `seed_admin.py`) |
| `ADMIN_PASSWORD` | `admin123` | Default admin password |
| `ADMIN_NAME` | `Society Admin` | Default admin display name |
| `SMTP_HOST` | (empty) | SMTP server hostname (e.g. `smtp.gmail.com`) |
| `SMTP_PORT` | `587` | SMTP port |
| `SMTP_USER` | (empty) | SMTP login username |
| `SMTP_PASSWORD` | (empty) | SMTP login password / app-specific password |
| `SMTP_FROM` | (empty) | From address for outgoing emails |

Email is optional — if `SMTP_HOST` or `SMTP_USER` is empty, emails are skipped with a log warning.

---

## Routes

### Auth
| Method | Path | Purpose |
|---|---|---|
| GET | `/login` | Login page |
| POST | `/login` | Authenticate and start session |
| GET | `/register` | Resident registration page |
| POST | `/register` | Create resident account |
| POST | `/logout` | Destroy session and redirect to login |

### Resident
| Method | Path | Purpose |
|---|---|---|
| GET | `/resident/complaints` | List own complaints |
| GET | `/resident/complaints/new` | New complaint form |
| POST | `/resident/complaints/new` | Submit new complaint (with optional photo) |
| GET | `/resident/complaints/{id}` | Complaint detail + full status history |

### Admin
| Method | Path | Purpose |
|---|---|---|
| GET | `/admin/dashboard` | Stats: totals by status, category, overdue count |
| GET | `/admin/complaints` | All complaints with filters (status, category, date range) |
| GET | `/admin/complaints/{id}` | Complaint detail with update forms |
| POST | `/admin/complaints/{id}/update-status` | Change status (Open → In Progress → Resolved) |
| POST | `/admin/complaints/{id}/update-priority` | Set priority (Low / Medium / High) |

### Notices
| Method | Path | Purpose |
|---|---|---|
| GET | `/notices` | Notice board (all authenticated users) |
| GET | `/notices/new` | Post notice form (admin only) |
| POST | `/notices/new` | Create and optionally email all residents |

---

## Database Schema

### `users`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | Auto-increment |
| name | VARCHAR(200) | |
| email | VARCHAR(200) UNIQUE | Lowercased on write |
| password_hash | VARCHAR(300) | bcrypt |
| role | VARCHAR(20) | `resident` or `admin` |
| flat_number | VARCHAR(50) | Nullable |
| created_at | DATETIME | UTC |

### `complaints`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| resident_id | INTEGER FK→users | |
| category | VARCHAR(50) | Plumbing / Electrical / Cleaning / Security / Parking / Other |
| description | TEXT | |
| photo_path | VARCHAR(500) | Nullable; `/static/uploads/<filename>` |
| status | VARCHAR(30) | Open / In Progress / Resolved |
| priority | VARCHAR(20) | Low / Medium / High |
| created_at | DATETIME | UTC |
| resolved_at | DATETIME | Nullable; set when status → Resolved |

### `complaint_status_history`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| complaint_id | INTEGER FK→complaints | |
| old_status | VARCHAR(30) | Nullable for initial creation row |
| new_status | VARCHAR(30) | |
| changed_by | INTEGER FK→users | |
| note | TEXT | Nullable |
| created_at | DATETIME | UTC |

### `notices`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| title | VARCHAR(300) | |
| body | TEXT | |
| is_important | BOOLEAN | If true: pinned + emails all residents |
| posted_by | INTEGER FK→users | Admin only |
| created_at | DATETIME | UTC |
