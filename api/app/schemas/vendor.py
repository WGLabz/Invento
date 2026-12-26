from pydantic import BaseModel, ConfigDict, Field


class VendorBase(BaseModel):
    vendor_name: str = Field(min_length=1, max_length=255)
    website: str | None = Field(default=None, max_length=500)
    contact_email: str | None = Field(default=None, max_length=255)
    phone_number: str | None = Field(default=None, max_length=100)


class VendorCreate(VendorBase):
    vendor_icon_name: str | None = None
    vendor_icon_type: str | None = None
    vendor_icon_content_base64: str | None = None


class VendorUpdate(BaseModel):
    vendor_name: str | None = Field(default=None, min_length=1, max_length=255)
    website: str | None = Field(default=None, max_length=500)
    contact_email: str | None = Field(default=None, max_length=255)
    phone_number: str | None = Field(default=None, max_length=100)
    vendor_icon_name: str | None = None
    vendor_icon_type: str | None = None
    vendor_icon_content_base64: str | None = None


class VendorOut(VendorBase):
    model_config = ConfigDict(from_attributes=True)

    vendor_id: int
    vendor_icon_name: str | None = None
    vendor_icon_type: str | None = None
    icon_url: str | None = None
    order_count: int = 0
    total_spent: float = 0.0


class VendorMeta(BaseModel):
    total_vendors: int
    active_vendors: int
    total_orders: int = 0
    vendors_with_icons: int = 0
    total_spent: float = 0.0
