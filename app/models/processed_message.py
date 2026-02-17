from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from app.db.base import Base, TimestampMixin
from sqlalchemy.orm import Mapped, mapped_column, relationship

class ProcessedMessage(Base, TimestampMixin):
    __tablename__ = "processed_messages"
    

    message_id: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable = False)
    processed_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    

    