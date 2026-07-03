import os
import logging

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from .config import SECRET_KEY
from .database import engine, Base
from .routers import auth_routes, resident_routes, admin_routes, notice_routes

logger = logging.getLogger(__name__)

if SECRET_KEY in ("dev-secret-key-change-in-production", ""):
    logger.warning(
        "SECRET_KEY is using an insecure default value. "
        "Set a strong SECRET_KEY environment variable before deploying to production."
    )

Base.metadata.create_all(bind=engine)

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
