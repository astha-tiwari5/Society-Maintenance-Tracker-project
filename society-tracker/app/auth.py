import bcrypt
from starlette.requests import Request
from starlette.responses import RedirectResponse
from sqlalchemy.orm import Session
from .models import User, UserRole


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def get_current_user(request: Request, db: Session) -> User | None:
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.query(User).filter(User.id == user_id).first()


def require_login(request: Request, db: Session) -> User:
    user = get_current_user(request, db)
    if not user:
        return None
    return user


def login_user(request: Request, user: User):
    request.session["user_id"] = user.id
    request.session["user_role"] = user.role


def logout_user(request: Request):
    request.session.clear()
