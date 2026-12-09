from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .. import models, oauth2, schema
from ..database import get_db

router = APIRouter(prefix="/posts", tags=["Posts"])


async def _get_owned_post(
    post_id: int,
    user_id: int,
    db: AsyncSession,
    load_owner: bool = False,
) -> models.Post:
    """Fetch a post by ID and verify ownership."""
    stmt = select(models.Post).where(models.Post.id == post_id)
    if load_owner:
        stmt = stmt.options(selectinload(models.Post.owner))

    result = await db.execute(stmt)
    post = result.scalar_one_or_none()

    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post with id: {post_id} does not exist",
        )
    if post.owner_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to perform requested action",
        )
    return post


@router.get("/", response_model=List[schema.PostOut])
async def get_posts(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(oauth2.get_current_user),
    limit: int = 10,
    skip: int = 0,
    search: Optional[str] = "",
):
    stmt = (
        select(models.Post, func.count(models.Vote.post_id).label("votes"))
        .join(models.Vote, models.Vote.post_id == models.Post.id, isouter=True)
        .options(selectinload(models.Post.owner))
        .group_by(models.Post.id)
        .order_by(models.Post.id)
        .limit(limit)
        .offset(skip)
    )
    if search:
        stmt = stmt.where(
            or_(
                models.Post.title.contains(search),
                models.Post.content.contains(search),
            )
        )

    result = await db.execute(stmt)
    return [{"Post": post, "votes": votes} for post, votes in result.all()]


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schema.Post)
async def create_posts(
    post: schema.PostCreate,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(oauth2.get_current_user),
):
    new_post = models.Post(owner_id=current_user.id, **post.model_dump())
    db.add(new_post)
    await db.commit()

    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.owner))
        .where(models.Post.id == new_post.id)
    )
    return result.scalar_one()


@router.get("/{id}", response_model=schema.PostOut)
async def get_post(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(oauth2.get_current_user),
):
    stmt = (
        select(models.Post, func.count(models.Vote.post_id).label("votes"))
        .join(models.Vote, models.Vote.post_id == models.Post.id, isouter=True)
        .options(selectinload(models.Post.owner))
        .where(models.Post.id == id)
        .group_by(models.Post.id)
    )
    result = await db.execute(stmt)
    row = result.first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post with id: {id} was not found",
        )
    post_obj, vote_count = row
    return {"Post": post_obj, "votes": vote_count}


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(oauth2.get_current_user),
):
    post = await _get_owned_post(id, current_user.id, db)
    await db.delete(post)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{id}", response_model=schema.Post)
async def update_post(
    id: int,
    updated_post: schema.PostUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(oauth2.get_current_user),
):
    post = await _get_owned_post(id, current_user.id, db, load_owner=True)
    for field, value in updated_post.model_dump().items():
        setattr(post, field, value)

    await db.commit()
    await db.refresh(post)
    return post
