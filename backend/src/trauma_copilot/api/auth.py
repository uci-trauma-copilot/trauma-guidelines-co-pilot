"""Passcode login. A correct passcode gets a signed session cookie, and the ask routes require it.

The passcode lives in APP_PASSCODE in .env, so it never reaches the browser or the repo.
A login lasts until the user signs out or the team changes the passcode.
"""

import hashlib
import hmac
import os

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel


load_dotenv()

router = APIRouter(tags=["auth"])

SESSION_COOKIE = "tgc_session"
# Browsers cap cookie lifetime at 400 days, so this is as close to no limit as a cookie gets.
COOKIE_MAX_AGE = 400 * 24 * 60 * 60


class LoginRequest(BaseModel):
    passcode: str


def _passcode() -> str:
    return os.environ.get("APP_PASSCODE", "")


def _session_token(passcode: str) -> str:
    """The cookie value for a given passcode. It changes when the passcode changes."""
    return hmac.new(passcode.encode(), b"tgc-session", hashlib.sha256).hexdigest()


def _has_session(request: Request) -> bool:
    passcode = _passcode()
    if not passcode:
        return False
    return hmac.compare_digest(request.cookies.get(SESSION_COOKIE, ""), _session_token(passcode))


def require_session(request: Request) -> None:
    """Route dependency that turns away any request without a valid session cookie."""
    if not _has_session(request):
        raise HTTPException(status_code=401, detail="Sign in to continue.")


@router.post("/api/login", status_code=204)
def login(body: LoginRequest, request: Request, response: Response) -> None:
    passcode = _passcode()
    # No passcode configured means nobody gets in, rather than everybody.
    if not passcode or not hmac.compare_digest(body.passcode.strip().encode(), passcode.encode()):
        raise HTTPException(status_code=401, detail="Incorrect passcode.")

    response.set_cookie(
        SESSION_COOKIE,
        _session_token(passcode),
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
    )


@router.post("/api/logout", status_code=204)
def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE)


@router.get("/api/session")
def session(request: Request) -> dict[str, bool]:
    """Tells the page whether to show the login screen."""
    return {"authenticated": _has_session(request)}
