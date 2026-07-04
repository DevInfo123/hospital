from fastapi import Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.middleware.cors import CORSMiddleware
from fastapi_limiter import FastAPILimiter

from src.setup import redis
from src.setup.database import async_engine, metadata, logger
from src.start import StartApp
from src.setup.setting import settings
from src.utils.service_permissions import bootstrap_permissions
import src.events  # noqa: registers the audit-trail change listeners
import src.schedules  # noqa: registers the (opt-in) backup schedule

if settings.DEBUG_MODE:
    redis_url = f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}"
else:
    redis_url = f"redis://{settings.REDIS_USERNAME}:{settings.REDIS_PASSWORD}@{settings.REDIS_HOST}:{settings.REDIS_PORT}"

limiter = Limiter(key_func=get_remote_address, storage_uri=redis_url)

app = StartApp()
app.debug = False

app.add_middleware(
    CORSMiddleware, allow_headers=["*"], allow_origins=["*"], allow_methods=["*"]
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.on_event("startup")
async def startup():
    app.log_incoming_message(f"Initializing {settings.DB_NAME} database connection...")
    try:
        async with async_engine.begin() as conn:
            await conn.run_sync(metadata.create_all)
        app.log_incoming_message(f"{settings.DB_NAME} database connected successfully.")
    except Exception as e:
        app.log_incoming_message(f"Database connection failed: {e}")
        raise

    # Formerly each service published its permission catalog over RabbitMQ at
    # startup; now it's a direct, in-process registration for all 3 domains.
    await bootstrap_permissions()

    redis_connection = redis.from_url(redis_url, encoding="utf8")
    await FastAPILimiter.init(redis_connection)


@app.on_event("shutdown")
async def shutdown():
    await async_engine.dispose()
    logger.info("Database connection closed.")


from src.api import ldap, users, inventory

app.include_router(ldap.router)
app.include_router(users.router)
app.include_router(inventory.router)


@app.get("/")
def home(request: Request):
    return {
        "title": "MUST Backend (identity/HR + hospital operations + workflow/audit) Works",
    }
