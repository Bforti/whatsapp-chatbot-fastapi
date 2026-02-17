from sqlalchemy import String, JSON, Boolean, Integer, ForeignKey, Index
from app.db.base import Base, TimestampMixin
from sqlalchemy.orm import Mapped, mapped_column, relationship
import uuid

class Order(Base, TimestampMixin):
	__tablename__ = "orders"

	id: Mapped[int] = mapped_column(Integer, primary_key=True)
	order_number: Mapped[str] = mapped_column(String, unique = True, nullable = False, index=True, default=lambda: f"ORD-{uuid.uuid4().hex[:12].upper()}")
	user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
	plan: Mapped[str] = mapped_column(String(60))
	address: Mapped[str] = mapped_column(String(60))
	status: Mapped[str] = mapped_column(String(60))
	datos_personales:Mapped[JSON] = mapped_column(JSON)
	is_active: Mapped[bool] = mapped_column(Boolean, default = True, nullable = False)

	user: Mapped["User"] = relationship(
		back_populates = "orders"
	)

	__table_args__ = (
        Index(
            "ix_orders_user_active_unique",
            "user_id",
            unique=True,
            postgresql_where=(is_active == True)
        ),
    )
