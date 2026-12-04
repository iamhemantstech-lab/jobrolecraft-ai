from fastapi import APIRouter

from .analytics_route import router as analytics_router
from .application_route import router as application_router
from .auth_route import router as auth_router
from .interview_route import router as interview_router
from .job_route import router as job_router
from .match_route import router as match_router
from .resume_route import router as resume_router
from .user_route import router as user_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(user_router)
api_router.include_router(resume_router)
api_router.include_router(job_router)
api_router.include_router(match_router)
api_router.include_router(application_router)
api_router.include_router(analytics_router)
api_router.include_router(interview_router)

__all__ = ["api_router"]
