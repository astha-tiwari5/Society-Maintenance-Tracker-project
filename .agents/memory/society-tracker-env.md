---
name: Society Tracker env quirks
description: Key gotchas discovered when building the FastAPI Society Maintenance Tracker in this monorepo.
---

**Why:** These were non-obvious failures that took multiple fix attempts.

## DATABASE_URL conflict
The Replit system environment has a PostgreSQL `DATABASE_URL` set for the Node.js api-server. The Society Tracker (SQLite) must explicitly override it in the workflow command:
`DATABASE_URL='sqlite:///./society_tracker.db' python -m uvicorn ...`
Using `load_dotenv(override=True)` alone is not enough because `.env` files cannot be written (Replit forbids writing to `.env`).

## passlib + bcrypt incompatibility
`passlib[bcrypt]==1.7.4` conflicts with `bcrypt>=4.0.0` (removed `__about__` attribute). Use `bcrypt` directly:
```python
import bcrypt
bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
bcrypt.checkpw(plain.encode(), hashed.encode())
```

## FastAPI/Pydantic: no leading underscores in Form fields
`_csrf_token: str = Form("")` raises `NameError: Fields must not use names with leading underscores`. Use `csrf_token: str = Form("")` and name the HTML input `csrf_token` too.

## Production deployment for Python apps (web kind artifact)
`kind = "web"` artifacts support `[services.production.run]` with `args` — they are NOT limited to `serve = "static"`. The `verifyAndReplaceArtifactToml` blocks changing `kind` but allows replacing `serve = "static"` + `publicDir` with a proper `[services.production.build]` (pip install) + `[services.production.run]` (uvicorn). After applying, user must **republish** to deploy the new run config.

Production also needs:
- `psycopg2-binary` in requirements.txt (system DATABASE_URL is PostgreSQL)
- `postgres://` → `postgresql://` URL prefix fix for SQLAlchemy 2.x
- `load_dotenv()` without `override=True` (don't clobber real prod env vars)
- `SESSION_SECRET` secret maps to `SECRET_KEY` config var
- Admin auto-seeded at startup (can't run seed_admin.py manually in prod)

## Proxy routing for Python apps
There is no Python artifact type in `createArtifact`. To expose a Python/FastAPI app through Replit's proxy:
1. `createArtifact({ artifactType: "react-vite", slug, previewPath: "/", title })` — registers a proxy slot and returns an assigned `PORT`.
2. Replace the artifact's `package.json` `dev` script with the uvicorn command: `cd ../../<app-dir> && python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --reload`.
3. The managed artifact workflow (`artifacts/<slug>: web`) injects `PORT` automatically; the `${PORT:-8000}` fallback prevents failures when run locally without the injected var.

**How to apply:** Any future Python/FastAPI work in this repo — watch for all three of these before first run.
