from contextlib import asynccontextmanager
from logging import getLogger

from sqlalchemy import MetaData, String
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

from src.setup.setting import settings

logger = getLogger(__name__)
metadata = MetaData()


# Every model across all 3 domains was originally written against Postgres,
# where a bare `Column(String, ...)` (no length) is valid (unbounded
# varchar). MySQL requires a length on VARCHAR. Rather than touching every
# one of the hundreds of length-less String columns, give them a sensible
# default length only when compiling DDL for MySQL.
@compiles(String, 'mysql')
def _default_varchar_length_for_mysql(type_, compiler, **kw):
    if type_.length is None:
        type_ = String(255)
    return compiler.visit_VARCHAR(type_, **kw)

# Previously each of the 3 services capped its own pool so that
# 3 services x (pool_size + max_overflow) stayed under Postgres
# max_connections. Now there's a single process/pool against one DB.
async_engine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_recycle=1800,
)

logger.info(f"Connecting to the database at {settings.DB_SERVER}:{settings.DB_PORT}/{settings.DB_NAME}")

AsyncSessionLocal = sessionmaker(
    bind=async_engine,
    expire_on_commit=False,
    autoflush=False,
    class_=AsyncSession,
)


@asynccontextmanager
async def async_session_scope():
    """Provide an async transactional scope around a series of operations."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            logger.exception("Session rollback because of exception")
            await session.rollback()
            raise


async def test_connection():
    async with async_engine.begin() as conn:
        await conn.run_sync(metadata.create_all)
        logger.info("Database connected successfully!")
