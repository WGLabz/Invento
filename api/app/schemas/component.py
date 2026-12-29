import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class ComponentBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    category_id: int | None = None
    box_id: int | None = None
    min_stock_level: int = Field(default=1, ge=0)


class ComponentCreate(ComponentBase):
    imaeg_name: str | None = None
    image_type: str | None = None
    image_content_base64: str | None = None


class ComponentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    category_id: int | None = None
    box_id: int | None = None
    min_stock_level: int | None = Field(default=None, ge=0)
    imaeg_name: str | None = None
    image_type: str | None = None
    image_content_base64: str | None = None


class ComponentOut(ComponentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    component_id: int
    date_added: dt.date | None = None
    imaeg_name: str | None = None
    image_type: str | None = None
    filename: str | None = None
    category_name: str | None = None
    box_label: str | None = None
    box_code: str | None = None
    total_purchased: int = 0
    total_used: int = 0
    stock: int = 0
    avg_unit_price: float = 0.0
    status: str = "No Stock"


class ComponentGist(BaseModel):
    total_items: int
    in_stock: int
    low_stock: int
    no_stock: int


class GeneralUsageCreate(BaseModel):
    quantity_used: int = Field(gt=0)
    purpose: str | None = None


class GeneralUsageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    usage_id: int
    component_id: int | None = None
    quantity_used: int
    usage_date: dt.date | None = None
    purpose: str | None = None


class PurchaseHistoryItem(BaseModel):
    order_part_id: int
    order_id: int | None = None
    quantity_ordered: int
    unit_cost: float
    url: str | None = None
    order_date: dt.date | None = None
    delivery_date: dt.date | None = None
    order_status: str | None = None
    vendor_id: int | None = None
    vendor_name: str | None = None
    contact_email: str | None = None
    phone_number: str | None = None
    total_cost: float


class PurchaseHistoryResponse(BaseModel):
    items: list[PurchaseHistoryItem]


class ComponentProjectUsageItem(BaseModel):
    project_id: int
    component_id: int
    quantity_used: int
    date: dt.date | None = None
    project_name: str
    project_status: str | None = None
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    is_yt_project: bool | None = None
    git_repository: str | None = None
