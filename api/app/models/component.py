from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, LargeBinary, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Component(Base):
    __tablename__ = "components"

    component_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    imaeg_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.category_id"), nullable=True
    )
    box_id: Mapped[int | None] = mapped_column(ForeignKey("boxes.box_id"), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    date_added: Mapped[date | None] = mapped_column(
        Date, server_default=func.current_date(), nullable=True
    )
    min_stock_level: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="1", default=1
    )
    image_content: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    image_type: Mapped[str | None] = mapped_column(Text, nullable=True)

    category: Mapped["Category | None"] = relationship(back_populates="components")  # noqa: F821
    box: Mapped["Box | None"] = relationship(back_populates="components")  # noqa: F821
    order_parts: Mapped[list["OrderPart"]] = relationship(back_populates="component")  # noqa: F821
    general_usages: Mapped[list["GeneralUsage"]] = relationship(back_populates="component")
    project_usages: Mapped[list["ProjectComponent"]] = relationship(  # noqa: F821
        back_populates="component"
    )


class GeneralUsage(Base):
    __tablename__ = "general_usage"

    usage_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    component_id: Mapped[int | None] = mapped_column(
        ForeignKey("components.component_id"), nullable=True
    )
    quantity_used: Mapped[int] = mapped_column(Integer, nullable=False)
    usage_date: Mapped[date | None] = mapped_column(
        Date, server_default=func.current_date(), nullable=True
    )
    purpose: Mapped[str | None] = mapped_column(String(255), nullable=True)

    component: Mapped[Component | None] = relationship(back_populates="general_usages")
