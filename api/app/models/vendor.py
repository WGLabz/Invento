from sqlalchemy import Integer, LargeBinary, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Vendor(Base):
    __tablename__ = "vendors"

    vendor_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    vendor_icon_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    vendor_icon_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    vendor_icon_content: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)

    orders: Mapped[list["Order"]] = relationship(back_populates="vendor")  # noqa: F821
