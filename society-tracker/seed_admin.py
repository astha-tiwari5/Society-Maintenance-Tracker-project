#!/usr/bin/env python3
"""
Seed script — creates the default admin user.
Run once after first launch:
    cd society-tracker && python seed_admin.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal, engine, Base
from app.models import User, UserRole
from app.auth import hash_password
from app.config import ADMIN_EMAIL, ADMIN_PASSWORD, ADMIN_NAME

Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    existing = db.query(User).filter(User.email == ADMIN_EMAIL).first()
    if existing:
        print(f"Admin user already exists: {ADMIN_EMAIL}")
    else:
        admin = User(
            name=ADMIN_NAME,
            email=ADMIN_EMAIL,
            password_hash=hash_password(ADMIN_PASSWORD),
            role=UserRole.admin.value,
            flat_number=None,
        )
        db.add(admin)
        db.commit()
        print(f"Admin user created: {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
        print("IMPORTANT: Change the password after first login!")
finally:
    db.close()
