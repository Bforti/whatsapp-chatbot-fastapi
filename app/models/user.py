from sqlalchemy import Integer, String, UniqueConstraint
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin
from typing import List
from app.core.states import UserState

class User(Base, TimestampMixin):
    __tablename__ = "users"

    id : Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    phone : Mapped[str]  = mapped_column(String, unique=True, index=True, nullable=False)
    state : Mapped[UserState] = mapped_column(SQLAlchemyEnum(UserState), default = UserState.INICIO, nullable = False)

    conversations: Mapped[List["Conversation"]] = relationship(
        back_populates = "user"
    )

    orders: Mapped[List["Order"]] = relationship(
        back_populates = "user"
    )

     
	
    
