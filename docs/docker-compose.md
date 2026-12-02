# `docker-compose.yml` — Documentation

## 1. Why This File Is Used
`docker-compose.yml` orchestrates the entire multi-container infrastructure (`mysql`, `mongo`, `qdrant`, and `api`) with a single command (`docker compose up`). Instead of manually installing and configuring three different databases on Windows, every service runs in isolation on a shared Docker network with persistent storage and startup ordering.

---

## 2. Services & Key Configuration
1. **`mysql` (`mysql:8.0`)**
   - Container name: `jobrolecraft_mysql`
   - Reads `MYSQL_ROOT_PASSWORD`, `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD` from `.env`.
   - Port mapping `"3307:3306"`: Exposes MySQL to your Windows host on `3307` (avoiding collision with local Windows MySQL on `3306`), while containers inside Docker still connect on `mysql:3306`.
   - Healthcheck (`mysqladmin ping`): Signals when MySQL has finished initializing and is ready to accept connections.
2. **`mongo` (`mongo:latest`)**
   - Container name: `jobrolecraft_mongo`, mapped on `27017:27017`.
   - Healthcheck (`mongosh --eval "db.adminCommand('ping')"`): Confirms MongoDB is accepting commands.
3. **`qdrant` (`qdrant/qdrant:latest`)**
   - Container name: `jobrolecraft_qdrant`, mapped on `6333:6333` (HTTP REST + Web Dashboard) and `6334:6334` (gRPC).
4. **`api` (`build: .`)**
   - Container name: `jobrolecraft_api`, mapped on `8000:8000`.
   - `env_file: .env`: Injects environment variables into the container at runtime.
   - `volumes: ./app:/code/app`: Mounts local code into the container for live hot-reloading (`--reload`).
   - `depends_on`: Delays starting `api` until `mysql` and `mongo` pass their healthchecks (`service_healthy`) and `qdrant` has started.

### Named Volumes (`mysql_data`, `mongo_data`, `qdrant_data`)
- Persist all MySQL rows, MongoDB documents, and Qdrant vectors across `docker compose down` / container restarts.

---

## 3. Use Cases in Detail
- **One-Command Onboarding:** Any developer (or interviewer) clones the repo, creates `.env`, and runs `docker compose up --build` to launch the full 4-service stack.
- **Internal Service Discovery:** Docker Compose creates an internal DNS network where containers reach each other by service name (`mysql`, `mongo`, `qdrant`).
- **Running Admin Commands Inside the Stack:** Run migrations (`docker compose exec api alembic upgrade head`) or tests (`docker compose exec api pytest`) inside the exact runtime environment.

---

## 4. Impact (What Happens If Changed or Misconfigured)
- **Removing `depends_on` health conditions:** `api` boots faster than MySQL (`mysql:8.0` takes several seconds on first init), causing startup failures when `lifespan` or migrations run immediately.
- **Using `localhost` in `.env` inside Docker:** Inside the `api` container, `localhost` refers to the `api` container itself—NOT `mysql`, `mongo`, or `qdrant`—causing connection refused errors.
- **Running `docker compose down -v`:** The `-v` flag **deletes** `mysql_data`, `mongo_data`, and `qdrant_data`, wiping all databases cleanly (useful for fresh cold-start tests, dangerous if done accidentally).
- **Port conflicts on host (`3306`, `27017`, `6333`, `8000`):** Any host service already using one of these ports blocks the container from binding until you change the left-hand host port (as we did with `3307:3306`).
