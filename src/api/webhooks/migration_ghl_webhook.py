"""
Migration GHL Webhook Handler
Implements gradual rollout strategy using feature flags
"""
import logging
from typing import Dict, Any
from fastapi import APIRouter, Request, BackgroundTasks

from ...core.feature_flags import get_feature_flags, FeatureFlag
from ...core.optimal_langraph_flow import get_optimal_langraph_flow
from ...agents.master_orchestrator import MasterOrchestrator

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks/ghl", tags=["ghl-migration"])


@router.post("/")
async def migration_ghl_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Migration-ready GHL webhook handler with gradual rollout
    
    Routes customers between current system and optimal system based on feature flags
    """
    try:
        webhook_data = await request.json()
        contact_id = webhook_data.get("contact_id", "unknown")
        
        logger.info(f"🎯 Migration webhook received for contact {contact_id}")
        
        # Validate required fields
        if not contact_id:
            return {"status": "error", "message": "Missing contact ID"}
        
        message_body = webhook_data.get("message", {}).get("body", "")
        if not message_body:
            return {"status": "ignored", "message": "No message content"}
        
        # Get feature flags
        feature_flags = get_feature_flags()
        
        # Determine routing based on migration phase
        if feature_flags.is_enabled(FeatureFlag.OPTIMAL_FULL, contact_id):
            # Phase 5: Full optimal system
            background_tasks.add_task(_process_with_optimal_system, webhook_data)
            return {
                "status": "received",
                "message": "Processing with optimal system (full)",
                "contact_id": contact_id
            }
            
        elif feature_flags.is_enabled(FeatureFlag.OPTIMAL_AGENTS_56, contact_id):
            # Phase 4: Agents 1-6 (Response Generation + Integration)
            background_tasks.add_task(_process_with_optimal_system, webhook_data, agents="1-6")
            return {
                "status": "received", 
                "message": "Processing with optimal system (agents 1-6)",
                "contact_id": contact_id
            }
            
        elif feature_flags.is_enabled(FeatureFlag.OPTIMAL_AGENTS_34, contact_id):
            # Phase 3: Agents 1-4 (Appointment + Data Operations)
            background_tasks.add_task(_process_with_optimal_system, webhook_data, agents="1-4")
            return {
                "status": "received",
                "message": "Processing with optimal system (agents 1-4)", 
                "contact_id": contact_id
            }
            
        elif feature_flags.is_enabled(FeatureFlag.OPTIMAL_AGENTS_12, contact_id):
            # Phase 2: Agents 1-2 (Language + Customer Intelligence)
            background_tasks.add_task(_process_with_hybrid_system, webhook_data, agents="1-2")
            return {
                "status": "received",
                "message": "Processing with hybrid system (agents 1-2)",
                "contact_id": contact_id
            }
            
        else:
            # Phase 1: Current system with critical fixes
            background_tasks.add_task(_process_with_current_system, webhook_data)
            return {
                "status": "received",
                "message": "Processing with current system",
                "contact_id": contact_id
            }
        
    except Exception as e:
        logger.error(f"Migration webhook processing failed: {e}")
        return {
            "status": "error",
            "message": "Webhook processing failed", 
            "error": str(e)
        }


async def _process_with_optimal_system(webhook_data: Dict[str, Any], agents: str = "full"):
    """Process with complete optimal 6-agent system"""
    try:
        logger.info(f"🎯 Processing with optimal system ({agents})")
        
        flow = get_optimal_langraph_flow()
        result = await flow.process_webhook(webhook_data)
        
        logger.info(f"✅ Optimal system completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"❌ Optimal system failed: {e}")
        # Fallback to current system
        await _process_with_current_system(webhook_data)


async def _process_with_hybrid_system(webhook_data: Dict[str, Any], agents: str = "1-2"):
    """Process with partial optimal agents + current system fallback"""
    try:
        logger.info(f"🔄 Processing with hybrid system ({agents})")
        
        # For now, route to optimal system but with limited agents
        # TODO: Implement partial agent processing
        flow = get_optimal_langraph_flow()
        result = await flow.process_webhook(webhook_data)
        
        logger.info(f"✅ Hybrid system completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"❌ Hybrid system failed: {e}")
        # Fallback to current system
        await _process_with_current_system(webhook_data)


async def _process_with_current_system(webhook_data: Dict[str, Any]):
    """Process with current Master Orchestrator system"""
    try:
        logger.info("🔄 Processing with current system")
        
        # Use existing Master Orchestrator
        master_orchestrator = MasterOrchestrator()
        
        # Apply critical fixes if enabled
        feature_flags = get_feature_flags()
        
        # Fix conversation context loading
        if feature_flags.is_enabled(FeatureFlag.FIXED_CONVERSATION_CONTEXT):
            # Load conversation history before processing
            await master_orchestrator._load_conversation_history(webhook_data)
        
        # Process with current system
        result = await master_orchestrator.process_inbound_message({
            "customer_id": webhook_data.get("contact_id"),
            "message": webhook_data.get("message", {}).get("body", ""),
            "channel": webhook_data.get("customData", {}).get("messageType", "sms"),
            "webhook_data": webhook_data
        })
        
        logger.info(f"✅ Current system completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"❌ Current system failed: {e}")
        # Last resort - just log and return error
        return {"success": False, "error": str(e)}