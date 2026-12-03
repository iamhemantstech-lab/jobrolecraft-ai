# `app/schemas/auth.py` — Documentation

## 1. Why This File Is Used
`app/schemas/auth.py` defines the **Pydantic request and response models** for user registration, login, token responses, and profile output. These schemas validate incoming JSON payloads automatically and strip sensitive fields (like password hashes) before sending responses back to clients.

---

## 2. Schemas Defined
- **`UserRegister`:** Validates `name` (2–100 chars), `email` (`EmailStr`), and `password` (6–150 chars) on `POST /auth/register`.
- **`UserLogin`:** Validates `email` and `password` on `POST /auth/login`.
- **`UserResponse`:** Safe public representation of `User` (`id`, `name`, `email`, `is_active`, `created_at`). Sets `ConfigDict(from_attributes=True)` so Pydantic can serialize SQLAlchemy `User` objects directly—**omitting `password`**.
- **`RegisterResponse`:** Wraps a confirmation `message` and nested `UserResponse`.
- **`Token`:** Standard OAuth2 Bearer response (`access_token`, `refresh_token`, `token_type="bearer"`).
- **`RefreshTokenRequest`:** Optional body `{ "refresh_token": "..." }` for `POST /auth/refresh` / `/logout` (supports mobile/Swagger clients alongside HttpOnly cookies).

---

## 3. Use Cases in Detail
- **Automatic HTTP `422` Validation:** Invalid email formats or short passwords are rejected before hitting services or MySQL.
- **Secret Filtering (`response_model=UserResponse`):** Guarantees the Argon2 password hash is never accidentally serialized in API JSON responses.
- **OpenAPI / Swagger Docs:** Powers interactive request/response examples at `/docs`.

---

## 4. Impact
- **Returning SQLAlchemy `User` without `response_model=UserResponse`:** Exposes the hashed `password` field in HTTP responses.
- **Forgetting `from_attributes=True` on `UserResponse`:** Raises `ValidationError` when returning a SQLAlchemy ORM object from a FastAPI route.
