"""
Chat Message Bookmarks
Router: /api/v1/chats/bookmarks

Allows users to bookmark specific messages within any of their chats,
with an optional personal note. Bookmarks are private to the user.

Endpoints:
  GET    /                        — list all bookmarks for the current user
  POST   /                        — create a new bookmark
  GET    /{bookmark_id}           — retrieve a single bookmark
  PATCH  /{bookmark_id}           — update the note on a bookmark
  DELETE /{bookmark_id}           — delete a bookmark
  GET    /chat/{chat_id}          — list all bookmarks within a specific chat
  DELETE /chat/{chat_id}          — delete all bookmarks within a specific chat
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from open_webui.constants import ERROR_MESSAGES
from open_webui.internal.db import get_async_session
from open_webui.models.chat_bookmarks import ChatBookmarkModel, ChatBookmarks
from open_webui.models.chats import Chats
from open_webui.utils.auth import get_verified_user

log = logging.getLogger(__name__)

router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response forms
# ---------------------------------------------------------------------------

class CreateBookmarkForm(BaseModel):
    chat_id: str
    message_id: str
    note: Optional[str] = None


class UpdateBookmarkNoteForm(BaseModel):
    note: str


# ---------------------------------------------------------------------------
# List all bookmarks for user
# ---------------------------------------------------------------------------

@router.get('/', response_model=list[ChatBookmarkModel])
async def list_bookmarks(
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Return all bookmarks for the current user, newest first."""
    return await ChatBookmarks.get_bookmarks_by_user_id(user.id, db=db)


# ---------------------------------------------------------------------------
# Create bookmark
# ---------------------------------------------------------------------------

@router.post('/', response_model=ChatBookmarkModel)
async def create_bookmark(
    form_data: CreateBookmarkForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Bookmark a message. The chat must belong to the current user.
    message_id refers to the message key inside the chat's JSON history.
    """
    # Verify the chat exists and belongs to this user
    chat = await Chats.get_chat_by_id(form_data.chat_id, db=db)
    if not chat or chat.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )

    bookmark = await ChatBookmarks.insert_bookmark(
        user_id=user.id,
        chat_id=form_data.chat_id,
        message_id=form_data.message_id,
        note=form_data.note,
        db=db,
    )
    if not bookmark:
        raise HTTPException(status_code=500, detail='Failed to create bookmark')
    return bookmark


# ---------------------------------------------------------------------------
# Get single bookmark
# ---------------------------------------------------------------------------

@router.get('/{bookmark_id}', response_model=ChatBookmarkModel)
async def get_bookmark(
    bookmark_id: str,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    bookmark = await ChatBookmarks.get_bookmark_by_id(bookmark_id, db=db)
    if not bookmark or bookmark.user_id != user.id:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)
    return bookmark


# ---------------------------------------------------------------------------
# Update bookmark note
# ---------------------------------------------------------------------------

@router.patch('/{bookmark_id}', response_model=ChatBookmarkModel)
async def update_bookmark(
    bookmark_id: str,
    form_data: UpdateBookmarkNoteForm,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    bookmark = await ChatBookmarks.update_bookmark_note(
        bookmark_id, user.id, form_data.note, db=db
    )
    if not bookmark:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)
    return bookmark


# ---------------------------------------------------------------------------
# Delete single bookmark
# ---------------------------------------------------------------------------

@router.delete('/{bookmark_id}', response_model=bool)
async def delete_bookmark(
    bookmark_id: str,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    result = await ChatBookmarks.delete_bookmark_by_id(bookmark_id, user.id, db=db)
    if not result:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)
    return True


# ---------------------------------------------------------------------------
# List bookmarks within a specific chat
# ---------------------------------------------------------------------------

@router.get('/chat/{chat_id}', response_model=list[ChatBookmarkModel])
async def list_bookmarks_for_chat(
    chat_id: str,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Return all bookmarks within a specific chat for the current user."""
    return await ChatBookmarks.get_bookmarks_by_chat_id(chat_id, user.id, db=db)


# ---------------------------------------------------------------------------
# Delete all bookmarks within a chat
# ---------------------------------------------------------------------------

@router.delete('/chat/{chat_id}', response_model=bool)
async def delete_bookmarks_for_chat(
    chat_id: str,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Remove all bookmarks the user has created within a specific chat."""
    return await ChatBookmarks.delete_bookmarks_by_chat_id(chat_id, user.id, db=db)
