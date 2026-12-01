from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import settings
import logging

logger = logging.getLogger(__name__)

# Switch connection protocol to map directly to an asyncpg target driver endpoint
DATABASE_URL = f"postgresql+asyncpg://{settings.database_username}:{settings.database_password}@{settings.database_hostname}:{settings.database_port}/{settings.database_name}"

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_size=20,            # Maintain a clean, baseline connection reuse array
    max_overflow=10,         # Bound overflow thresholds during user spikes
    pool_timeout=30,         # Defensive session request allocation timeout boundary
    pool_recycle=1800        # Automatically recycle sockets every 30 minutes
)

async_session_pool = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

Base = declarative_base()

async def get_db_session():
    """
    FastAPI dependency injection provider for scoped asynchronous database operations.
    Guarantees absolute connection pool cleanup and transaction isolation.
    """
    async with async_session_pool() as session:
        try:
            yield session
            await session.commit()  # Automatically persist changes on execution path success
        except Exception as exc:
            logger.error(f"Transaction failure detected. Initializing atomic rollback loop. Error: {str(exc)}")
            await session.rollback()
            raise
        finally:
            await session.close()   # Enforce absolute resource teardown to prevent connection leaks
