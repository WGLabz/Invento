from pydantic import BaseModel, ConfigDict, Field


class CategoryBase(BaseModel):
    category_name: str = Field(min_length=1, max_length=255)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(CategoryBase):
    pass


class CategoryOut(CategoryBase):
    model_config = ConfigDict(from_attributes=True)

    category_id: int
    component_count: int = 0


class CategoryMeta(BaseModel):
    total_categories: int
    active_categories: int = 0
    empty_categories: int = 0
    total_components: int = 0
    largest_category: str | None = None
