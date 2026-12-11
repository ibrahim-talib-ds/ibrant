import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings

from app.api.v1 import (
    auth,
    users,
    marketplace,
    orders,
    courses,
    notifications,
    certificates,
    downloads,
    instructor_applications,
    health,
    messages as public_messages,
    projects,
    ai_build,
    exercise_submissions,
)
from app.api.v1.admin import (
    course_ai as admin_course_ai,
    categories as admin_categories,
    courses as admin_courses,
    marketplace as admin_marketplace,
    orders as admin_orders,
    settings as admin_settings,
    ai_providers as admin_ai_providers,
    apinex as admin_apinex,
    notifications as admin_notifications,
    users as admin_users,
    messages as admin_messages,
    exercise_submissions as admin_exercise_submissions,
)

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Resume persisted build tasks after an API process restart."""
    dispatcher = None
    try:
        recovered = await ai_build.recover_interrupted_build_tasks()
        if recovered:
            logger.info("Queued %s interrupted AI build task(s) for recovery", recovered)
    except Exception:
        # A database outage should not prevent the API from starting. The next
        # poll can recover durable tasks once the database is available.
        logger.exception("Could not recover interrupted AI build tasks during startup")

    async def queue_poller():
        while True:
            try:
                await ai_build.dispatch_due_build_tasks()
            except Exception:
                logger.exception("ibrant build queue polling failed; it will retry")
            await asyncio.sleep(15)

    dispatcher = asyncio.create_task(queue_poller())
    yield
    if dispatcher:
        dispatcher.cancel()
        try:
            await dispatcher
        except asyncio.CancelledError:
            pass


app = FastAPI(title="ibrant API", lifespan=lifespan)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")

    forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",", 1)[0].strip()
    if request.url.scheme == "https" or forwarded_proto == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")

    if request.url.path in {
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/exchange",
        "/api/v1/auth/change-password",
    }:
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# Public Routes
app.include_router(health.router, tags=["health"])  # Root health check for monitoring
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(auth.router, prefix="/api/v1", tags=["auth"])
app.include_router(users.router, prefix="/api/v1", tags=["users"])
app.include_router(marketplace.router, prefix="/api/v1", tags=["marketplace"])
app.include_router(orders.router, prefix="/api/v1", tags=["orders"])
from app.translation.router import router as translate_router
app.include_router(translate_router)
app.include_router(courses.router, prefix="/api/v1", tags=["courses"])
app.include_router(courses.my_router, prefix="/api/v1", tags=["my-courses"])
app.include_router(notifications.router, prefix="/api/v1", tags=["notifications"])
app.include_router(certificates.router, prefix="/api/v1", tags=["certificates"])
app.include_router(certificates.my_router, prefix="/api/v1", tags=["my-certificates"])
app.include_router(downloads.router, prefix="/api/v1", tags=["downloads"])
app.include_router(instructor_applications.router, prefix="/api/v1", tags=["instructor-applications"])
app.include_router(public_messages.router, prefix="/api/v1", tags=["messages"])
app.include_router(projects.router, prefix="/api/v1", tags=["build-projects"])
app.include_router(ai_build.router, prefix="/api/v1", tags=["ai-build"])
app.include_router(exercise_submissions.router, prefix="/api/v1", tags=["exercise-submissions"])

# Admin Routes
app.include_router(admin_categories.router, prefix="/api/v1", tags=["admin:categories"])
app.include_router(admin_courses.router, prefix="/api/v1", tags=["admin:courses"])
app.include_router(admin_course_ai.router, prefix="/api/v1", tags=["admin:course-ai"])
app.include_router(admin_marketplace.router, prefix="/api/v1", tags=["admin:marketplace"])
app.include_router(admin_orders.router, prefix="/api/v1", tags=["admin:orders"])
app.include_router(admin_settings.router, prefix="/api/v1", tags=["admin:settings"])
app.include_router(admin_ai_providers.router, prefix="/api/v1", tags=["admin:ai-providers"])
app.include_router(admin_apinex.router, prefix="/api/v1", tags=["admin:ai-providers:apinex"])
app.include_router(admin_notifications.router, prefix="/api/v1", tags=["admin:notifications"])
app.include_router(admin_users.router, prefix="/api/v1", tags=["admin:users"])
app.include_router(admin_messages.router, prefix="/api/v1", tags=["admin:messages"])
app.include_router(admin_exercise_submissions.router, prefix="/api/v1", tags=["admin:exercise-submissions"])

@app.get("/")
async def root():
    return {"message": "ibrant API", "docs": "/docs"}
