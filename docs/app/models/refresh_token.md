# `app/models/refresh_token.py` — Documentation

## 1. Why This File Is Used
Defines the **`refresh_tokens`** table in MySQL. While short-lived JWT access tokens (15 mins) are stateless, long-lived refresh tokens (7 days) are tracked in MySQL so users can **log out**, **revoke stolen tokens**, and **rotate tokens** safely.

---

## 2. Columns & Constraints
- `id`: Primary key (`Integer`, indexed).
- `user_id`: Foreign key → `users.id` (`ondelete="CASCADE"`, indexed).
- `token`: Unique JWT refresh token string (`String(500)`, `unique=True`, indexed).
- `expires_at`: Expiration timestamp (`DateTime`, required).
- `is_revoked`: Revocation flag (`Boolean`, defaults to `False`).
- `created_at`: UTC creation timestamp (`DateTime`).

---

## 3. Use Cases in Detail
- **Login (`/auth/login`):** Inserts a new `RefreshToken` row alongside returning the JWT pair.
- **Token Refresh (`/auth/refresh`):** Verifies the token's JWT signature *and* confirms `is_revoked == False` in MySQL before issuing a new access token.
- **Logout (`/auth/logout`):** Sets `is_revoked = True` so that refresh token can never be used again.

---

## 4. Impact
- **Without this table:** A 7-day refresh token could still be used to mint new access tokens even after the user clicks "Logout".
- **Missing `from app.db.mysql import Base`:** Causes `NameError: name 'Base' is not defined` on import.
- **Missing `index=True` on `token` / `user_id`:** Slows down refresh verification and logout revocation as token rows grow.
