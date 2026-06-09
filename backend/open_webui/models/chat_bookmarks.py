import time
import uuid
from typing import Optional

from sqlalchemy import BigInteger, Column, ForeignKey, String, Text, select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict

from open_webui.internal.db import Base, get_async_db_context


####################
# ChatBookmark DB Schema
# Save what matters — a quick return to a message
# worth keeping.
####################


class ChatBookmark(Base):
    __tablename__ = 'chat_bookmark'

    id         = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id    = Column(String, ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    chat_id    = Column(String, ForeignKey('chat.id', ondelete='CASCADE'), nullable=False, index=True)
    message_id = Column(String, nullable=False)   # message ID within the chat JSON
    note       = Column(Text, nullable=True)       # optional user annotation
    created_at = Column(BigInteger, nullable=False)


class ChatBookmarkModel(BaseModel):
    id: str
    user_id: str
    chat_id: str
    message_id: str
    note: Optional[str] = None
    created_at: int

    model_config = ConfigDict(from_attributes=True)


####################
# Forms
####################


class ChatBookmarksTable:
    async def insert_bookmark(
        self,
        user_id: str,
        chat_id: str,
        message_id: str,
        note: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> Optional[ChatBookmarkModel]:
        async with get_async_db_context(db) as db:
            bookmark = ChatBookmark(
                id=str(uuid.uuid4()),
                user_id=user_id,
                chat_id=chat_id,
                message_id=message_id,
                note=note,
                created_at=int(time.time()),
            )
            db.add(bookmark)
            await db.commit()
            await db.refresh(bookmark)
            return ChatBookmarkModel.model_validate(bookmark)

    async def get_bookmarks_by_user_id(
        self,
        user_id: str,
        db: Optional[AsyncSession] = None,
    ) -> list[ChatBookmarkModel]:
        async with get_async_db_context(db) as db:
            try:
                result = await db.execute(
                    select(ChatBookmark)
                    .filter_by(user_id=user_id)
                    .order_by(ChatBookmark.created_at.desc())
                )
                return [ChatBookmarkModel.model_validate(b) for b in result.scalars().all()]
            except Exception:
                return []

    async def get_bookmarks_by_chat_id(
        self,
        chat_id: str,
        user_id: str,
        db: Optional[AsyncSession] = None,
    ) -> list[ChatBookmarkModel]:
        async with get_async_db_context(db) as db:
            try:
                result = await db.execute(
                    select(ChatBookmark)
                    .filter_by(chat_id=chat_id, user_id=user_id)
                    .order_by(ChatBookmark.created_at.desc())
                )
                return [ChatBookmarkModel.model_validate(b) for b in result.scalars().all()]
            except Exception:
                return []

    async def get_bookmark_by_id(
        self,
        id: str,
        db: Optional[AsyncSession] = None,
    ) -> Optional[ChatBookmarkModel]:
        async with get_async_db_context(db) as db:
            try:
                b = await db.get(ChatBookmark, id)
                return ChatBookmarkModel.model_validate(b) if b else None
            except Exception:
                return None

    async def update_bookmark_note(
        self,
        id: str,
        user_id: str,
        note: str,
        db: Optional[AsyncSession] = None,
    ) -> Optional[ChatBookmarkModel]:
        async with get_async_db_context(db) as db:
            try:
                b = await db.get(ChatBookmark, id)
                if not b or b.user_id != user_id:
                    return None
                b.note = note
                await db.commit()
                await db.refresh(b)
                return ChatBookmarkModel.model_validate(b)
            except Exception:
                return None

    async def delete_bookmark_by_id(
        self,
        id: str,
        user_id: str,
        db: Optional[AsyncSession] = None,
    ) -> bool:
        async with get_async_db_context(db) as db:
            try:
                b = await db.get(ChatBookmark, id)
                if not b or b.user_id != user_id:
                    return False
                await db.delete(b)
                await db.commit()
                return True
            except Exception:
                return False

    async def delete_bookmarks_by_chat_id(
        self,
        chat_id: str,
        user_id: str,
        db: Optional[AsyncSession] = None,
    ) -> bool:
        async with get_async_db_context(db) as db:
            try:
                await db.execute(
                    delete(ChatBookmark).where(
                        ChatBookmark.chat_id == chat_id,
                        ChatBookmark.user_id == user_id,
                    )
                )
                await db.commit()
                return True
            except Exception:
                return False


ChatBookmarks = ChatBookmarksTable()
