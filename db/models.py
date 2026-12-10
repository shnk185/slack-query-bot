from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column
from db.db import Base
from sqlalchemy import func, DateTime, Text


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())