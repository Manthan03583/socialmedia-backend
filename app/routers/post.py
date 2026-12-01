from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List, Optional
from app.database import get_db_session
from app.oauth2 import get_current_user  # Your existing security token validator
from app import models, schema

router = APIRouter(prefix="/posts", tags=["Transactional Posts Operations"])

@router.get("/all", response_model=List[schema.PostResponse])
async def get_posts(
    db: AsyncSession = Depends(get_db_session),
    current_user: int = Depends(get_current_user),
    limit: int = 10,
    skip: int = 0,
    search: Optional[str] = ""
):
    """
    Asynchronously fetches post entities from the storage layer.
    Utilizes declarative tracking boundaries without blocking core event loop processes.
    """
    # Constructing non-blocking query statement vector with analytical search parameters
    query = (
        select(models.Post)
        .where(models.Post.title.contains(search))
        .limit(limit)
        .offset(skip)
    )
    
    result = await db.execute(query)
    posts = result.scalars().all()
    return posts

@router.post("/create", status_code=status.HTTP_201_CREATED, response_model=schema.PostResponse)
async def create_posts(
    post_payload: schema.PostCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: int = Depends(get_current_user)
):
    """
    Persists a new post entry bound securely to the authenticated client's identifier.
    """
    new_post = models.Post(
        owner_id=current_user.id,
        **post_payload.model_dump()  # Modern Pydantic V2 metadata dump pattern
    )
    
    db.add(new_post)
    # The get_db_session context interceptor automatically handles async commit/flush tasks
    return new_post
