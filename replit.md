# Society Maintenance Tracker

A full-stack web application for managing residential society maintenance complaints and notices. Residents raise complaints; admins manage status, priority, and post notices.

## Run & Operate

- **Society Tracker (FastAPI):** `cd society-tracker && DATABASE_URL='sqlite:///./society_tracker.db' python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`
- **Seed admin user:** `cd society-tracker && DATABASE_URL='sqlite:///./society_tracker.db' python seed_admin.py`
- **Default admin login:** `admin@society.com` / `admin123`

## Stack

- Python 3.11, FastAPI, SQLAlchemy ORM, SQLite (dev) / PostgreSQL (prod)
- Jinja2 server-rendered HTML — no JavaScript
- Session-cookie auth (SessionMiddleware + bcrypt), role-based (resident / admin)
- CSRF protection via per-session token (secrets.compare_digest)
- Email via smtplib with STARTTLS — failures logged, never crash the request

## Where Things Live

```
society-tracker/
  app/
    main.py               — FastAPI app, middleware, mounts
    config.py             — env vars (DATABASE_URL, OVERDUE_DAYS, SMTP, SECRET_KEY)
    database.py           — SQLAlchemy engine + SessionLocal
    models.py             — User, Complaint, ComplaintStatusHistory, Notice
    auth.py               — bcrypt hash/verify, session login/logout helpers
    csrf.py               — per-session CSRF token generate + validate
    email_utils.py        — smtplib email + notify_* helpers
    shared_templates.py   — single Jinja2Templates instance shared by all routers
    routers/
      auth_routes.py      — /login, /register, /logout
      resident_routes.py  — /resident/complaints (list, new, detail)
      admin_routes.py     — /admin/dashboard, /admin/complaints, update-status, update-priority
      notice_routes.py    — /notices, /notices/new
    templates/            — Jinja2 HTML (base.html + all pages)
    static/style.css      — single-file CSS, no framework
    static/uploads/       — complaint photo uploads (UUID-named files)
  seed_admin.py           — creates default admin from env vars
  README.md               — setup, routes, schema docs
  SYSTEM_DESIGN.md        — design decisions (status-history, overdue, uploads, email)
```

## Architecture Decisions

- **DATABASE_URL must be set explicitly in workflow** — the Replit environment has a system-wide PostgreSQL DATABASE_URL; the workflow command overrides it with `sqlite:///./society_tracker.db`
- **No passlib** — uses `bcrypt` library directly (passlib 1.7.4 + bcrypt 4.x have a version conflict)
- **Single Jinja2Templates instance** (`shared_templates.py`) — enables consistent CSRF token injection across all routers
- **CSRF form field name is `csrf_token`** (not `_csrf_token`) — Pydantic/FastAPI rejects leading-underscore Form field names
- **Status transitions enforced server-side** in `STATUS_FLOW` dict — UI choices are also limited but backend validates independently

## User Preferences

_Populate as you build._

## Gotchas

- Run `seed_admin.py` once before first login — the admin account is not auto-created at startup
- Always pass `DATABASE_URL=sqlite:///...` in the workflow command; the system Postgres URL will cause a psycopg2 import error otherwise
- SMTP is optional; leave SMTP_HOST/SMTP_USER blank to skip email silently
- `OVERDUE_DAYS` env var controls the overdue threshold (default 5 days)
