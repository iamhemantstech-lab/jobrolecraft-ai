# `app/routers/auth_route.py` — Documentation

## 1. Why This File Is Used
`app/routers/auth_route.py` exposes the public **HTTP authentication endpoints** under `/api/v1/auth` (`/register`, `/login`, `/refresh`, `/logout`). It translates HTTP requests, JSON bodies, and cookies into calls to `auth_service` and formats HTTP status codes and responses.

---

## 2. Endpoints & Helpers
- **`_issue_token_pair(user, response, db)`:** Shared helper used by both `/login` and `/refresh` to generate Access + Refresh JWTs, persist the refresh token in MySQL, and set the `HttpOnly` `refresh_token` cookie (`secure=True` automatically when `APP_ENV == "production"`).
- **`_extract_refresh_token(request_data, refresh_token_cookie)`:** Supports both API/Swagger clients (JSON body) and browser clients (`HttpOnly` cookie).
- **`POST /api/v1/auth/register`:** Creates a new user (`201 Created`) or returns `409 Conflict` if the email already exists.
- **`POST /api/v1/auth/login`:** Verifies credentials (`401` on mismatch) and returns a token pair + cookie.
- **`POST /api/v1/auth/refresh`:** Validates the refresh token, **rotates** it (revokes the old refresh token and issues a brand-new pair), and returns `Token`.
- **`POST /api/v1/auth/logout`:** Revokes the refresh token in MySQL and clears the `refresh_token` cookie.

---

## 3. Use Cases in Detail
- **Browser Apps (React/Next.js):** Automatically store and send the `HttpOnly` cookie on `/refresh` and `/logout` without exposing the refresh token to JavaScript XSS.
- **Swagger / Postman / Mobile Clients:** Read `access_token` and `refresh_token` directly from the JSON response and pass `refresh_token` in the JSON body.

---

## 4. Impact
- **Refreshing without rotating/revoking the old refresh token:** Leaves old refresh tokens reusable even after rotation, increasing risk if a token was leaked.
- **Hardcoding `secure=True` during local HTTP dev:** Prevents browsers from sending cookies on `http://localhost`; tying `secure` to `settings.APP_ENV == "production"` works seamlessly in both environments.
