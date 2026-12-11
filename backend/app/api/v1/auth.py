"""ibrant authentication endpoints (register, login, refresh, logout)."""
import hashlib
import secrets
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode

import httpx
from fastapi.responses import RedirectResponse
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.role import Role
from app.models.user import User
from pydantic import BaseModel, Field
from app.schemas.auth import (
    MessageResponse,
    RefreshRequest,
    TokenPair,
    OAuthExchangeRequest,
    UserLogin,
    UserRegister,
)
from app.schemas.user import UserRead
from app.core.deps import get_current_user
from typing import Annotated

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


async def _get_or_create_student_role(db: AsyncSession) -> Role:
    """Create the default student role safely when the database is first used."""
    await db.execute(
        pg_insert(Role)
        .values(name="student", description="Enroll in and learn from courses")
        .on_conflict_do_nothing(index_elements=[Role.name])
    )
    result = await db.execute(select(Role).where(Role.name == "student"))
    return result.scalar_one()


async def _issue_token_pair(db: AsyncSession, user: User) -> TokenPair:
    access_token, _, _ = create_access_token(user.id)
    refresh_token, jti, expires_at = create_refresh_token(user.id)
    db.add(RefreshToken(user_id=user.id, jti=jti, expires_at=expires_at))
    await db.commit()
    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new student account",
)
async def register(
    payload: UserRegister, db: AsyncSession = Depends(get_db)
) -> UserRead:
    existing = await db.execute(
        select(User).where(
            func.lower(User.email) == payload.email.lower(),
            User.deleted_at.is_(None),
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="email already registered",
        )

    student_role = await _get_or_create_student_role(db)
    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        roles=[student_role],
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return UserRead.model_validate(user)


@router.post("/login", response_model=TokenPair, summary="Login and receive tokens")
async def login(
    payload: UserLogin, db: AsyncSession = Depends(get_db)
) -> TokenPair:
    result = await db.execute(
        select(User).where(
            func.lower(User.email) == payload.email.lower(),
            User.deleted_at.is_(None),
        )
    )
    user = result.scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="inactive user")
    if not user.roles:
        user.roles.append(await _get_or_create_student_role(db))

    user.last_login_at = datetime.now(timezone.utc)
    return await _issue_token_pair(db, user)


@router.post(
    "/refresh",
    response_model=TokenPair,
    summary="Exchange a refresh token for a new pair (rotation)",
)
async def refresh(
    payload: RefreshRequest, db: AsyncSession = Depends(get_db)
) -> TokenPair:
    try:
        claims = decode_token(payload.refresh_token, "refresh")
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc

    result = await db.execute(
        select(RefreshToken)
        .where(RefreshToken.jti == claims["jti"])
        .with_for_update()
    )
    token_row = result.scalar_one_or_none()
    if (
        token_row is None
        or token_row.revoked_at is not None
        or str(token_row.user_id) != str(claims.get("sub"))
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="refresh token revoked or unknown",
        )
    if token_row.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="refresh token expired"
        )

    user = await db.get(User, token_row.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="user not found or inactive",
        )

    # Rotate: revoke old, issue new (single atomic commit)
    token_row.revoked_at = datetime.now(timezone.utc)
    return await _issue_token_pair(db, user)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke a refresh token (idempotent)",
)
async def logout(
    payload: RefreshRequest, db: AsyncSession = Depends(get_db)
) -> MessageResponse:
    try:
        claims = decode_token(payload.refresh_token, "refresh")
    except ValueError:
        return MessageResponse(message="logged out")

    result = await db.execute(
        select(RefreshToken).where(RefreshToken.jti == claims["jti"])
    )
    token_row = result.scalar_one_or_none()
    if token_row is not None and token_row.revoked_at is None:
        token_row.revoked_at = datetime.now(timezone.utc)
        await db.commit()
    return MessageResponse(message="logged out")

class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


