from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, UserRole
from ..auth import hash_password, verify_password, login_user, logout_user, get_current_user
from ..csrf import get_csrf_token, validate_csrf
from ..shared_templates import templates

router = APIRouter()


@router.get("/login")
def login_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user:
        return RedirectResponse("/", status_code=302)
    error = request.query_params.get("error", "")
    return templates.TemplateResponse(
        "auth/login.html",
        {"request": request, "error": error, "csrf_token": get_csrf_token(request)},
    )


@router.post("/login")
def login_post(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(""),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return RedirectResponse("/login?error=Invalid+request", status_code=302)
    user = db.query(User).filter(User.email == email.lower().strip()).first()
    if not user or not verify_password(password, user.password_hash):
        return RedirectResponse("/login?error=Invalid+email+or+password", status_code=302)
    login_user(request, user)
    if user.role == UserRole.admin.value:
        return RedirectResponse("/admin/dashboard", status_code=302)
    return RedirectResponse("/resident/complaints", status_code=302)


@router.get("/register")
def register_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user:
        return RedirectResponse("/", status_code=302)
    error = request.query_params.get("error", "")
    return templates.TemplateResponse(
        "auth/register.html",
        {"request": request, "error": error, "csrf_token": get_csrf_token(request)},
    )


@router.post("/register")
def register_post(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    flat_number: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(""),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return RedirectResponse("/register?error=Invalid+request", status_code=302)
    email = email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        return RedirectResponse("/register?error=Email+already+registered", status_code=302)
    if len(password) < 6:
        return RedirectResponse("/register?error=Password+must+be+at+least+6+characters", status_code=302)
    user = User(
        name=name.strip(),
        email=email,
        flat_number=flat_number.strip(),
        password_hash=hash_password(password),
        role=UserRole.resident.value,
    )
    db.add(user)
    db.commit()
    login_user(request, user)
    return RedirectResponse("/resident/complaints", status_code=302)


@router.post("/logout")
def logout(request: Request, csrf_token: str = Form("")):
    if not validate_csrf(request, csrf_token):
        return RedirectResponse("/login", status_code=302)
    logout_user(request)
    return RedirectResponse("/login", status_code=302)
