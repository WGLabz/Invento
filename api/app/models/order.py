from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Order(Base):
    __tablename__ = "orders"

    order_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_id: Mapped[int | None] = mapped_column(ForeignKey("vendors.vendor_id"), nullable=True)
    order_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    delivery_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True, default="Pending")

    vendor: Mapped["Vendor | None"] = relationship(back_populates="orders")  # noqa: F821
    parts: Mapped[list["OrderPart"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class OrderPart(Base):
    __tablename__ = "order_parts"

    order_part_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.order_id"), nullable=True)
    component_id: Mapped[int | None] = mapped_column(
        ForeignKey("components.component_id"), nullable=True
    )
    quantity_ordered: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    url: Mapped[str | None] = mapped_column(String(8000), nullable=True)

    order: Mapped[Order | None] = relationship(back_populates="parts")
    component: Mapped["Component | None"] = relationship(back_populates="order_parts")  # noqa: F821
