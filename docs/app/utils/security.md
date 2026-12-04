# `app/utils/security.py` — Documentation

## 1. Why This File Is Used
`app/utils/security.py` centralizes all cryptographic operations: **Argon2 password hashing** and **JWT (JSON Web Token) generation and verification**. Keeping these in one utility module ensures consistent hashing algorithms, secret keys, and token claims across auth services and route guards.

---

## 2. Key Functions
- **`generate_hash_password(password)` / `verify_password(plain_password, hashed_password)`:**
  - Uses `pwdlib.PasswordHash.recommended()` (Argon2) to hash passwords before saving to MySQL and verify them safely during login.
- **`_create_token(data, expires_delta, token_type)`:**
  - Shared internal helper that copies `data`, attaches `exp` (UTC expiration), `type` (`"access"` or `"refresh"`), and a unique `jti` (`uuid4().hex` so tokens issued within the same second never collide in MySQL), then signs the JWT with `settings.JWT_SECRET_KEY` + `settings.JWT_ALGORITHM`.
- **`create_access_token(data)`:**
  - Issues a short-lived token (`ACCESS_TOKEN_EXPIRE_MINUTES`, default 15 mins) with `"type": "access"`.
- **`create_refresh_token(data)`:**
  - Issues a long-lived token (`REFRESH_TOKEN_EXPIRE_DAYS`, default 7 days) with `"type": "refresh"` and returns `(token, expiry_time)` so MySQL can store the exact expiry.
- **`decode_access_token(token)`:**
  - Verifies signature and expiration with `jwt.decode`; catches any `jwt.PyJWTError` and returns `None` cleanly instead of crashing.

---

## 3. Use Cases in Detail
- **Registration:** `generate_hash_password` ensures plain-text passwords never touch MySQL.
- **Login & Refresh:** `verify_password` validates credentials; `create_access_token` and `create_refresh_token` mint the JWT pair.
- **Route Protection (`get_current_user`) & Refresh Validation:** `decode_access_token` verifies token integrity, while `"type"` prevents a refresh token from being misused as an access token (or vice versa).

---

## 4. Impact
- **Missing `"type"` claim:** A 7-day refresh token could be passed in an `Authorization: Bearer` header to bypass the 15-minute access token lifetime.
- **Weak/empty `JWT_SECRET_KEY`:** Allows attackers to forge valid JWTs for any `user_id`.
- **Using naive `datetime.now()` instead of `timezone.utc`:** Causes JWT expiry mismatches across Docker container timezones.
