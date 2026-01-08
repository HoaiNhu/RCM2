"""API v1 module"""
from fastapi import APIRouter
from . import health, recommendations, model, debug

# Create main router without prefix
router = APIRouter()

# Include sub-routers
router.include_router(health.router)
router.include_router(recommendations.router)
router.include_router(model.router)
router.include_router(debug.router)

__all__ = ["router"]
