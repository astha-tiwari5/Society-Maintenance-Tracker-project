# Build Prompt: Society Maintenance Tracker

Copy everything below into Claude Code (or another coding agent) as a single instruction.

---

## Project Brief

Build a **complete, working full-stack web application** called **Society Maintenance Tracker**. Do not write test suites or spend time on extensive testing — implement every functional requirement correctly the first time, do a quick manual sanity check of each flow, and move on. Prioritize completeness and correctness of features over polish.

### Tech Stack (mandatory)
- **Backend:** FastAPI (Python), SQLAlchemy ORM
- **Database:** SQLite for local dev (file-based, zero setup), structured so it can be swapped to PostgreSQL via a single `DATABASE_URL` env var
- **Frontend:** Plain server-rendered HTML + CSS using Jinja2 templates. **No JavaScript at all** — every interaction (login, forms, filters, status updates) must work via standard HTML `<form>` submissions and full-page reloads/redirects. Use query params for filters (GET forms) and POST forms for state changes.
- **Auth:** Session-cookie based auth (not JWT-in-JS, since there's no JS) with role-based access (`resident`, `admin`). Passwords hashed with bcrypt/passlib.
- **File uploads:** Store complaint photos on local disk (`/uploads` folder), serve via FastAPI static files, save file path in DB.
- **Email:** Use `smtplib` with any free SMTP provider (Gmail SMTP with app password, or Mailtrap/Brevo free tier) — config via `.env`. Wrap email sending in try/except so failures never break the request; log them instead.

---

## Functional Requirements

### 1. Auth & Roles
- Resident registration (name, email, flat/unit number, password) and login.
- Admin account(s) — seed at least one admin via a startup script or `.env` values (don't build public admin signup).
- Session-based login with logout. Route protection: residents can't hit admin routes and vice versa.

### 2. Complaints (Resident side)
- Resident raises a complaint: category (dropdown: Plumbing, Electrical, Cleaning, Security, Parking, Other), description (text), optional photo upload (jpg/png).
- Resident sees a list of **all their own complaints** with current status and priority.
- Resident can open a complaint detail page showing the **full status history** (every change with timestamp, who changed it, and the optional note).

### 3. Complaints (Admin side)
- Admin sees **all complaints** in a table/list view.
- Filters via GET form: by category, by status (Open/In Progress/Resolved), by date range.
- Admin can set/change **priority** (Low/Medium/High) on any complaint.
- Admin can update **status** through the lifecycle: Open → In Progress → Resolved. Every status change is recorded as a new row in a `complaint_status_history` table with `complaint_id, old_status, new_status, changed_by, note (optional), timestamp`.
- Once status = Resolved, the complaint is locked/closed — no further status changes allowed (show as read-only in UI).
- **Overdue logic:** a configurable threshold (e.g. `OVERDUE_DAYS=5` in `.env`). Any complaint still Open/In Progress past `created_at + OVERDUE_DAYS` is flagged overdue. Overdue complaints are sorted to the top of the admin list (independent of whatever filter/sort is applied) and visually marked (e.g., a red "OVERDUE" tag using CSS only).

### 4. Notice Board
- Admin can post a notice (title, body, optional "mark as important" checkbox).
- Important notices are pinned to the top of the notice board list; the rest sorted newest-first below.
- Notice board page visible to both residents and admin (read-only for residents).

### 5. Email Notifications
- When admin changes a complaint's status, email the resident who raised it (new status + note if any).
- When admin posts a notice marked important, email **all residents**.
- Emails can be simple plain-text templates. Failures must be logged, not crash the request.

### 6. Admin Dashboard
- Simple stats page: total complaints grouped by status, total grouped by category, and count of currently overdue complaints. Render as plain HTML tables (no charting JS libraries).

---

## Data Model (implement essentially this shape)

- **users**: id, name, email (unique), password_hash, role (resident/admin), flat_number, created_at
- **complaints**: id, resident_id (FK), category, description, photo_path (nullable), status, priority, created_at, resolved_at (nullable)
- **complaint_status_history**: id, complaint_id (FK), old_status, new_status, changed_by (FK users), note (nullable), created_at
- **notices**: id, title, body, is_important (bool), posted_by (FK users), created_at

---

## Project Structure (expected)

```
society-maintenance-tracker/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py          # pydantic models where useful for internal logic
│   ├── auth.py             # session auth, password hashing, role dependencies
│   ├── config.py           # reads .env (OVERDUE_DAYS, SMTP creds, secret key, DB url)
│   ├── email_utils.py
│   ├── routers/
│   │   ├── auth_routes.py
│   │   ├── resident_routes.py
│   │   ├── admin_routes.py
│   │   └── notice_routes.py
│   ├── templates/          # Jinja2 .html files (base layout + all pages)
│   └── static/
│       ├── style.css
│       └── uploads/        # complaint photos
├── requirements.txt
├── .env.example
├── seed_admin.py           # creates a default admin user
├── README.md
└── SYSTEM_DESIGN.md
```

---

## Deliverables (produce all of these)

1. **Full working source code** for the structure above, runnable locally with `uvicorn app.main:app --reload` after `pip install -r requirements.txt` and copying `.env.example` to `.env`.
2. **README.md** containing: setup/run instructions, `.env.example` explained field by field, a list of all routes/endpoints (method + path + purpose — this doubles as the "API docs" since there's no separate JSON API layer for a no-JS server-rendered app), and the database schema (tables + columns).
3. **SYSTEM_DESIGN.md** — max 800 words — covering: the complaint status-history model and why it's append-only, the overdue detection approach (threshold + query logic), photo upload handling (storage, validation, serving), and the notification flow (what triggers an email, and failure handling).
4. Clean, minimal CSS (one `style.css`, no framework needed, just make it legible and not bare-bones-ugly).

Do not attempt deployment to Vercel/Render/Railway yourself — just make sure the app runs cleanly with standard `uvicorn`/`gunicorn` so I can deploy it myself afterward. Skip writing automated tests; just make sure each route works when manually exercised once.

Build the entire project now, file by file.
