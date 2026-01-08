"""
Dependency injection following Dependency Inversion Principle
"""
import pymongo
import redis
from typing import Optional

from .config import get_settings

# Global instances
_db = None
_redis_client = None
_lightfm_service = None


def get_db():
    """Get MongoDB database connection (Singleton)"""
    global _db
    if _db is None:
        settings = get_settings()
        try:
            client = pymongo.MongoClient(settings.mongodb_uri)
            _db = client[settings.MONGODB_DATABASE]
            _db.command("ping")
            print(f"✓ MongoDB connected: {settings.MONGODB_DATABASE}")
        except Exception as e:
            print(f"✗ MongoDB connection failed: {e}")
            _db = None
    return _db


def get_redis() -> Optional[redis.Redis]:
    """Get Redis connection (Singleton)"""
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        try:
            _redis_client = redis.Redis(
                host=settings.UPSTASH_REDIS_HOST,
                port=settings.UPSTASH_REDIS_PORT,
                password=settings.UPSTASH_REDIS_PASSWORD,
                ssl=True,
                decode_responses=True
            )
            _redis_client.ping()
            print("✓ Redis connected")
        except Exception as e:
            print(f"⚠ Redis connection failed: {e}")
            _redis_client = None
    return _redis_client


def get_lightfm_service():
    """Get LightFM recommendation service (Singleton)"""
    global _lightfm_service
    
    if _lightfm_service is None:
        from ..lightfm_service import LightFMRecommendationService
        
        db = get_db()
        redis_client = get_redis()
        
        if db is None:
            raise Exception("Database connection required")
        
        print("\n" + "="*60)
        print("🚀 INITIALIZING LIGHTFM RECOMMENDATION SYSTEM")
        print("="*60)
        
        _lightfm_service = LightFMRecommendationService(
            db=db,
            redis_client=redis_client
        )
        
        print("="*60 + "\n")
    
    return _lightfm_service

