"""Debug and testing endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict
from datetime import datetime
from ...core.dependencies import get_db, get_redis
from ...schemas import InteractionLogRequest

router = APIRouter(prefix="/debug", tags=["Debug & Testing"])


@router.get("/connection", response_model=Dict)
async def test_connections(
    db = Depends(get_db),
    redis_client = Depends(get_redis)
):
    """Test database and Redis connections"""
    try:
        db_status = "connected" if db is not None else "disconnected"
        redis_status = "connected" if redis_client is not None else "disconnected"
        
        # Test database query
        db_test = None
        if db:
            try:
                db.command("ping")
                db_test = "ping successful"
            except Exception as e:
                db_test = f"ping failed: {str(e)}"
        
        # Test Redis query
        redis_test = None
        if redis_client:
            try:
                redis_client.ping()
                redis_test = "ping successful"
            except Exception as e:
                redis_test = f"ping failed: {str(e)}"
        
        return {
            "database": {
                "status": db_status,
                "test": db_test
            },
            "redis": {
                "status": redis_status,
                "test": redis_test
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error testing connections: {str(e)}")


@router.get("/data", response_model=Dict)
async def get_data_stats(
    db = Depends(get_db)
):
    """Get statistics about data in database"""
    try:
        if db is None:
            raise HTTPException(status_code=503, detail="Database not connected")
        
        stats = {
            "users": db.users.count_documents({}),
            "products": db.products.count_documents({}),
            "orders": db.orders.count_documents({}),
            "ratings": db.ratings.count_documents({}),
            "searchHistory": db.searchHistory.count_documents({}) if "searchHistory" in db.list_collection_names() else 0
        }
        
        return {
            "collection_counts": stats,
            "total_documents": sum(stats.values())
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting data stats: {str(e)}")


@router.post("/interaction/log", response_model=Dict)
async def log_interaction(
    request: InteractionLogRequest,
    db = Depends(get_db)
):
    """Log user interaction for future model improvements"""
    try:
        if db is None:
            raise HTTPException(status_code=503, detail="Database not connected")
        
        interaction = {
            "userId": request.user_id,
            "productId": request.product_id,
            "interactionType": request.interaction_type,
            "metadata": request.metadata or {},
            "createdAt": datetime.utcnow()
        }
        
        # Insert into interactions collection
        result = db.interactions.insert_one(interaction)
        
        return {
            "success": True,
            "interaction_id": str(result.inserted_id),
            "message": "Interaction logged successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error logging interaction: {str(e)}")


@router.delete("/cache", response_model=Dict)
async def clear_cache(
    redis_client = Depends(get_redis)
):
    """Clear all Redis cache"""
    try:
        if not redis_client:
            return {"success": False, "message": "Redis not available"}
        
        # Clear all keys matching recommendation patterns
        keys_cleared = 0
        for pattern in ["rec:*", "quiz_rec:*"]:
            keys = redis_client.keys(pattern)
            if keys:
                redis_client.delete(*keys)
                keys_cleared += len(keys)
        
        return {
            "success": True,
            "keys_cleared": keys_cleared,
            "message": f"Cleared {keys_cleared} cache keys"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing cache: {str(e)}")
