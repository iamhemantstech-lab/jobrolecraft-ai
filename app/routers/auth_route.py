from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_mysqldb
from app.models import User
from app.schemas import (
    RefreshTokenRequest,
    RegisterResponse,
    Token,
    UserLogin,
    UserRegister,
)
from app.services import (
    authenticate_user,
    register_user,
    revoke_refresh_token,
    save_refresh_token,
    verify_refresh_token,
)
from app.utils import create_access_token, create_refresh_token

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _issue_token_pair(user: User, response: Response, db: Session) -> dict[str, str]:
    """Generate access/refresh JWTs, persist refresh token in MySQL, and set HttpOnly cookie."""
    token_data = {"sub": str(user.id), "email": user.email}
    access_token = create_access_token(data=token_data)
    refresh_token, expires_at = create_refresh_token(data=token_data)

    save_refresh_token(user.id, refresh_token, expires_at, db)

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.APP_ENV == "production",
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


def _extract_refresh_token(
    request_data: RefreshTokenRequest | None,
    refresh_token_cookie: str | None,
) -> str | None:
    """Read refresh token from JSON body first, falling back to HttpOnly cookie."""
    if request_data and request_data.refresh_token:
        return request_data.refresh_token
    return refresh_token_cookie


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserRegister, db: Session = Depends(get_mysqldb)):
    new_user = register_user(user_data, db)
    if new_user is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )
    return {"message": "User registered successfully", "user": new_user}


@router.post("/login", response_model=Token)
def login(user_data: UserLogin, response: Response, db: Session = Depends(get_mysqldb)):
    user = authenticate_user(user_data.email, user_data.password, db)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _issue_token_pair(user, response, db)


@router.post("/refresh", response_model=Token)
def refresh_tokens(
    response: Response,
    request_data: RefreshTokenRequest | None = None,
    refresh_token_cookie: str | None = Cookie(default=None, alias="refresh_token"),
    db: Session = Depends(get_mysqldb),
):
    token = _extract_refresh_token(request_data, refresh_token_cookie)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = verify_refresh_token(token, db)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid, expired, or revoked refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Rotate refresh token: revoke old one and issue a fresh pair
    revoke_refresh_token(token, db)
    return _issue_token_pair(user, response, db)


@router.post("/logout")
def logout(
    response: Response,
    request_data: RefreshTokenRequest | None = None,
    refresh_token_cookie: str | None = Cookie(default=None, alias="refresh_token"),
    db: Session = Depends(get_mysqldb),
):
    token = _extract_refresh_token(request_data, refresh_token_cookie)
    if token:
        revoke_refresh_token(token, db)

    response.delete_cookie(key="refresh_token")
    return {"message": "Logged out successfully"}
