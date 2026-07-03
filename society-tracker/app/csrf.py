import secrets
from starlette.requests import Request

CSRF_KEY = "_csrf_token"


def get_csrf_token(request: Request) -> str:
    """Return the session CSRF token, creating one if it doesn't exist yet."""
    token = request.session.get(CSRF_KEY)
    if not token:
        token = secrets.token_hex(32)
        request.session[CSRF_KEY] = token
    return token


def validate_csrf(request: Request, form_token: str) -> bool:
    """Return True only when the form token matches the session token."""
    session_token = request.session.get(CSRF_KEY)
    if not session_token or not form_token:
        return False
    return secrets.compare_digest(session_token, form_token)
