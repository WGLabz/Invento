from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class OrderPartCreate(BaseModel):
    component_id: int
    quantity_ordered: int = Field(gt=0)
    unit_cost: Decimal = Field(ge=0, default=Decimal("0"))
    url: str | None = None


class OrderPartOut(OrderPartCreate):
    model_config = ConfigDict(from_attributes=True)

    order_part_id: int
    order_id: int | None = None
    component_id: int | None = None
    component_name: str | None = None
    category_name: str | None = None
    line_total: Decimal = Decimal("0")


class OrderCreate(BaseModel):
    vendor_id: int | None = None
    order_date: date
    delivery_date: date | None = None
    total_cost: Decimal | None = Field(default=None, ge=0)
    status: str | None = Field(default="Pending", max_length=50)
    parts: list[OrderPartCreate] = Field(default_factory=list)


class OrderUpdate(BaseModel):
    vendor_id: int | None = None
    order_date: date | None = None
    delivery_date: date | None = None
    total_cost: Decimal | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, max_length=50)
    parts: list[OrderPartCreate] | None = None


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_id: int
    vendor_id: int | None = None
    vendor_name: str | None = None
    order_date: date
    delivery_date: date | None = None
    total_cost: Decimal
    status: str | None = None
    item_count: int = 0
    total_value: Decimal = Decimal("0")


class OrderDetailOut(OrderOut):
    parts: list[OrderPartOut] = Field(default_factory=list)


class OrderMeta(BaseModel):
    total_orders: int
    pending_orders: int
    delivered_orders: int
    total_spent: Decimal
