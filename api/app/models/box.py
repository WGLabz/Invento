from sqlalchemy import Integer, LargeBinary, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Box(Base):
    __tablename__ = "boxes"

    box_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    box_label: Mapped[str] = mapped_column(String(255), nullable=False)
    box_code: Mapped[str | None] = mapped_column(String, nullable=True)
    box_qr_filename: Mapped[str | None] = mapped_column(Text, nullable=True)
    box_qr_content: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    box_qr_file_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    box_size: Mapped[str | None] = mapped_column(String(10), nullable=True)

    components: Mapped[list["Component"]] = relationship(back_populates="box")  # noqa: F821
