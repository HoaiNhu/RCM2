"""Pydantic schemas for request/response models"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


# ===== Recommendation Schemas =====

class RecommendationRequest(BaseModel):
    """Request model for general recommendations"""
    user_id: str = Field(..., description="User ID")
    product_id: Optional[str] = Field(None, description="Current product ID for context")
    n_items: int = Field(5, ge=1, le=50, description="Number of recommendations")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "507f1f77bcf86cd799439011",
                "product_id": "507f191e810c19729de860ea",
                "n_items": 5
            }
        }


class PopularRequest(BaseModel):
    """Request model for popular products"""
    category: Optional[str] = Field(None, description="Category ID to filter by")
    n_items: Optional[int] = Field(5, ge=1, le=50, description="Number of items")
    
    class Config:
        json_schema_extra = {
            "example": {
                "category": "507f191e810c19729de860ea",
                "n_items": 10
            }
        }


class QuizRecommendationRequest(BaseModel):
    """Request model for quiz-based recommendations"""
    user_id: str = Field(..., description="User ID")
    session_id: str = Field(..., description="Quiz session ID")
    n_items: Optional[int] = Field(20, ge=1, le=50, description="Number of recommendations")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "507f1f77bcf86cd799439011",
                "session_id": "quiz_session_123",
                "n_items": 20
            }
        }


class RecommendationResponse(BaseModel):
    """Response model for recommendations"""
    recommendations: List[str] = Field(..., description="List of recommended product IDs")
    source: str = Field(..., description="Source of recommendations")
    user_id: str = Field(..., description="User ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "recommendations": ["507f191e810c19729de860ea", "507f191e810c19729de860eb"],
                "source": "hybrid (CF + Content-Based)",
                "user_id": "507f1f77bcf86cd799439011"
            }
        }


# ===== Health & Status Schemas =====

class HealthResponse(BaseModel):
    """Response model for health check"""
    status: str = Field(..., description="Overall system status")
    database: str = Field(..., description="Database connection status")
    redis: str = Field(..., description="Redis connection status")
    model: str = Field(..., description="Model status")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "database": "connected",
                "redis": "connected",
                "model": "ready (CF: ready, CB: ready)"
            }
        }


class ModelStatusResponse(BaseModel):
    """Response model for model status"""
    status: str = Field(..., description="Model status")
    n_users: Optional[int] = Field(None, description="Number of users in model")
    n_products: Optional[int] = Field(None, description="Number of products in model")
    last_updated: Optional[str] = Field(None, description="Last update timestamp")
    error: Optional[str] = Field(None, description="Error message if any")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "ready",
                "n_users": 1000,
                "n_products": 500,
                "last_updated": "2025-01-08T10:00:00Z",
                "error": None
            }
        }


class ModelEvaluationResponse(BaseModel):
    """Response model for model evaluation"""
    precision: float = Field(..., description="Precision score")
    recall: float = Field(..., description="Recall score")
    f1_score: float = Field(..., description="F1 score")
    message: str = Field(..., description="Evaluation message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "precision": 0.85,
                "recall": 0.78,
                "f1_score": 0.81,
                "message": "Evaluation complete. F1: 0.8100"
            }
        }


# ===== Debug Schemas =====

class InteractionLogRequest(BaseModel):
    """Request model for logging interactions"""
    user_id: str = Field(..., description="User ID")
    product_id: str = Field(..., description="Product ID")
    interaction_type: str = Field(..., description="Type of interaction: view, click, purchase, rating")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "507f1f77bcf86cd799439011",
                "product_id": "507f191e810c19729de860ea",
                "interaction_type": "view",
                "metadata": {"duration": 120, "source": "homepage"}
            }
        }


# Export all schemas
__all__ = [
    "RecommendationRequest",
    "PopularRequest",
    "QuizRecommendationRequest",
    "RecommendationResponse",
    "HealthResponse",
    "ModelStatusResponse",
    "ModelEvaluationResponse",
    "InteractionLogRequest",
]
