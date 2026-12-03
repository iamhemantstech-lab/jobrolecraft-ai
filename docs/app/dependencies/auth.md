# `app/dependencies/auth.py` — Documentation

## 1. Why This File Is Used
`app/dependencies/auth.py` provides FastAPI's **`get_current_user` dependency**—the central authentication guard used by every protected endpoint in `JobRoleCraft AI` (user profile, resumes, jobs, matches, applications, mock interviews, and analytics).

---

## 2. How It Works (Step-by-Step)
1. **`security = HTTPBearer()`:** Extracts the `Authorization: Bearer <token>` header automatically (and adds the Swagger UI "Authorize" lock button).
2. **`decode_access_token(credentials.credentials)`:** Verifies JWT signature and expiration (`exp`).
3. **Token-type enforcement (`payload.get("type") != "access"`):** Rejects 7-day refresh tokens if someone tries using them as access tokens.
4. **Safe `sub` parsing (`int(raw_sub)`):** Wraps integer conversion in `try/except (TypeError, ValueError)` so malformed payloads return a clean `401 Unauthorized` instead of a `500` crash.
5. **MySQL Lookup & Active Check:** Fetches the `User` via `Depends(get_mysqldb)` and blocks deactivated accounts (`is_active == False`) with `403 Forbidden`.
6. **Returns `User`:** Injects the authenticated SQLAlchemy `User` object directly into the route handler.

---

## 3. Use Cases in Detail
- **Per-Route Protection:** `def get_me(current_user: User = Depends(get_current_user))`
- **Router-Wide Protection:** `APIRouter(..., dependencies=[Depends(get_current_user)])` protects all routes in a router automatically.
- **Multi-Tenant Isolation:** `current_user.id` feeds directly into MySQL ownership filters, MongoDB queries, and Qdrant payload filters (`user_id == current_user.id`).

---

## 4. Impact
- **Omitting `payload.get("type") != "access"`:** Refresh tokens (valid for 7 days) could be used directly on protected routes, bypassing short-lived 15-minute access token security.
- **Skipping `try/except` around `int(raw_sub)`:** A tampered or missing `"sub"` claim inside a validly signed token would trigger an unhandled `ValueError` (`500 Internal Server Error`).
- **Removing `not user.is_active` check:** Disabled users could keep calling protected endpoints until their access token expired.
