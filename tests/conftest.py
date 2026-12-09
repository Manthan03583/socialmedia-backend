import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app import models
from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.oauth2 import create_access_token

TEST_DB_NAME = settings.test_database_name or f"{settings.database_name}_test"
SQLALCHEMY_DATABASE_URL = (
    f"postgresql+asyncpg://{settings.database_username}:{settings.database_password}"
    f"@{settings.database_hostname}:{settings.database_port}/{TEST_DB_NAME}"
)

test_engine = create_async_engine(SQLALCHEMY_DATABASE_URL, poolclass=NullPool)
TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture
async def session():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as db:
        yield db

    await test_engine.dispose()


@pytest.fixture
async def client(session):
    async def override_get_db():
        async with TestingSessionLocal() as db:
            try:
                yield db
            except Exception:
                await db.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(client):
    user_data = {"email": "user1@example.com", "password": "password123"}
    res = await client.post("/users/", json=user_data)
    assert res.status_code == 201
    new_user = res.json()
    new_user["password"] = user_data["password"]
    return new_user


@pytest.fixture
async def test_user2(client):
    user_data = {"email": "user2@example.com", "password": "password123"}
    res = await client.post("/users/", json=user_data)
    assert res.status_code == 201
    new_user = res.json()
    new_user["password"] = user_data["password"]
    return new_user


@pytest.fixture
def token(test_user):
    return create_access_token({"user_id": test_user["id"]})


@pytest.fixture
async def authorized_client(client, token):
    transport = ASGITransport(app=app)
    headers = {"Authorization": f"Bearer {token}"}
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers=headers,
    ) as ac:
        yield ac


@pytest.fixture
async def test_posts(test_user, session, test_user2):
    posts_data = [
        {
            "title": "first title",
            "content": "first content",
            "owner_id": test_user["id"],
        },
        {
            "title": "2nd title",
            "content": "2nd content",
            "owner_id": test_user["id"],
        },
        {
            "title": "3rd title",
            "content": "3rd content",
            "owner_id": test_user["id"],
        },
        {
            "title": "4th title",
            "content": "4th content",
            "owner_id": test_user2["id"],
        },
    ]
    posts = [models.Post(**post) for post in posts_data]
    session.add_all(posts)
    await session.commit()

    result = await session.execute(select(models.Post).order_by(models.Post.id))
    return list(result.scalars().all())
