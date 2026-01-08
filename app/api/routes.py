"""
API Routes for LightFM Recommendation System
Clean, RESTful API design with proper error handling
"""
from fastapi import APIRouter, HTTPException
from typing import List, Optional
from pydantic import BaseModel, Field

from ..core.dependencies import get_db, get_redis, get_lightfm_service


# ===== Request/Response Models =====

class RecommendRequest(BaseModel):
    """Request model for recommendations"""
    user_id: str = Field(..., description="User ID (required)")
    current_product_id: Optional[str] = Field(None, description="Current product ID to exclude")
    n_items: int = Field(5, ge=1, le=20, description="Number of recommendations (1-20)")
    filter_categories: Optional[List[str]] = Field(None, description="Category IDs to filter")


class RecommendResponse(BaseModel):
    """Response model for recommendations"""
    user_id: str
    recommendations: List[str] = Field(..., description="List of recommended product IDs")
    source: str = Field(..., description="Recommendation source: 'model', 'cold_start', or 'fallback'")
    count: int = Field(..., description="Number of recommendations returned")


class ModelInfoResponse(BaseModel):
    """Response model for model information"""
    status: str
    n_users: Optional[int] = None
    n_products: Optional[int] = None
    trained_at: Optional[str] = None
    metrics: Optional[dict] = None
    message: Optional[str] = None


class HealthResponse(BaseModel):
    """Response model for health check"""
    status: str
    mongodb: str
    redis: str
    model: str


# ===== Router Setup =====

router = APIRouter(prefix="", tags=["recommendations"])


# ===== Endpoints =====

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint
    
    Returns the status of all system components:
    - MongoDB connection
    - Redis connection (if configured)
    - LightFM model
    """
    db = get_db()
    redis_client = get_redis()
    service = get_lightfm_service()
    
    return {
        "status": "healthy",
        "mongodb": "connected" if db is not None else "disconnected",
        "redis": "connected" if redis_client is not None else "not_configured",
        "model": "ready" if service.is_ready() else "not_loaded"
    }


@router.post("/recommend", response_model=RecommendResponse)
async def get_recommendations(request: RecommendRequest):
    """
    Get personalized product recommendations
    
    **Strategy:**
    - If model ready + user exists: Use LightFM predictions
    - If model ready + new user: Use cold start (quiz-based + popular)
    - If model not ready: Use fallback (similar products or popular)
    
    **Parameters:**
    - **user_id**: User ID (required)
    - **current_product_id**: Current product to exclude from recommendations
    - **n_items**: Number of recommendations (default: 5, max: 20)
    - **filter_categories**: Optional category IDs to filter results
    """
    try:
        service = get_lightfm_service()
        
        # Get recommendations
        recommendations = service.recommend(
            user_id=request.user_id,
            current_product_id=request.current_product_id,
            n_items=request.n_items,
            filter_categories=request.filter_categories
        )
        
        # Determine source
        if not service.is_ready():
            source = "fallback"
        elif request.user_id not in service.user_mapping:
            source = "cold_start"
        else:
            source = "model"
        
        return {
            "user_id": request.user_id,
            "recommendations": recommendations,
            "source": source,
            "count": len(recommendations)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Error generating recommendations: {str(e)}"
        )


@router.get("/model/info", response_model=ModelInfoResponse)
async def get_model_info():
    """
    Get information about the LightFM model
    
    Returns model statistics, metrics, and training information
    """
    try:
        service = get_lightfm_service()
        info = service.get_model_info()
        return info
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Error getting model info: {str(e)}"
        )


# Create API router instance
api_router = router
