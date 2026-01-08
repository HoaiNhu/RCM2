"""
Configuration settings for LightFM Recommendation System
Clean, maintainable configuration following best practices
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application Configuration
    PROJECT_NAME: str = "RCM System - LightFM"
    PROJECT_VERSION: str = "3.0.0"
    
    # MongoDB Configuration
    MONGODB_USERNAME: str
    MONGODB_PASSWORD: str
    MONGODB_DATABASE: str = "test"
    MONGODB_CLUSTER: str = "webbuycake.asd8v.mongodb.net"
    
    # Redis Configuration (Optional - for caching)
    UPSTASH_REDIS_HOST: str = ""
    UPSTASH_REDIS_PORT: int = 6379
    UPSTASH_REDIS_PASSWORD: str = ""
    
    # LightFM Model Configuration
    LIGHTFM_MODEL_PATH: str = "lightfm_model.pkl"
    
    # Cache Configuration
    CACHE_TTL: int = 3600  # 1 hour
    
    # Recommendation Configuration
    DEFAULT_N_ITEMS: int = 5
    MAX_RECOMMENDATIONS: int = 20
    MIN_RATING_THRESHOLD: float = 2.0
    MAX_PRODUCTS_PER_CATEGORY: int = 2  # For diversity
    
    @property
    def mongodb_uri(self) -> str:
        """Generate MongoDB connection URI"""
        return (
            f"mongodb+srv://{self.MONGODB_USERNAME}:{self.MONGODB_PASSWORD}"
            f"@{self.MONGODB_CLUSTER}/?retryWrites=true&w=majority&appName=WebBuyCake"
        )
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance (Singleton pattern)"""
    return Settings()