@router.post(
    "/change-password",
    response_model=TokenPair,
    summary="Change password for authenticated user",
)
async def change_password(
    payload: ChangePasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TokenPair:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    current_user.password_hash = hash_password(payload.new_password)
    now = datetime.now(timezone.utc)
    active_sessions = await db.execute(
        select(RefreshToken)
        .where(
            RefreshToken.user_id == current_user.id,
            RefreshToken.revoked_at.is_(None),
        )
        .with_for_update()
    )
    for session in active_sessions.scalars().all():
        session.revoked_at = now

    # Revoke every previous device session, then issue a fresh pair for this device.
    # _issue_token_pair commits both the revocations and the new refresh token atomically.
    return await _issue_token_pair(db, current_user)

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"

GITHUB_AUTH_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"
GITHUB_EMAILS_URL = "https://api.github.com/user/emails"


async def _find_or_create_oauth_user(
    db: AsyncSession, *, provider: str, oauth_id: str, email: str, full_name: str | None
) -> User:
    result = await db.execute(
        select(User).where(
            User.oauth_provider == provider,
            User.oauth_id == oauth_id,
            User.deleted_at.is_(None),
        )
    )
    user = result.scalar_one_or_none()
    if user is not None:
        return user

    result = await db.execute(
        select(User).where(
            func.lower(User.email) == email.lower(),
            User.deleted_at.is_(None),
        )
    )
    user = result.scalar_one_or_none()
    if user is not None:
        if user.oauth_provider is None:
            user.oauth_provider = provider
            user.oauth_id = oauth_id
            await db.commit()
        return user

    student_role = await _get_or_create_student_role(db)
    user = User(
        email=email.lower(),
        password_hash=hash_password(secrets.token_urlsafe(32)),
        full_name=full_name,
        is_verified=True,
        oauth_provider=provider,
        oauth_id=oauth_id,
        roles=[student_role],
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


def _oauth_cookie_name(provider: str) -> str:
    return f"ibrant_oauth_{provider}_state"


def _oauth_start_redirect(provider: str, auth_url: str, params: dict) -> RedirectResponse:
    state = secrets.token_urlsafe(32)
    params["state"] = state
    response = RedirectResponse(f"{auth_url}?{urlencode(params)}")
    response.set_cookie(
        key=_oauth_cookie_name(provider),
        value=state,
        max_age=600,
        httponly=True,
        secure=settings.ENVIRONMENT.lower() not in {"development", "test"},
        samesite="lax",
        path="/api/v1/auth",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def _oauth_error_redirect(provider: str, error: str) -> RedirectResponse:
    response = RedirectResponse(f"{settings.FRONTEND_URL}/login?error={error}")
    response.delete_cookie(
        key=_oauth_cookie_name(provider),
        path="/api/v1/auth",
        secure=settings.ENVIRONMENT.lower() not in {"development", "test"},
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def _valid_oauth_state(request: Request, provider: str, state: str | None) -> bool:
    expected = request.cookies.get(_oauth_cookie_name(provider))
    return bool(expected and state and secrets.compare_digest(expected, state))


async def _oauth_redirect(db: AsyncSession, user: User, provider: str) -> RedirectResponse:
    # The browser receives only a short-lived, single-use code. The actual JWTs
    # are issued by /exchange after the code is redeemed over HTTPS.
    code = secrets.token_urlsafe(32)
    code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=code_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=2),
        )
    )
    await db.commit()

    response = RedirectResponse(f"{settings.FRONTEND_URL}/auth/callback?code={code}")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.delete_cookie(
        key=_oauth_cookie_name(provider),
        path="/api/v1/auth",
        secure=settings.ENVIRONMENT.lower() not in {"development", "test"},
        httponly=True,
        samesite="lax",
    )
    return response


@router.post("/exchange", response_model=TokenPair, summary="Redeem a one-time OAuth code")
async def exchange_oauth_code(
    payload: OAuthExchangeRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenPair:
    code_hash = hashlib.sha256(payload.code.encode("utf-8")).hexdigest()
    result = await db.execute(
        select(RefreshToken)
        .where(RefreshToken.jti == code_hash)
        .with_for_update()
    )
    code_row = result.scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if code_row is None or code_row.revoked_at is not None or code_row.expires_at <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OAuth code is invalid or expired")

    user = await db.get(User, code_row.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is inactive")

    code_row.revoked_at = now
    return await _issue_token_pair(db, user)


@router.get("/google", summary="Start Google OAuth")
async def google_login():
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET or not settings.GOOGLE_REDIRECT_URI:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "prompt": "select_account",
    }
    return _oauth_start_redirect("google", GOOGLE_AUTH_URL, params)


@router.get("/google/callback", summary="Google OAuth callback")
async def google_callback(
    request: Request,
    code: str,
    state: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    if not _valid_oauth_state(request, "google", state):
        return _oauth_error_redirect("google", "google_state_mismatch")

    async with httpx.AsyncClient(timeout=10) as client:
        token_res = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )
        if token_res.status_code != 200:
            return _oauth_error_redirect("google", "google_auth_failed")
        access_token = token_res.json().get("access_token")
        if not access_token:
            return _oauth_error_redirect("google", "google_auth_failed")

        info_res = await client.get(
            GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}
        )
        if info_res.status_code != 200:
            return _oauth_error_redirect("google", "google_auth_failed")
        info = info_res.json()

    email = info.get("email")
    if not email or not info.get("sub") or info.get("email_verified") is not True:
        return _oauth_error_redirect("google", "no_verified_email")

    user = await _find_or_create_oauth_user(
        db, provider="google", oauth_id=info["sub"], email=email, full_name=info.get("name")
    )
    if not user.is_active or user.deleted_at is not None:
        return _oauth_error_redirect("google", "account_inactive")
    user.last_login_at = datetime.now(timezone.utc)
    return await _oauth_redirect(db, user, "google")


@router.get("/github", summary="Start GitHub OAuth")
async def github_login():
    if not settings.GITHUB_CLIENT_ID or not settings.GITHUB_CLIENT_SECRET or not settings.GITHUB_REDIRECT_URI:
        raise HTTPException(status_code=503, detail="GitHub sign-in is not configured")
    params = {
        "client_id": settings.GITHUB_CLIENT_ID,
        "redirect_uri": settings.GITHUB_REDIRECT_URI,
        "scope": "read:user user:email",
    }
    return _oauth_start_redirect("github", GITHUB_AUTH_URL, params)


@router.get("/github/callback", summary="GitHub OAuth callback")
async def github_callback(
    request: Request,
    code: str,
    state: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    if not _valid_oauth_state(request, "github", state):
        return _oauth_error_redirect("github", "github_state_mismatch")

    async with httpx.AsyncClient(timeout=10) as client:
        token_res = await client.post(
            GITHUB_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "redirect_uri": settings.GITHUB_REDIRECT_URI,
            },
            headers={"Accept": "application/json"},
        )
        token_json = token_res.json() if token_res.status_code == 200 else {}
        access_token = token_json.get("access_token")
        if not access_token:
            return _oauth_error_redirect("github", "github_auth_failed")

        headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json"}
        user_res = await client.get(GITHUB_USER_URL, headers=headers)
        if user_res.status_code != 200:
            return _oauth_error_redirect("github", "github_auth_failed")
        gh_user = user_res.json()

        # Never trust the profile email alone: require a verified address from
        # GitHub’s email API, preferring the verified primary address.
        emails_res = await client.get(GITHUB_EMAILS_URL, headers=headers)
        if emails_res.status_code != 200:
            return _oauth_error_redirect("github", "email_verification_failed")
        verified_emails = [
            entry for entry in emails_res.json()
            if entry.get("verified") and entry.get("email")
        ]
        selected = next(
            (entry for entry in verified_emails if entry.get("primary")), None
        )
        if selected is None and verified_emails:
            selected = verified_emails[0]
        email = selected["email"] if selected else None

    if not email or not gh_user.get("id"):
        return _oauth_error_redirect("github", "no_email")

    user = await _find_or_create_oauth_user(
        db, provider="github", oauth_id=str(gh_user["id"]), email=email, full_name=gh_user.get("name")
    )
    if not user.is_active or user.deleted_at is not None:
        return _oauth_error_redirect("github", "account_inactive")
    user.last_login_at = datetime.now(timezone.utc)
    return await _oauth_redirect(db, user, "github")

