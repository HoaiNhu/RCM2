"""
API package - exports main API router
"""
# Import v1 router
from .v1 import router as v1_router

# For backward compatibility, also import old routes if needed
try:
    from .routes import api_router as legacy_router
except:
    legacy_router = None

# Export v1 router as main router
api_router = v1_router

__all__ = ['api_router', 'v1_router']
