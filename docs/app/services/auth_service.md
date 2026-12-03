# `app/services/auth_service.py` — Documentation

## 1. Why This File Is Used
`app/services/auth_service.py` isolates all **authentication business logic and MySQL database operations** from the HTTP router layer. Keeping database transactions, password checks, and token revocation logic inside services keeps routers thin and makes auth logic easy to unit test.

---

## 2. Functions Implemented
- **`register_user(user_data, db)`:** Checks for duplicate email (`returns None`), hashes password via Argon2 (`generate_hash_password`), inserts `User`, and rolls back cleanly on DB exceptions.
- **`authenticate_user(email, password, db)`:** Looks up user by email, verifies password hash (`verify_password`), and ensures `is_active` is `True`.
- **`save_refresh_token(user_id, token, expires_at, db)`:** Saves issued refresh tokens to MySQL `refresh_tokens` so sessions can be tracked and revoked.
- **`verify_refresh_token(token, db)`:** Performs a 4-step check:
  1. Verifies JWT signature & expiration (`decode_access_token`).
  2. Ensures `"type" == "refresh"` (rejects access tokens).
  3. Confirms the token exists in MySQL with `is_revoked == False`.
  4. Confirms the linked `User` still exists and `is_active == True`.
- **`revoke_refresh_token(token, db)`:** Sets `is_revoked = True` in MySQL on logout or token rotation.

---

## 3. Use Cases in Detail
- **Registration (`POST /auth/register`):** Prevents duplicate accounts and protects raw passwords.
- **Login (`POST /auth/login`):** Validates credentials and records the refresh session in MySQL.
- **Token Refresh (`POST /auth/refresh`):** Verifies the refresh token wasn't logged out/revoked before issuing new tokens.
- **Logout (`POST /auth/logout`):** Invalidates the refresh token in MySQL immediately.

---

## 4. Impact
- **Skipping `db.rollback()` in `except`:** Leaves the SQLAlchemy session in a broken pending-rollback state if an `IntegrityError` or connection error occurs.
- **Checking only JWT signature without checking MySQL `refresh_tokens`:** Logged-out or stolen refresh tokens would remain usable until their 7-day expiration.
- **Mixing `HTTPException` inside services:** Ties business logic to FastAPI HTTP responses instead of letting routers decide HTTP status codes.
