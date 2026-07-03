import os
from datetime import datetime, timedelta
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..database import get_db
from ..models import (
    User, Complaint, ComplaintStatusHistory,
    ComplaintCategory, ComplaintPriority, ComplaintStatus, UserRole
)
from ..auth import get_current_user
from ..csrf import get_csrf_token, validate_csrf
from ..shared_templates import templates
from ..email_utils import notify_status_change
from ..config import OVERDUE_DAYS

router = APIRouter(prefix="/admin")

# Valid lifecycle transitions — server-side enforcement
STATUS_FLOW = {
    ComplaintStatus.open.value: [ComplaintStatus.in_progress.value],
    ComplaintStatus.in_progress.value: [ComplaintStatus.resolved.value],
    ComplaintStatus.resolved.value: [],
}

VALID_PRIORITIES = {p.value for p in ComplaintPriority}


def _require_admin(request: Request, db: Session) -> User | None:
    user = get_current_user(request, db)
    if not user or user.role != UserRole.admin.value:
        return None
    return user


@router.get("/dashboard")
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    user = _require_admin(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)

    overdue_cutoff = datetime.utcnow() - timedelta(days=OVERDUE_DAYS)

    status_counts = (
        db.query(Complaint.status, func.count(Complaint.id).label("count"))
        .group_by(Complaint.status)
        .all()
    )
    category_counts = (
        db.query(Complaint.category, func.count(Complaint.id).label("count"))
        .group_by(Complaint.category)
        .all()
    )
    overdue_count = (
        db.query(func.count(Complaint.id))
        .filter(
            Complaint.status != ComplaintStatus.resolved.value,
            Complaint.created_at < overdue_cutoff,
        )
        .scalar()
    )

    return templates.TemplateResponse(
        "admin/dashboard.html",
        {
            "request": request,
            "user": user,
            "status_counts": {row.status: row.count for row in status_counts},
            "category_counts": {row.category: row.count for row in category_counts},
            "overdue_count": overdue_count,
            "all_statuses": [s.value for s in ComplaintStatus],
            "all_categories": [c.value for c in ComplaintCategory],
            "csrf_token": get_csrf_token(request),
        },
    )


@router.get("/complaints")
def admin_complaints(
    request: Request,
    db: Session = Depends(get_db),
    status: str = "",
    category: str = "",
    date_from: str = "",
    date_to: str = "",
):
    user = _require_admin(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)

    overdue_cutoff = datetime.utcnow() - timedelta(days=OVERDUE_DAYS)

    query = db.query(Complaint)
    if status:
        query = query.filter(Complaint.status == status)
    if category:
        query = query.filter(Complaint.category == category)
    if date_from:
        try:
            query = query.filter(Complaint.created_at >= datetime.fromisoformat(date_from))
        except ValueError:
            pass
    if date_to:
        try:
            query = query.filter(Complaint.created_at <= datetime.fromisoformat(date_to) + timedelta(days=1))
        except ValueError:
            pass

    all_complaints = query.order_by(Complaint.created_at.asc()).all()

    def sort_key(c: Complaint):
        is_overdue = (
            c.status != ComplaintStatus.resolved.value
            and c.created_at < overdue_cutoff
        )
        return (0 if is_overdue else 1, c.created_at)

    all_complaints.sort(key=sort_key)

    return templates.TemplateResponse(
        "admin/complaints.html",
        {
            "request": request,
            "user": user,
            "complaints": all_complaints,
            "overdue_cutoff": overdue_cutoff,
            "filter_status": status,
            "filter_category": category,
            "filter_date_from": date_from,
            "filter_date_to": date_to,
            "all_statuses": [s.value for s in ComplaintStatus],
            "all_categories": [c.value for c in ComplaintCategory],
            "all_priorities": [p.value for p in ComplaintPriority],
            "resolved_status": ComplaintStatus.resolved.value,
            "csrf_token": get_csrf_token(request),
        },
    )


@router.get("/complaints/{complaint_id}")
def admin_complaint_detail(complaint_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_admin(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        return RedirectResponse("/admin/complaints", status_code=302)
    overdue_cutoff = datetime.utcnow() - timedelta(days=OVERDUE_DAYS)
    is_overdue = (
        complaint.status != ComplaintStatus.resolved.value
        and complaint.created_at < overdue_cutoff
    )
    next_statuses = STATUS_FLOW.get(complaint.status, [])
    return templates.TemplateResponse(
        "admin/complaint_detail.html",
        {
            "request": request,
            "user": user,
            "complaint": complaint,
            "is_overdue": is_overdue,
            "next_statuses": next_statuses,
            "all_priorities": [p.value for p in ComplaintPriority],
            "resolved_status": ComplaintStatus.resolved.value,
            "csrf_token": get_csrf_token(request),
        },
    )


@router.post("/complaints/{complaint_id}/update-status")
def update_status(
    complaint_id: int,
    request: Request,
    new_status: str = Form(...),
    note: str = Form(""),
    csrf_token: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_admin(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    if not validate_csrf(request, csrf_token):
        return RedirectResponse(f"/admin/complaints/{complaint_id}", status_code=302)

    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        return RedirectResponse("/admin/complaints", status_code=302)

    # Server-side lifecycle enforcement
    allowed_next = STATUS_FLOW.get(complaint.status, [])
    if new_status not in allowed_next:
        # Invalid transition — ignore silently (complaint is either resolved or bad input)
        return RedirectResponse(f"/admin/complaints/{complaint_id}", status_code=302)

    old_status = complaint.status
    complaint.status = new_status
    if new_status == ComplaintStatus.resolved.value:
        complaint.resolved_at = datetime.utcnow()

    history = ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=old_status,
        new_status=new_status,
        changed_by=user.id,
        note=note.strip() or None,
    )
    db.add(history)
    db.commit()

    resident = complaint.resident
    notify_status_change(
        resident_email=resident.email,
        resident_name=resident.name,
        complaint_id=complaint.id,
        new_status=new_status,
        note=note.strip() or None,
    )
    return RedirectResponse(f"/admin/complaints/{complaint_id}", status_code=302)


@router.post("/complaints/{complaint_id}/update-priority")
def update_priority(
    complaint_id: int,
    request: Request,
    priority: str = Form(...),
    csrf_token: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_admin(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    if not validate_csrf(request, csrf_token):
        return RedirectResponse(f"/admin/complaints/{complaint_id}", status_code=302)

    # Validate priority value
    if priority not in VALID_PRIORITIES:
        return RedirectResponse(f"/admin/complaints/{complaint_id}", status_code=302)

    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if complaint and complaint.status != ComplaintStatus.resolved.value:
        complaint.priority = priority
        db.commit()
    return RedirectResponse(f"/admin/complaints/{complaint_id}", status_code=302)
