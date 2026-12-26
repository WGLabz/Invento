from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import PaginatedResponse
from app.schemas.box import BoxCreate, BoxMeta, BoxOut, BoxUpdate
from app.services import box_service

router = APIRouter(prefix="/boxes", tags=["boxes"])


@router.get("", response_model=PaginatedResponse[BoxOut])
def list_boxes(
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
) -> PaginatedResponse[BoxOut]:
    items, total = box_service.list_boxes(
        db, search=search, offset=(page - 1) * page_size, limit=page_size
    )
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/meta", response_model=BoxMeta)
def get_box_meta(db: Session = Depends(get_db)) -> BoxMeta:
    return box_service.get_box_meta(db)


@router.get("/next-id")
def get_next_box_id(db: Session = Depends(get_db)) -> dict[str, int]:
    return {"next_id": box_service.get_next_box_id(db)}


@router.get("/{box_id}", response_model=BoxOut)
def get_box(box_id: int, db: Session = Depends(get_db)) -> BoxOut:
    return box_service.get_box(db, box_id)


@router.post("", response_model=BoxOut, status_code=status.HTTP_201_CREATED)
def create_box(payload: BoxCreate, db: Session = Depends(get_db)) -> BoxOut:
    return box_service.create_box(db, payload)


@router.patch("/{box_id}", response_model=BoxOut)
def update_box(box_id: int, payload: BoxUpdate, db: Session = Depends(get_db)) -> BoxOut:
    return box_service.update_box(db, box_id, payload)


@router.delete("/{box_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_box(box_id: int, db: Session = Depends(get_db)) -> Response:
    box_service.delete_box(db, box_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
