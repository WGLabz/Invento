from fastapi import APIRouter

from app.routers import (
    auth,
    boxes,
    categories,
    components,
    dashboard,
    health,
    images,
    orders,
    projects,
    vendors,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router)
api_router.include_router(boxes.router)
api_router.include_router(categories.router)
api_router.include_router(vendors.router)
api_router.include_router(components.router)
api_router.include_router(orders.router)
api_router.include_router(projects.router)
api_router.include_router(dashboard.router)
api_router.include_router(images.router)
