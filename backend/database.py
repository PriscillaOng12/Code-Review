"""Database connection and ORM setup.

This module exposes a SQLAlchemy async engine and session generator.
It uses the connection string defined in :mod:`config`. The engine
leverages asyncpg for high performance asynchronous database access.
When using FastAPI with Vercel or other serverless platforms the
engine is lazily initialised to avoid unnecessary connections on cold
starts.
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from .config import get_settings

# Initialise the async engine based on the connection string
settings = get_settings()
DATABASE_URL = settings.POSTGRES_DSN

engine = create_async_engine(DATABASE_URL, pool_pre_ping=True, echo=False)

async_session_factory = sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield a new SQLAlchemy AsyncSession.

    This dependency can be used with FastAPI's dependency injection
    system. It ensures that sessions are correctly closed even when
    requests fail.
    """
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()