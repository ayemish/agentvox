"""
Optimal LangGraph Flow Orchestrator
Main workflow that routes through the 6-agent multilingual architecture
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import asyncio

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .multilingual_state import MultilingualAgentState, MultilingualMessage, Channel, MessageDirection, SupportedLanguage
from ..agents.optimal.language_intelligence_agent import LanguageIntelligenceAgent
from ..agents.optimal.customer_intelligence_agent import CustomerIntelligenceAgent
from ..agents.optimal.appointment_intelligence_agent import AppointmentIntelligenceAgent
from ..agents.optimal.data_operations_agent import DataOperationsAgent
from ..agents.optimal.response_generation_agent import ResponseGenerationAgent
from ..agents.optimal.integration_orchestrator_agent import IntegrationOrchestratorAgent

logger = logging.getLogger(__name__)


class OptimalLangGraphFlow:
    """
    🎯 Optimal 6-Agent Multilingual Voice Agent Architecture
    
    Flow: Webhook → Language Intelligence → Customer Intelligence → 
          [Appointment Intelligence | Data Operations] → Response Generation → Integration Orchestrator
    
    Benefits:
    - Type-safe state management
    - No JSON parsing failures
    - Single responsibility agents
    - Complete multilingual support
    - Proper error handling and recovery
    - Full audit trail and database persistence
    """
    
    def __init__(self):
        self.agents = {
            "language_intelligence": LanguageIntelligenceAgent(),
            "customer_intelligence": CustomerIntelligenceAgent(),
            "appointment_intelligence": AppointmentIntelligenceAgent(),
            "data_operations": DataOperationsAgent(),
            "response_generation": ResponseGenerationAgent(),
            "integration_orchestrator": IntegrationOrchestratorAgent()
        }
        
        self.workflow = self._build_workflow()
        
        # Add memory for conversation persistence
        memory = MemorySaver()
        self.app = self.workflow.compile(checkpointer=memory)
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow"""
        
        workflow = StateGraph(MultilingualAgentState)
        
        # Add all agents as nodes
        workflow.add_node("language_intelligence", self.agents["language_intelligence"])
        workflow.add_node("customer_intelligence", self.agents["customer_intelligence"])
        workflow.add_node("appointment_intelligence", self.agents["appointment_intelligence"])
        workflow.add_node("data_operations", self.agents["data_operations"])
        workflow.add_node("response_generation", self.agents["response_generation"])
        workflow.add_node("integration_orchestrator", self.agents["integration_orchestrator"])
        
        # Define the flow routing
        workflow.set_entry_point("language_intelligence")
        
        # Language Intelligence routes to Customer Intelligence or Human Escalation
        workflow.add_conditional_edges(
            "language_intelligence",
            self._route_from_language_intelligence,
            {
                "customer_intelligence": "customer_intelligence",
                "human_escalation": "response_generation",
                "emergency_dispatch": "response_generation"
            }
        )
        
        # Customer Intelligence routes based on intent
        workflow.add_conditional_edges(
            "customer_intelligence", 
            self._route_from_customer_intelligence,
            {
                "appointment_intelligence": "appointment_intelligence",
                "data_operations": "data_operations",
                "response_generation": "response_generation"
            }
        )
        
        # Appointment Intelligence goes to Response Generation
        workflow.add_edge("appointment_intelligence", "response_generation")
        
        # Data Operations goes to Response Generation
        workflow.add_edge("data_operations", "response_generation")
        
        # Response Generation can go to Integration Orchestrator or END
        workflow.add_conditional_edges(
            "response_generation",
            self._route_from_response_generation,
            {
                "integration_orchestrator": "integration_orchestrator", 
                "end": END
            }
        )
        
        # Integration Orchestrator always ends the flow
        workflow.add_edge("integration_orchestrator", END)
        
        return workflow
    
    def _route_from_language_intelligence(self, state: MultilingualAgentState) -> str:
        """Route after language intelligence processing"""
        return state.get("next_agent", "customer_intelligence")
    
    def _route_from_customer_intelligence(self, state: MultilingualAgentState) -> str:
        """Route after customer intelligence processing"""
        return state.get("next_agent", "response_generation")
    
    def _route_from_response_generation(self, state: MultilingualAgentState) -> str:
        """Route after response generation"""
        # If there are CRM operations or responses to send, go to Integration Orchestrator
        if state.get("crm_operations") or state.get("responses_to_send"):
            return "integration_orchestrator"
        return "end"
    
    async def process_webhook(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main entry point for processing webhooks through the optimal flow
        """
        try:
            logger.info(f"🎯 Processing webhook for contact {webhook_data.get('contact_id')}")
            
            # Extract customer information
            customer_id = webhook_data.get("contact_id") or webhook_data.get("phone")
            message_content = webhook_data.get("message", {}).get("body", "")
            channel = webhook_data.get("channel", "sms")
            
            # Validate customer_id before processing
            if not customer_id or customer_id.strip() == "":
                logger.error(f"Invalid or missing customer_id in webhook data: {webhook_data}")
                return {
                    "success": False,
                    "error": "Missing customer_id or contact_id in webhook",
                    "webhook_data_keys": list(webhook_data.keys())
                }
            
            # Handle empty messages
            if not message_content or not message_content.strip():
                logger.warning(f"Empty message received from {customer_id}")
                message_content = "[Customer sent an empty message]"
            
            # Create multilingual message - preserve existing if passed in webhook_data
            if "current_message" in webhook_data and isinstance(webhook_data["current_message"], MultilingualMessage):
                # Use the existing MultilingualMessage with preserved metadata
                current_message = webhook_data["current_message"]
                logger.info(f"🔍 Using existing MultilingualMessage with metadata: {current_message.metadata}")
            else:
                # Create new message if not provided
                current_message = MultilingualMessage(
                    content=message_content,
                    direction=MessageDirection.INBOUND,
                    channel=Channel(channel) if channel in [c.value for c in Channel] else Channel.SMS,
                    timestamp=datetime.now(),
                    metadata=webhook_data.get("metadata", {})  # Preserve any metadata passed in webhook
                )
                logger.info(f"🔍 Created new MultilingualMessage with metadata: {current_message.metadata}")
            
            # Initialize state
            initial_state = MultilingualAgentState(
                customer_id=customer_id,
                current_message=current_message,
                channel=current_message.channel,
                customer_profile=None,
                conversation_history=[],
                industry_catalog=None,
                intent_analysis=None,
                language_detection=None,
                appointment_request=None,
                contact_updates=None,
                payment_operations=[],
                crm_operations=[],
                outbound_campaigns=[],
                responses_to_send=[],
                next_agent="language_intelligence",
                completed=False,
                requires_human_escalation=False,
                requires_clarification=None,
                errors=[],
                webhook_data=webhook_data
            )
            
            # Process through the workflow
            config = {"configurable": {"thread_id": customer_id}}
            
            logger.info("🔄 Starting optimal agent workflow")
            final_state = await self.app.ainvoke(initial_state, config)
            
            # Log final results
            self._log_workflow_results(final_state)
            
            return {
                "success": True,
                "customer_id": customer_id,
                "completed": final_state.get("completed", False),
                "responses_sent": len(final_state.get("responses_to_send", [])),
                "crm_operations": len(final_state.get("crm_operations", [])),
                "errors": final_state.get("errors", [])
            }
            
        except Exception as e:
            logger.error(f"❌ Optimal workflow failed: {e}")
            # Try to get customer_id, but don't default to "unknown"
            customer_id = webhook_data.get("contact_id") or webhook_data.get("phone")
            return {
                "success": False,
                "error": str(e),
                "customer_id": customer_id if customer_id else None
            }
    
    def _log_workflow_results(self, final_state: MultilingualAgentState):
        """Log comprehensive workflow results"""
        
        customer_id = final_state.get("customer_id", "not_provided")
        completed = final_state.get("completed", False)
        errors = final_state.get("errors", [])
        
        # Customer analysis
        customer_profile = final_state.get("customer_profile")
        if customer_profile:
            logger.info(f"👤 Customer: {customer_profile.get_display_name()} ({customer_profile.preferred_language.value})")
        
        # Intent analysis  
        intent_analysis = final_state.get("intent_analysis")
        if intent_analysis:
            logger.info(f"🎯 Intent: {intent_analysis.primary_intent.value} (confidence: {intent_analysis.confidence:.2f})")
        
        # Operations performed
        crm_operations = final_state.get("crm_operations", [])
        successful_ops = [op for op in crm_operations if op.success]
        logger.info(f"🔗 CRM Operations: {len(successful_ops)}/{len(crm_operations)} successful")
        
        # Responses generated
        responses = final_state.get("responses_to_send", [])
        logger.info(f"💬 Responses: {len(responses)} generated")
        
        # Errors
        if errors:
            logger.warning(f"⚠️ Errors: {len(errors)} - {'; '.join(errors[:3])}")
        
        # Overall status
        if completed and not errors:
            logger.info(f"✅ Workflow completed successfully for {customer_id}")
        elif completed and errors:
            logger.warning(f"⚠️ Workflow completed with errors for {customer_id}")
        else:
            logger.error(f"❌ Workflow failed for {customer_id}")
    
    async def process_outbound_campaign(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process outbound campaigns (future implementation)
        """
        logger.info("📢 Outbound campaign processing - not yet implemented")
        
        # TODO: Implement outbound campaign processing
        # Will handle:
        # - Post-op follow-ups for medical spas  
        # - Appointment reminders
        # - Reactivation campaigns for dormant customers
        # - Survey campaigns
        
        return {"success": False, "message": "Outbound campaigns not yet implemented"}


# Singleton instance
_optimal_flow = None

def get_optimal_langraph_flow() -> OptimalLangGraphFlow:
    """Get singleton instance of optimal flow"""
    global _optimal_flow
    if _optimal_flow is None:
        _optimal_flow = OptimalLangGraphFlow()
    return _optimal_flow