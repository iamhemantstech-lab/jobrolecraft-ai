# `app/models/user.py` — Documentation

## 1. Why This File Is Used
Defines the SQLAlchemy ORM model for the **`users`** table in MySQL. It is the root identity table of `JobRoleCraft AI`; every resume, job posting, refresh token, application, and mock interview session belongs to a `User`.

---

## 2. Columns & Constraints
- `id`: Primary key (`Integer`, indexed).
- `name`: User's full name (`String(100)`, required).
- `email`: Unique login identifier (`String(200)`, `unique=True`, indexed, required).
- `password`: Argon2 hashed password (`String(300)`, required—never stores plain text).
- `is_active`: Soft enable/disable flag (`Boolean`, defaults to `True`).
- `created_at`: UTC timestamp (`DateTime`, auto-populated).

---

## 3. Use Cases in Detail
- **Registration & Login (`auth`):** Checking email uniqueness, storing Argon2 password hashes, and verifying credentials.
- **Auth Guard (`get_current_user`):** Loading the authenticated user from JWT `"sub"` (`user.id`) and rejecting disabled accounts (`is_active == False`).
- **Multi-User Isolation:** `user.id` is passed into Qdrant payload filters (`user_id == current_user.id`) and MongoDB queries so users only see their own data.

---

## 4. Impact
- **Missing `__tablename__` (or typo like `__tablename` without trailing `__`):** SQLAlchemy raises `InvalidRequestError` and Alembic cannot detect the table.
- **Removing `unique=True` or `index=True` on `email`:** Allows duplicate accounts for the same email and slows down every login lookup.
- **Deleting a `User` row:** Because all child tables use `ForeignKey("users.id", ondelete="CASCADE")`, deleting a user automatically cascades cleanup to their relational records in MySQL.
