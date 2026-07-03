# System Design — Society Maintenance Tracker

## 1. Complaint Status History: Append-Only Log

Every status change — including the initial creation — writes a new row to `complaint_status_history` rather than updating the complaint in-place. Each row captures `complaint_id`, `old_status`, `new_status`, `changed_by` (user FK), an optional `note`, and a `created_at` timestamp.

**Why append-only?** Overwriting a single `status` column would discard the audit trail. An append-only model gives a complete, immutable record of who changed what and when, which is critical for accountability in a shared-facilities context. The current status is always authoritative from the `complaints.status` column; the history table is additive context. Joining them is cheap, and the history table never needs to be deleted or updated — it only grows.

The initial complaint creation also writes a history row (with `old_status = NULL`, `new_status = Open`) so the timeline is complete from the moment of filing.

## 2. Overdue Detection

A complaint is considered **overdue** if:
- Its status is `Open` or `In Progress` (not `Resolved`), **and**
- `created_at < now() - OVERDUE_DAYS`

`OVERDUE_DAYS` is read from the `.env` file at startup (default: 5). The overdue threshold is computed as `datetime.utcnow() - timedelta(days=OVERDUE_DAYS)` on every request — no scheduled job or background task needed because the check is a pure timestamp comparison.

**Admin complaints list ordering:** After applying any active filters, all matching complaints are fetched, then Python-sorted so overdue items appear first (stable sort by `is_overdue DESC, created_at ASC`). Overdue rows receive a CSS class `row-overdue` and an inline `OVERDUE` red tag — styled via CSS only, no JS.

The admin dashboard stat card shows an aggregate overdue count computed with a single `COUNT` query filtered on the same predicate.

## 3. Photo Upload Handling

**Storage:** Uploaded files are written to `app/static/uploads/` on local disk and served by FastAPI's `StaticFiles` mount at `/static`. The file path stored in the database is the URL-relative path (`/static/uploads/<filename>`), so templates can use it directly in `<img src="...">`.

**Validation:** Accepted extensions are `.jpg`, `.jpeg`, and `.png` (checked server-side before writing). Files are renamed to a UUID hex string to avoid collisions and strip potentially dangerous original filenames.

**Serving:** FastAPI's `StaticFiles` middleware handles range-request and caching headers automatically. In production, a reverse proxy (nginx/Caddy) or object storage (S3) can replace this by pointing the same URL prefix to a different backend — only `photo_path` storage convention changes.

**Migration path to object storage:** Replace the local `shutil.copyfileobj` write with an S3 `put_object` call and store the full S3 URL instead of the `/static/uploads/...` path. No other application code changes.

## 4. Email Notification Flow

Two events trigger emails:

1. **Status change** — when an admin updates a complaint's status, `notify_status_change()` is called immediately after the DB commit. It emails the complaint's resident with the new status and any note.
2. **Important notice** — when an admin posts a notice with `is_important=True`, `notify_important_notice()` is called for every resident in the database (queried once, looped in Python).

**Implementation:** Both functions delegate to `send_email()` in `email_utils.py`, which uses `smtplib.SMTP` with STARTTLS. The send is wrapped in a `try/except Exception` that logs the error via Python's standard `logging` module and returns normally — email failures **never raise** to the caller and therefore never abort the HTTP response. This keeps the request lifecycle clean even if the SMTP server is unreachable.

**When SMTP is unconfigured:** `send_email()` checks `SMTP_HOST` and `SMTP_USER` at the start. If either is empty, it logs a warning and returns immediately — no connection attempt is made. This means the application runs fully in development without any SMTP configuration.
