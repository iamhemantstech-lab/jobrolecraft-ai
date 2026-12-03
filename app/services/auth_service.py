from datetime import datetime

from sqlalchemy.orm import Session

from app.models import RefreshToken, User
from app.schemas import UserRegister
from app.utils import decode_access_token, generate_hash_password, verify_password


def register_user(user_data: UserRegister, db: Session) -> User | None:
    """Create a new user account if the email is not already registered."""
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        return None

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password=generate_hash_password(user_data.password),
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user
    except Exception:
        db.rollback()
        raise


def authenticate_user(email: str, password: str, db: Session) -> User | None:
    """Verify email, Argon2 password hash, and active account status."""
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password):
        return None
    if not user.is_active:
        return None
    return user


def save_refresh_token(
    user_id: int,
    token: str,
    expires_at: datetime,
    db: Session,
) -> RefreshToken:
    """Persist a newly issued refresh token in MySQL for revocation tracking."""
    record = RefreshToken(
        user_id=user_id,
        token=token,
        expires_at=expires_at,
        is_revoked=False,
    )
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


def verify_refresh_token(token: str, db: Session) -> User | None:
    """Validate refresh JWT signature, type claim, MySQL revocation status, and user state."""
    payload = decode_access_token(token)
    if payload is None or payload.get("type") != "refresh":
        return None

    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        return None

    db_token = (
        db.query(RefreshToken)
        .filter(RefreshToken.token == token, RefreshToken.is_revoked == False)  # noqa: E712
        .first()
    )
    if not db_token:
        return None

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        return None
    return user


def revoke_refresh_token(token: str, db: Session) -> bool:
    """Mark a refresh token as revoked in MySQL (used on logout or rotation)."""
    db_token = db.query(RefreshToken).filter(RefreshToken.token == token).first()
    if not db_token:
        return False

    db_token.is_revoked = True
    db.commit()
    return True
