import jwt
import pytest

from app import schema
from app.config import settings


async def test_root(client):
    res = await client.get("/")
    assert res.status_code == 200
    assert res.json() == {"message": "Social Media API"}


async def test_create_user(client):
    res = await client.post(
        "/users/",
        json={"email": "newuser@example.com", "password": "password123"},
    )
    assert res.status_code == 201
    new_user = schema.UserOut(**res.json())
    assert new_user.email == "newuser@example.com"


async def test_create_duplicate_user(client, test_user):
    res = await client.post(
        "/users/",
        json={"email": test_user["email"], "password": "password123"},
    )
    assert res.status_code == 409


async def test_get_user(client, test_user):
    res = await client.get(f"/users/{test_user['id']}")
    assert res.status_code == 200
    fetched = schema.UserOut(**res.json())
    assert fetched.id == test_user["id"]
    assert fetched.email == test_user["email"]


async def test_get_user_not_found(client):
    res = await client.get("/users/999999")
    assert res.status_code == 404


async def test_login_user(client, test_user):
    res = await client.post(
        "/login",
        data={"username": test_user["email"], "password": test_user["password"]},
    )
    assert res.status_code == 200
    login_res = schema.Token(**res.json())
    payload = jwt.decode(
        login_res.access_token,
        settings.secret_key,
        algorithms=[settings.algorithm],
    )
    assert payload.get("user_id") == test_user["id"]
    assert login_res.token_type == "bearer"


@pytest.mark.parametrize(
    "email, password, status_code",
    [
        ("wrongemail@example.com", "password123", 403),
        ("TEST_USER_EMAIL", "wrongpassword", 403),
        ("wrongemail@example.com", "wrongpassword", 403),
        (None, "password123", 422),
        ("TEST_USER_EMAIL", None, 422),
    ],
)
async def test_incorrect_login(test_user, client, email, password, status_code):
    login_data = {}
    if email is not None:
        login_data["username"] = test_user["email"] if email == "TEST_USER_EMAIL" else email
    if password is not None:
        login_data["password"] = password

    res = await client.post("/login", data=login_data)
    assert res.status_code == status_code
