"""Recommendation endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict
import json

from ...core.dependencies import get_lightfm_service, get_db, get_redis
from ...schemas import (
    RecommendationRequest,
    PopularRequest,
    QuizRecommendationRequest,
    RecommendationResponse
)
from ...lightfm_service import LightFMRecommendationService
from ...repositories import ProductRepository, UserQuizRepository

router = APIRouter(prefix="/recommend", tags=["Recommendations"])


@router.post("", response_model=RecommendationResponse)
async def get_recommendations(
    request: RecommendationRequest,
    service: LightFMRecommendationService = Depends(get_lightfm_service),
    redis_client = Depends(get_redis)
):
    """
    Get personalized recommendations for a user
    
    - **user_id**: User ID to get recommendations for
    - **product_id**: Optional current product ID for context
    - **n_items**: Number of items to recommend (default: 5)
    """
    try:
        # Check cache first
        cache_key = f"rec:{request.user_id}:{request.product_id or 'none'}:{request.n_items}"
        
        if redis_client:
            cached = redis_client.get(cache_key)
            if cached:
                return RecommendationResponse(
                    recommendations=json.loads(cached),
                    source="cache",
                    user_id=request.user_id
                )
        
        # Get recommendations from service
        recommendations = service.recommend(
            user_id=request.user_id,
            current_product_id=request.product_id,
            n_items=request.n_items
        )
        
        if not recommendations:
            raise HTTPException(status_code=404, detail="No recommendations found for this user")
        
        # Cache result
        if redis_client:
            redis_client.setex(cache_key, 3600, json.dumps(recommendations))
        
        # Determine source based on model status, user existence, and context
        if request.product_id:
            # Context-aware recommendations
            source = "context_aware"
        elif not service.is_ready():
            source = "fallback"
        elif request.user_id not in service.user_mapping:
            source = "cold_start"
        else:
            model_type = service.metadata.get('model_type', 'unknown')
            source = f"model ({model_type})"
        
        return RecommendationResponse(
            recommendations=recommendations,
            source=source,
            user_id=request.user_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating recommendations: {str(e)}")


@router.post("/popular", response_model=Dict)
async def get_popular_products(
    request: PopularRequest,
    db = Depends(get_db)
):
    """
    Get popular products, optionally filtered by category
    
    - **category**: Optional category ID to filter products
    - **n_items**: Number of items to return (default: 5)
    """
    try:
        product_repo = ProductRepository(db)
        n_items = request.n_items if request.n_items else 5
        
        products = product_repo.find_popular(
            limit=n_items,
            category_ids=[request.category] if request.category else None
        )
        
        # If no recommendations found, try without category filter
        if not products and request.category:
            print(f"⚠️  No products found in category {request.category}, trying all products...")
            products = product_repo.find_popular(limit=n_items)
        
        if not products:
            raise HTTPException(
                status_code=404, 
                detail="No products found. Please add products to the database."
            )
        
        recommendations = [str(p['_id']) for p in products]
        
        return {
            "recommendations": recommendations,
            "source": "popular" if not request.category else f"popular (category: {request.category})",
            "category": request.category
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting popular products: {str(e)}")


@router.post("/quiz", response_model=Dict)
async def get_quiz_recommendations(
    request: QuizRecommendationRequest,
    db = Depends(get_db),
    redis_client = Depends(get_redis)
):
    """
    Get recommendations based on quiz responses
    
    - **user_id**: User ID
    - **session_id**: Quiz session ID
    - **n_items**: Number of items to recommend (default: 20)
    """
    try:
        # Check cache
        cache_key = f"quiz_rec:{request.user_id}:{request.session_id}"
        
        if redis_client:
            cached = redis_client.get(cache_key)
            if cached:
                return {
                    "recommendations": json.loads(cached),
                    "source": "cache",
                    "user_id": request.user_id,
                    "session_id": request.session_id
                }
        
        quiz_repo = UserQuizRepository(db)
        product_repo = ProductRepository(db)
        
        n_items = request.n_items if request.n_items else 20
        
        # Get quiz responses
        quiz_responses = quiz_repo.find_by_user_and_session(request.user_id, request.session_id)
        
        recommendations = []
        source = "quiz"
        
        if quiz_responses:
            # Extract preferred categories
            preferred_categories = quiz_repo.extract_preferred_categories(quiz_responses)
            
            if preferred_categories:
                # Get products from preferred categories
                products = product_repo.find_popular(
                    limit=n_items,
                    category_ids=preferred_categories
                )
                recommendations = [str(p['_id']) for p in products]
        
        # Fallback to popular products if no quiz data
        if not recommendations:
            print(f"⚠️  No quiz data for session {request.session_id}, using popular products...")
            products = product_repo.find_popular(limit=n_items)
            recommendations = [str(p['_id']) for p in products]
            source = "popular (no quiz data)"
        
        if not recommendations:
            raise HTTPException(
                status_code=404, 
                detail="No recommendations found. Please add products to the database."
            )
        
        # Cache result
        if redis_client:
            redis_client.setex(cache_key, 3600, json.dumps(recommendations))
        
        return {
            "recommendations": recommendations,
            "source": source,
            "user_id": request.user_id,
            "session_id": request.session_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting quiz recommendations: {str(e)}")
