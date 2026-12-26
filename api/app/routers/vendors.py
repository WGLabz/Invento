from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import PaginatedResponse
from app.schemas.vendor import VendorCreate, VendorMeta, VendorOut, VendorUpdate
from app.services import vendor_service

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.get("", response_model=PaginatedResponse[VendorOut])
def list_vendors(
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
) -> PaginatedResponse[VendorOut]:
    items, total = vendor_service.list_vendors(
        db, search=search, offset=(page - 1) * page_size, limit=page_size
    )
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/meta", response_model=VendorMeta)
def get_vendor_meta(db: Session = Depends(get_db)) -> VendorMeta:
    return vendor_service.get_vendor_meta(db)


@router.get("/{vendor_id}", response_model=VendorOut)
def get_vendor(vendor_id: int, db: Session = Depends(get_db)) -> VendorOut:
    return vendor_service.get_vendor(db, vendor_id)


@router.post("", response_model=VendorOut, status_code=status.HTTP_201_CREATED)
def create_vendor(payload: VendorCreate, db: Session = Depends(get_db)) -> VendorOut:
    return vendor_service.create_vendor(db, payload)


@router.patch("/{vendor_id}", response_model=VendorOut)
def update_vendor(
    vendor_id: int, payload: VendorUpdate, db: Session = Depends(get_db)
) -> VendorOut:
    return vendor_service.update_vendor(db, vendor_id, payload)


@router.delete("/{vendor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vendor(vendor_id: int, db: Session = Depends(get_db)) -> Response:
    vendor_service.delete_vendor(db, vendor_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
