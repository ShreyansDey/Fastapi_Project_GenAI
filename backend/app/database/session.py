from collections.abc import AsyncGenerator

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.auth import AuthenticatedUser
from app.config import settings
from app.database.models.user import User


def _async_database_url(url: str) -> str:
    """Convert standard postgresql:// URL to postgresql+psycopg:// for async SQLAlchemy."""
    if url.startswith("postgresql+psycopg://"):
        return url
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    return url


engine = create_async_engine(
    _async_database_url(settings.DATABASE_URL),
    echo=False,
    pool_pre_ping=True,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session per request."""
    async with async_session_factory() as session:
        yield session


async def ensure_user_exists(db: AsyncSession, auth_user: AuthenticatedUser) -> User:
    """Ensure a matching row exists in public.users for the authenticated Supabase user."""
    result = await db.execute(select(User).where(User.id == auth_user.id))
    user = result.scalar_one_or_none()
    if user is not None:
        return user

    user = User(
        id=auth_user.id,
        email=str(auth_user.email) if auth_user.email else f"{auth_user.id}@unknown.local",
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user
