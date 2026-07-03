from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, Notice, UserRole
from ..auth import get_current_user
from ..csrf import get_csrf_token, validate_csrf
from ..shared_templates import templates
from ..email_utils import notify_important_notice

router = APIRouter(prefix="/notices")


def _get_user(request: Request, db: Session) -> User | None:
    return get_current_user(request, db)


@router.get("")
def notice_board(request: Request, db: Session = Depends(get_db)):
    user = _get_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    important = (
        db.query(Notice)
        .filter(Notice.is_important == True)
        .order_by(Notice.created_at.desc())
        .all()
    )
    regular = (
        db.query(Notice)
        .filter(Notice.is_important == False)
        .order_by(Notice.created_at.desc())
        .all()
    )
    notices = important + regular
    return templates.TemplateResponse(
        "notices/list.html",
        {"request": request, "user": user, "notices": notices, "csrf_token": get_csrf_token(request)},
    )


@router.get("/new")
def new_notice_page(request: Request, db: Session = Depends(get_db)):
    user = _get_user(request, db)
    if not user or user.role != UserRole.admin.value:
        return RedirectResponse("/login", status_code=302)
    return templates.TemplateResponse(
        "notices/new_notice.html",
        {"request": request, "user": user, "csrf_token": get_csrf_token(request)},
    )


@router.post("/new")
def new_notice_post(
    request: Request,
    title: str = Form(...),
    body: str = Form(...),
    is_important: str = Form("off"),
    csrf_token: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _get_user(request, db)
    if not user or user.role != UserRole.admin.value:
        return RedirectResponse("/login", status_code=302)
    if not validate_csrf(request, csrf_token):
        return RedirectResponse("/notices/new", status_code=302)

    important = is_important == "on"
    notice = Notice(
        title=title.strip(),
        body=body.strip(),
        is_important=important,
        posted_by=user.id,
    )
    db.add(notice)
    db.commit()

    if important:
        residents = db.query(User).filter(User.role == UserRole.resident.value).all()
        for resident in residents:
            notify_important_notice(
                resident_email=resident.email,
                resident_name=resident.name,
                notice_title=notice.title,
                notice_body=notice.body,
            )

    return RedirectResponse("/notices", status_code=302)
