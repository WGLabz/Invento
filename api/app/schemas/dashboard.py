from decimal import Decimal

from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_components: int
    total_categories: int
    total_orders: int
    total_storage_boxes: int
    active_projects: int
    youtube_projects: int
    total_vendors: int
    pending_orders: int
    total_order_value: Decimal
    published_videos: int


class TopComponentItem(BaseModel):
    component_id: int
    component_name: str
    category_name: str | None = None
    box_label: str | None = None
    total_quantity_used: int
    usage_count: int


class CategoryDistributionItem(BaseModel):
    category_id: int
    category_name: str
    component_count: int
    percentage: float


class TrendItem(BaseModel):
    month: str
    month_key: str
    components_added: int
    categories_used: int


class ActivityItem(BaseModel):
    activity_type: str
    activity_title: str
    activity_details: str
    activity_date: str
    color: str
    time_ago: str
