from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import PaginatedResponse
from app.schemas.component import (
    ComponentCreate,
    ComponentGist,
    ComponentOut,
    ComponentProjectUsageItem,
    ComponentUpdate,
    GeneralUsageCreate,
    GeneralUsageOut,
    PurchaseHistoryResponse,
)
from app.services import component_service

router = APIRouter(prefix="/components", tags=["components"])


@router.get("", response_model=PaginatedResponse[ComponentOut])
def list_components(
    search: str | None = None,
    stock_status: str | None = Query(default=None, pattern="^(in_stock|low_stock|no_stock)$"),
    category_id: int | None = None,
    box_id: int | None = None,
    sort_by: str = Query(default="name", pattern="^(name|stock_asc|stock_desc|newest)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ComponentOut]:
    items, total = component_service.list_components(
        db,
        search=search,
        stock_status=stock_status,
        category_id=category_id,
        box_id=box_id,
        sort_by=sort_by,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/gist", response_model=ComponentGist)
def get_component_gist(db: Session = Depends(get_db)) -> ComponentGist:
    return component_service.get_component_gist(db)


@router.get("/{component_id}", response_model=ComponentOut)
def get_component(component_id: int, db: Session = Depends(get_db)) -> ComponentOut:
    return component_service.get_component(db, component_id)


@router.post("", response_model=ComponentOut, status_code=status.HTTP_201_CREATED)
def create_component(payload: ComponentCreate, db: Session = Depends(get_db)) -> ComponentOut:
    return component_service.create_component(db, payload)


@router.patch("/{component_id}", response_model=ComponentOut)
def update_component(
    component_id: int, payload: ComponentUpdate, db: Session = Depends(get_db)
) -> ComponentOut:
    return component_service.update_component(db, component_id, payload)


@router.delete("/{component_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_component(component_id: int, db: Session = Depends(get_db)) -> Response:
    component_service.delete_component(db, component_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{component_id}/general-usage", response_model=list[GeneralUsageOut])
def list_general_usage(
    component_id: int, db: Session = Depends(get_db)
) -> list[GeneralUsageOut]:
    return component_service.list_general_usage(db, component_id)


@router.post(
    "/{component_id}/general-usage",
    response_model=GeneralUsageOut,
    status_code=status.HTTP_201_CREATED,
)
def add_general_usage(
    component_id: int, payload: GeneralUsageCreate, db: Session = Depends(get_db)
) -> GeneralUsageOut:
    return component_service.add_general_usage(db, component_id, payload)


@router.delete(
    "/{component_id}/general-usage/{usage_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_general_usage(
    component_id: int, usage_id: int, db: Session = Depends(get_db)
) -> Response:
    component_service.delete_general_usage(db, component_id, usage_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{component_id}/purchase-history", response_model=PurchaseHistoryResponse)
def get_purchase_history(
    component_id: int, db: Session = Depends(get_db)
) -> PurchaseHistoryResponse:
    return PurchaseHistoryResponse(items=component_service.list_purchase_history(db, component_id))


@router.get("/{component_id}/project-usage", response_model=list[ComponentProjectUsageItem])
def get_project_usage(
    component_id: int, db: Session = Depends(get_db)
) -> list[ComponentProjectUsageItem]:
    return component_service.list_project_usage(db, component_id)
