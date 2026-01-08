"""
Main FastAPI application for LightFM Recommendation System
Clean, production-ready implementation with best practices
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import threading

from .api import api_router
from .core.dependencies import get_lightfm_service
from .core.config import get_settings


# Get settings
settings = get_settings()

# Application metadata
APP_TITLE = settings.PROJECT_NAME
APP_VERSION = settings.PROJECT_VERSION
APP_DESCRIPTION = """
🚀 **Production-ready Recommendation System using LightFM**

## Features
- **Hybrid Filtering**: Combines collaborative + content-based filtering
- **Rich Features**: User rank, location, product categories, tags
- **Cold Start Handling**: Smart recommendations for new users via quiz
- **Performance**: Redis caching for fast responses
- **Fallback Strategy**: Graceful degradation when model unavailable

## Recommendation Strategy
1. **Model-based**: For existing users with LightFM predictions
2. **Cold Start**: Quiz-based preferences + popular products for new users
3. **Fallback**: Similar products or popular items when model unavailable

## Training
Model trained on Google Colab with MongoDB data. Copy `lightfm_model.pkl` to project root.
"""

# Create FastAPI application
app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description=APP_DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router)


# ===== Application Lifecycle =====

def initialize_model_background():
    """Initialize LightFM model in background thread"""
    try:
        print("\n" + "🚀"*30)
        print("  INITIALIZING LIGHTFM RECOMMENDATION SYSTEM")
        print("🚀"*30 + "\n")
        
        # Trigger lazy loading of service
        service = get_lightfm_service()
        
        if service.is_ready():
            print("\n" + "✅"*30)
            print("  MODEL LOADED SUCCESSFULLY")
            print("✅"*30)
        else:
            print("\n" + "⚠️ "*30)
            print("  MODEL NOT FOUND - Using fallback recommendations")
            print(f"  Train model on Google Colab and copy {settings.LIGHTFM_MODEL_PATH}")
            print("⚠️ "*30)
        
        print("\n" + "="*60)
        print("🎉 SERVER IS READY!")
        print("📍 API Docs: http://localhost:8004/docs")
        print("🔍 Health: http://localhost:8004/health")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error initializing model: {e}")
        print("⚠️  Server started but using fallback recommendations\n")


@app.on_event("startup")
async def startup_event():
    """Application startup event"""
    print(f"\n{'='*60}")
    print(f"{APP_TITLE} v{APP_VERSION}")
    print(f"{'='*60}\n")
    
    # Start model initialization in background thread
    thread = threading.Thread(target=initialize_model_background, daemon=True)
    thread.start()
    
    print("✓ Application started successfully")
    print("✓ Model loading in background...\n")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event"""
    print("\n" + "="*60)
    print("Shutting down application...")
    print("="*60 + "\n")


if __name__ == "__main__":
    import uvicorn
    import os
    import sys
    
    # Add project root to Python path for direct execution
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8004,
        reload=True
    )
