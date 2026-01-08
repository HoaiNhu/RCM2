"""Health check and system status endpoints"""
from fastapi import APIRouter, Depends
from typing import Dict
from ...core.dependencies import get_db, get_redis, get_lightfm_service
from ...schemas import HealthResponse, ModelStatusResponse
from ...lightfm_service import LightFMRecommendationService

router = APIRouter(tags=["Health & Status"])


@router.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint"""
    return {
        "message": "RCM System API - Collaborative Filtering Recommendation Engine",
        "status": "running",
        "version": "2.0.0"
    }


@router.get("/health", response_model=HealthResponse)
async def health_check(
    db=Depends(get_db),
    redis_client=Depends(get_redis),
    service: LightFMRecommendationService = Depends(get_lightfm_service)
):
    """
    Comprehensive health check endpoint
    Returns status of database, Redis, and model
    """
    try:
        # Check database
        db_status = "connected" if db is not None else "disconnected"
        
        # Check Redis
        redis_status = "connected" if redis_client is not None else "disconnected"
        
        # Check model status
        model_status = "ready" if service.is_ready() else "not_ready"
        
        overall_status = "healthy" if all([
            db_status == "connected",
            model_status == "ready"
        ]) else "degraded"
        
        return HealthResponse(
            status=overall_status,
            database=db_status,
            redis=redis_status,
            model=model_status
        )
        
    except Exception as e:
        return HealthResponse(
            status="error",
            database="unknown",
            redis="unknown",
            model=f"error: {str(e)}"
        )


@router.get("/status", response_model=ModelStatusResponse)
async def model_status(
    service: LightFMRecommendationService = Depends(get_lightfm_service)
):
    """Get detailed model status"""
    try:
        model_info = service.get_model_info()
        
        return ModelStatusResponse(
            status=model_info['status'],
            n_users=model_info.get('n_users'),
            n_products=model_info.get('n_products'),
            last_updated=model_info.get('trained_at'),
            error=model_info.get('message') if model_info['status'] == 'not_loaded' else None
        )
        
    except Exception as e:
        return ModelStatusResponse(
            status="error",
            n_users=None,
            n_products=None,
            last_updated=None,
            error=str(e)
        )
