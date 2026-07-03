import os
import uuid
import shutil
from datetime import datetime
from fastapi import APIRouter, Request, Form, File, UploadFile, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, Complaint, ComplaintStatusHistory, ComplaintCategory, ComplaintPriority, ComplaintStatus, UserRole
from ..auth import get_current_user
from ..csrf import get_csrf_token, validate_csrf
from ..shared_templates import templates
from ..config import UPLOAD_DIR

router = APIRouter(prefix="/resident")

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def _require_resident(request: Request, db: Session) -> User | None:
    user = get_current_user(request, db)
    if not user or user.role != UserRole.resident.value:
        return None
    return user


@router.get("/complaints")
def list_complaints(request: Request, db: Session = Depends(get_db)):
    user = _require_resident(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    complaints = (
        db.query(Complaint)
        .filter(Complaint.resident_id == user.id)
        .order_by(Complaint.created_at.desc())
        .all()
    )
    return templates.TemplateResponse(
        "resident/complaints.html",
        {"request": request, "user": user, "complaints": complaints, "csrf_token": get_csrf_token(request)},
    )


@router.get("/complaints/new")
def new_complaint_page(request: Request, db: Session = Depends(get_db)):
    user = _require_resident(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    categories = [c.value for c in ComplaintCategory]
    error = request.query_params.get("error", "")
    return templates.TemplateResponse(
        "resident/new_complaint.html",
        {"request": request, "user": user, "categories": categories, "error": error, "csrf_token": get_csrf_token(request)},
    )


@router.post("/complaints/new")
async def new_complaint_post(
    request: Request,
    category: str = Form(...),
    description: str = Form(...),
    csrf_token: str = Form(""),
    photo: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    user = _require_resident(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    if not validate_csrf(request, csrf_token):
        return RedirectResponse("/resident/complaints/new?error=Invalid+request", status_code=302)

    # Validate category
    valid_categories = {c.value for c in ComplaintCategory}
    if category not in valid_categories:
        return RedirectResponse("/resident/complaints/new?error=Invalid+category", status_code=302)

    photo_path = None
    if photo and photo.filename:
        ext = os.path.splitext(photo.filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            return RedirectResponse(
                "/resident/complaints/new?error=Only+JPG+and+PNG+photos+are+allowed",
                status_code=302,
            )
        filename = f"{uuid.uuid4().hex}{ext}"
        dest = os.path.join(UPLOAD_DIR, filename)
        with open(dest, "wb") as f:
            shutil.copyfileobj(photo.file, f)
        photo_path = f"/static/uploads/{filename}"

    complaint = Complaint(
        resident_id=user.id,
        category=category,
        description=description.strip(),
        photo_path=photo_path,
        status=ComplaintStatus.open.value,
        priority=ComplaintPriority.medium.value,
    )
    db.add(complaint)
    db.flush()

    history = ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=None,
        new_status=ComplaintStatus.open.value,
        changed_by=user.id,
        note="Complaint raised",
    )
    db.add(history)
    db.commit()
    return RedirectResponse("/resident/complaints", status_code=302)


@router.get("/complaints/{complaint_id}")
def complaint_detail(complaint_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_resident(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    complaint = db.query(Complaint).filter(
        Complaint.id == complaint_id,
        Complaint.resident_id == user.id,
    ).first()
    if not complaint:
        return RedirectResponse("/resident/complaints", status_code=302)
    return templates.TemplateResponse(
        "resident/complaint_detail.html",
        {"request": request, "user": user, "complaint": complaint, "csrf_token": get_csrf_token(request)},
    )
