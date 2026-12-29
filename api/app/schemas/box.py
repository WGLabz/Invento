from pydantic import BaseModel, ConfigDict, Field


class BoxBase(BaseModel):
    box_label: str = Field(min_length=1, max_length=255)
    box_code: str | None = Field(default=None, max_length=100)
    box_size: str | None = Field(default=None, max_length=10)


class BoxCreate(BoxBase):
    box_qr_file_type: str | None = None
    box_qr_filename: str | None = None
    box_qr_content_base64: str | None = None


class BoxUpdate(BaseModel):
    box_label: str | None = Field(default=None, min_length=1, max_length=255)
    box_code: str | None = Field(default=None, max_length=100)
    box_size: str | None = Field(default=None, max_length=10)
    box_qr_file_type: str | None = None
    box_qr_filename: str | None = None
    box_qr_content_base64: str | None = None


class BoxOut(BoxBase):
    model_config = ConfigDict(from_attributes=True)

    box_id: int
    box_qr_file_type: str | None = None
    box_qr_filename: str | None = None
    qr_url: str | None = None
    component_count: int = 0


class BoxMeta(BaseModel):
    total_boxes: int
    used_boxes: int
    empty_boxes: int
    total_components: int = 0
