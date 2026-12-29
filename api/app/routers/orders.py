from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import PaginatedResponse
from app.schemas.order import OrderCreate, OrderDetailOut, OrderMeta, OrderOut, OrderUpdate
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=PaginatedResponse[OrderOut])
def list_orders(
    search: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    sort_by: str = Query(default="newest", pattern="^(newest|oldest|cost_desc|cost_asc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
) -> PaginatedResponse[OrderOut]:
    items, total = order_service.list_orders(
        db,
        search=search,
        status=status_filter,
        sort_by=sort_by,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/meta", response_model=OrderMeta)
def get_order_meta(db: Session = Depends(get_db)) -> OrderMeta:
    return order_service.get_order_meta(db)


@router.get("/{order_id}", response_model=OrderDetailOut)
def get_order(order_id: int, db: Session = Depends(get_db)) -> OrderDetailOut:
    return order_service.get_order(db, order_id)


@router.post("", response_model=OrderDetailOut, status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)) -> OrderDetailOut:
    return order_service.create_order(db, payload)


@router.patch("/{order_id}", response_model=OrderDetailOut)
def update_order(
    order_id: int, payload: OrderUpdate, db: Session = Depends(get_db)
) -> OrderDetailOut:
    return order_service.update_order(db, order_id, payload)


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order(order_id: int, db: Session = Depends(get_db)) -> Response:
    order_service.delete_order(db, order_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
