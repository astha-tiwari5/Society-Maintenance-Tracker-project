import os
import logging

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from .config import SECRET_KEY, ADMIN_EMAIL, ADMIN_PASSWORD, ADMIN_NAME
from .database import engine, Base, SessionLocal
from .routers import auth_routes, resident_routes, admin_routes, notice_routes

logger = logging.getLogger(__name__)

if SECRET_KEY in ("dev-secret-key-change-in-production", ""):
    logger.warning(
        "SECRET_KEY is using an insecure default value. "
        "Set SESSION_SECRET environment variable before deploying to production."
    )

Base.metadata.create_all(bind=engine)

# Auto-seed admin account on first startup (important for production deployments
# where seed_admin.py cannot be run manually)
def _seed_admin() -> None:
    from .models import User, UserRole
    from .auth import hash_password
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.role == UserRole.admin.value).first()
        if not existing:
            admin = User(
                name=ADMIN_NAME,
                email=ADMIN_EMAIL.lower().strip(),
                flat_number="",
                password_hash=hash_password(ADMIN_PASSWORD),
                role=UserRole.admin.value,
            )
            db.add(admin)
            db.commit()
            logger.info("Admin account created: %s", ADMIN_EMAIL)
    except Exception as exc:
        logger.error("Failed to seed admin: %s", exc)
    finally:
        db.close()

_seed_admin()

app = FastAPI(title="Society Maintenance Tracker")

app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)

static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

app.include_router(auth_routes.router)
app.include_router(resident_routes.router)
app.include_router(admin_routes.router)
app.include_router(notice_routes.router)


@app.get("/")
def root(request: Request):
    user_id = request.session.get("user_id")
    user_role = request.session.get("user_role")
    if not user_id:
        return RedirectResponse("/login", status_code=302)
    if user_role == "admin":
        return RedirectResponse("/admin/dashboard", status_code=302)
    return RedirectResponse("/resident/complaints", status_code=302)
