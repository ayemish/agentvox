"""
Webhook API endpoints for external integrations
"""

from fastapi import APIRouter
from .vapi_webhooks import router as vapi_router
from .ghl_webhooks import router as ghl_router

# Create main webhooks router
webhooks_router = APIRouter()

# Include sub-routers
webhooks_router.include_router(vapi_router)
webhooks_router.include_router(ghl_router)
