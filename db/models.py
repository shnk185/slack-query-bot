from datetime import datetime

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import func, DateTime, Text, Integer, UniqueConstraint, Index, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from db.db import Base


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Chunk(Base):
    __tablename__ = "chunks"
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(Integer)
    sequence_number: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    vector_content: Mapped[list[float]] = mapped_column(VECTOR(768))
    length: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        UniqueConstraint("channel_id", "ts"),
        Index("ix_messages_user_thread", "channel_id", "thread_ts", "user_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str] = mapped_column(Text)
    channel_id: Mapped[str] = mapped_column(Text)
    thread_ts: Mapped[str] = mapped_column(Text)
    ts: Mapped[str] = mapped_column(Text)
    user_id: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SlackConversationMapping(Base):
    __tablename__ = "slack_conversation_mapping"
    __table_args__ = (
        UniqueConstraint("channel_id", "thread_ts", "user_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[str] = mapped_column(Text)
    thread_ts: Mapped[str] = mapped_column(Text)
    user_id: Mapped[str] = mapped_column(Text)
    conversation_uuid: Mapped[str] = mapped_column(Text)


class MessageBlock(Base):
    __tablename__ = "message_blocks"
    id: Mapped[int] = mapped_column(primary_key=True)
    message: Mapped[str] = mapped_column(Text)
    conversation_uuid: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
