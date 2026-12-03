from collections.abc import Callable
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_mysqldb, init_qdrant_collections, mongo_client, qdrant_client
from app.routers import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize Qdrant collections on startup and close DB clients on shutdown."""
    init_qdrant_collections() # Runs ONCE on server startup
    yield                     # App runs and serves requests here
    mongo_client.close()      # Runs ONCE on server shutdown
    qdrant_client.close()


app = FastAPI(
    title=settings.APP_NAME,
    description="AI Resume-to-Job Matcher & Interview Coach",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(api_router)


def _probe_service(check: Callable[[], object]) -> str:
    """Run a single dependency health probe and return 'ok' or an error label."""
    try:
        check()
        return "ok"
    except Exception as exc:
        return f"error: {type(exc).__name__}"


@app.get("/")
def root():
    return {"message": f"{settings.APP_NAME} is running", "env": settings.APP_ENV}


@app.get("/health")
def health_check(db: Session = Depends(get_mysqldb)):
    services = {
        "mysql": _probe_service(lambda: db.execute(text("SELECT 1"))),
        "mongodb": _probe_service(lambda: mongo_client.admin.command("ping")),
        "qdrant": _probe_service(lambda: qdrant_client.get_collections()),
    }
    all_healthy = all(state == "ok" for state in services.values())
    code = status.HTTP_200_OK if all_healthy else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(
        status_code=code,
        content={"status": "ok" if all_healthy else "degraded", "services": services},
    )
