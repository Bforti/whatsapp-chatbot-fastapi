from sqlalchemy import Boolean, Integer, String, ForeignKey, JSON
from app.db.base import Base, TimestampMixin
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Conversation(Base, TimestampMixin):
	__tablename__ = "conversations"
	
	id: Mapped[int] = mapped_column(Integer, primary_key=True)
	user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
	context_json: Mapped[JSON] = mapped_column(JSON)
	is_active: Mapped[bool] = mapped_column(Boolean, default = True)
	
	user: Mapped["User"] = relationship(
		back_populates = "conversations"
	)	
