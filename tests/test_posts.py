import pytest

from app import models, schema


async def test_get_all_posts(authorized_client, test_posts):
    res = await authorized_client.get("/posts/")
    assert res.status_code == 200

    posts_list = [schema.PostOut(**post) for post in res.json()]
    assert len(posts_list) == len(test_posts)
    assert posts_list[0].Post.id == test_posts[0].id
    assert posts_list[0].votes == 0


async def test_get_posts_with_vote_count(authorized_client, test_posts, session, test_user):
    session.add(models.Vote(post_id=test_posts[0].id, user_id=test_user["id"]))
    await session.commit()

    res = await authorized_client.get("/posts/")
    assert res.status_code == 200
    posts_list = [schema.PostOut(**post) for post in res.json()]
    by_id = {item.Post.id: item.votes for item in posts_list}
    assert by_id[test_posts[0].id] == 1
    assert by_id[test_posts[1].id] == 0


async def test_get_posts_search_and_pagination(authorized_client, test_posts):
    res = await authorized_client.get("/posts/?search=2nd&limit=1&skip=0")
    assert res.status_code == 200
    posts_list = [schema.PostOut(**post) for post in res.json()]
    assert len(posts_list) == 1
    assert posts_list[0].Post.id == test_posts[1].id


async def test_unauthorized_user_get_all_posts(client, test_posts):
    res = await client.get("/posts/")
    assert res.status_code == 401


async def test_unauthorized_user_get_one_post(client, test_posts):
    res = await client.get(f"/posts/{test_posts[0].id}")
    assert res.status_code == 401


async def test_get_one_post_not_exist(authorized_client, test_posts):
    res = await authorized_client.get("/posts/8888")
    assert res.status_code == 404


async def test_get_one_post(authorized_client, test_posts, session, test_user):
    session.add(models.Vote(post_id=test_posts[0].id, user_id=test_user["id"]))
    await session.commit()

    res = await authorized_client.get(f"/posts/{test_posts[0].id}")
    assert res.status_code == 200
    post = schema.PostOut(**res.json())
    assert post.Post.id == test_posts[0].id
    assert post.Post.content == test_posts[0].content
    assert post.votes == 1


@pytest.mark.parametrize(
    "title, content, published",
    [
        ("awesome new title", "awesome new content", True),
        ("favorite new pizza", "I love paneer", False),
        ("tallest skyscraper", "wahoo", True),
    ],
)
async def test_create_post(
    authorized_client,
    test_user,
    test_posts,
    title,
    content,
    published,
):
    res = await authorized_client.post(
        "/posts/",
        json={"title": title, "content": content, "published": published},
    )
    assert res.status_code == 201
    created_post = schema.Post(**res.json())
    assert created_post.title == title
    assert created_post.content == content
    assert created_post.published == published
    assert created_post.owner_id == test_user["id"]
    assert created_post.owner.email == test_user["email"]


async def test_create_post_default_published_true(
    authorized_client,
    test_user,
    test_posts,
):
    res = await authorized_client.post(
        "/posts/",
        json={"title": "arbitrary title", "content": "content"},
    )
    assert res.status_code == 201
    created_post = schema.Post(**res.json())
    assert created_post.title == "arbitrary title"
    assert created_post.content == "content"
    assert created_post.published is True
    assert created_post.owner_id == test_user["id"]


async def test_unauthorized_user_create_post(client, test_user, test_posts):
    res = await client.post(
        "/posts/",
        json={"title": "arbitrary title", "content": "content"},
    )
    assert res.status_code == 401


async def test_unauthorized_user_delete_post(client, test_user, test_posts):
    res = await client.delete(f"/posts/{test_posts[0].id}")
    assert res.status_code == 401


async def test_delete_post_success(authorized_client, test_user, test_posts):
    res = await authorized_client.delete(f"/posts/{test_posts[0].id}")
    assert res.status_code == 204


async def test_delete_post_non_exist(authorized_client, test_user, test_posts):
    res = await authorized_client.delete("/posts/8000000")
    assert res.status_code == 404


async def test_delete_other_user_post(authorized_client, test_user, test_posts):
    res = await authorized_client.delete(f"/posts/{test_posts[3].id}")
    assert res.status_code == 403


async def test_update_post(authorized_client, test_user, test_posts):
    data = {
        "title": "updated title",
        "content": "updated content",
    }
    res = await authorized_client.put(f"/posts/{test_posts[0].id}", json=data)
    assert res.status_code == 200
    updated_post = schema.Post(**res.json())
    assert updated_post.title == data["title"]
    assert updated_post.content == data["content"]


async def test_update_other_user_post(
    authorized_client,
    test_user,
    test_user2,
    test_posts,
):
    data = {
        "title": "updated title",
        "content": "updated content",
    }
    res = await authorized_client.put(f"/posts/{test_posts[3].id}", json=data)
    assert res.status_code == 403


async def test_unauthorized_user_update_post(client, test_user, test_posts):
    res = await client.put(f"/posts/{test_posts[0].id}")
    assert res.status_code == 401


async def test_update_post_non_exist(authorized_client, test_user, test_posts):
    data = {
        "title": "updated title",
        "content": "updated content",
    }
    res = await authorized_client.put("/posts/8000000", json=data)
    assert res.status_code == 404
