# `Dockerfile` — Documentation

## 1. Why This File Is Used
`Dockerfile` is the build recipe for the `JobRoleCraft AI` FastAPI backend container image. It ensures the Python runtime, system environment flags, and all project dependencies behave identically on your Windows machine, a teammate's laptop, or a cloud server.

---

## 2. Line-by-Line Explanation
- `FROM python:3.14-slim`: Starts from an official, lightweight Linux image containing Python 3.14 (matching your local `venv` Python `3.14.8`).
- `ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1`:
  - `PYTHONDONTWRITEBYTECODE=1` stops Python from writing `.pyc` files inside the container.
  - `PYTHONUNBUFFERED=1` forces logs (`print`, Uvicorn logs, tracebacks) to stream immediately to `docker compose logs` instead of buffering.
- `WORKDIR /code`: Sets `/code` as the root working directory inside the container so package imports like `app.main` and `app.config` resolve cleanly.
- `COPY requirements.txt .` followed by `RUN pip install --no-cache-dir -r requirements.txt`:
  - Copied **before** `./app` intentionally so Docker caches the installed packages layer. Unless `requirements.txt` changes, rebuilds skip reinstalling packages and finish in ~1 second.
  - `--no-cache-dir` keeps the final image smaller by skipping pip download cache storage.
- `COPY ./app /code/app`: Copies the FastAPI application source code into `/code/app`.
- `EXPOSE 8000` & `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`:
  - Documents port `8000` and launches Uvicorn bound to `0.0.0.0` (required so requests from outside the container can reach the server).

---

## 3. Use Cases in Detail
- **Local Development (`docker-compose.yml`):** Builds the `api` service image; `docker-compose.yml` overrides `CMD` with `--reload` and mounts `./app:/code/app` for hot reloading.
- **Production Deployment:** Can be built and pushed as a self-contained image (`docker build -t jobrolecraft-api .`) without needing local Python or `venv/` on the server.
- **Alembic & Pytest Execution:** Provides the exact Linux Python environment inside which you run `docker compose exec api alembic ...` and `docker compose exec api pytest`.

---

## 4. Impact (What Happens If Changed or Misconfigured)
- **Wrong `COPY` order (`COPY . .` before `pip install`):** Every 1-line edit in `app/*.py` invalidates Docker's cache and forces a full 30s+ `pip install` on every build.
- **Using `--host 127.0.0.1` instead of `0.0.0.0`:** Uvicorn only listens inside the container loopback; `http://localhost:8000` on Windows will fail with connection reset/refused.
- **Missing `.dockerignore`:** Docker copies local `venv/` (hundreds of MB of Windows binaries) into the Linux build context, slowing builds dramatically.
- **Windows-only packages in `requirements.txt` (e.g., `pywin32`):** Causes `pip install` inside the Linux container to fail and abort the build.
