from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum as pyenum
from .database import Base


class UserRole(str, pyenum.Enum):
    resident = "resident"
    admin = "admin"


class ComplaintStatus(str, pyenum.Enum):
    open = "Open"
    in_progress = "In Progress"
    resolved = "Resolved"


class ComplaintPriority(str, pyenum.Enum):
    low = "Low"
    medium = "Medium"
    high = "High"


class ComplaintCategory(str, pyenum.Enum):
    plumbing = "Plumbing"
    electrical = "Electrical"
    cleaning = "Cleaning"
    security = "Security"
    parking = "Parking"
    other = "Other"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, nullable=False, index=True)
    password_hash = Column(String(300), nullable=False)
    role = Column(String(20), nullable=False, default=UserRole.resident.value)
    flat_number = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    complaints = relationship("Complaint", back_populates="resident", foreign_keys="Complaint.resident_id")
    status_changes = relationship("ComplaintStatusHistory", back_populates="changed_by_user")
    notices = relationship("Notice", back_populates="posted_by_user")


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    resident_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    category = Column(String(50), nullable=False)
    description = Column(Text, nullable=False)
    photo_path = Column(String(500), nullable=True)
    status = Column(String(30), nullable=False, default=ComplaintStatus.open.value)
    priority = Column(String(20), nullable=False, default=ComplaintPriority.medium.value)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    resident = relationship("User", back_populates="complaints", foreign_keys=[resident_id])
    status_history = relationship("ComplaintStatusHistory", back_populates="complaint", order_by="ComplaintStatusHistory.created_at")


class ComplaintStatusHistory(Base):
    __tablename__ = "complaint_status_history"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=False)
    old_status = Column(String(30), nullable=True)
    new_status = Column(String(30), nullable=False)
    changed_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="status_history")
    changed_by_user = relationship("User", back_populates="status_changes")


class Notice(Base):
    __tablename__ = "notices"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    body = Column(Text, nullable=False)
    is_important = Column(Boolean, default=False)
    posted_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    posted_by_user = relationship("User", back_populates="notices")
