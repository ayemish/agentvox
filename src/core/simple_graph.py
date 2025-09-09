"""
Simplified LangGraph for MVP/POC
Uses UniversalVoiceAgent as the primary processor with minimal orchestration.
"""
import logging
from typing import Any, Dict, List, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, END

from ..agents.universal_voice_agent import UniversalVoiceAgent
from ..agents.communication_agent import CommunicationAgent

logger = logging.getLogger(__name__)


class SimpleAgentState(TypedDict):
    """Simplified state for MVP/POC"""
    # Core identifiers
    customer_id: str
    phone_number: str
    channel: str
    industry: str
    
    # Current interaction
    current_message: str
    messages: List[BaseMessage]
    
    # Processing results
    intent: str
    urgency: str
    response: Dict[str, Any]
    
    # Context
    conversation_context: Dict[str, Any]
    customer_data: Dict[str, Any]
    
    # Flow control
    current_agent: str
    completed: bool
    errors: List[str]


class SimpleVoiceAgentGraph:
    """Simplified LangGraph for MVP/POC demonstrations"""
    
    def __init__(self, industry: str, client_id: str):
        self.industry = industry
        self.client_id = client_id
        self.universal_agent = UniversalVoiceAgent(industry, client_id)
        self.communication_agent = CommunicationAgent()
        self.graph = self._build_simple_graph()
        self.checkpointer = MemorySaver()
        
    def _build_simple_graph(self) -> StateGraph:
        """Build simplified graph with minimal nodes"""
        
        graph = StateGraph(SimpleAgentState)
        
        # Add main processing nodes
        graph.add_node("universal_processing", self._universal_processing)
        graph.add_node("communication", self._communication_processing)
        graph.add_node("complete", self._complete_processing)
        
        # Simple linear flow with conditional routing
        graph.set_entry_point("universal_processing")
        
        # Conditional routing from universal processing
        graph.add_conditional_edges(
            "universal_processing",
            self._should_communicate,
            {
                "communicate": "communication",
                "complete": "complete"
            }
        )
        
        # Communication always leads to completion
        graph.add_edge("communication", "complete")
        
        # Complete is the end
        graph.add_edge("complete", END)
        
        return graph
    
    async def _universal_processing(self, state: SimpleAgentState) -> SimpleAgentState:
        """Main processing through UniversalVoiceAgent"""
        
        try:
            logger.info(f"Processing with Universal Agent - Industry: {self.industry}")
            
            # Process through universal agent
            result = await self.universal_agent.process(state)
            
            # Update state with results
            state.update({
                "current_agent": "universal_voice_agent",
                "intent": result.get("industry_context", {}).get("intent", "unknown"),
                "urgency": result.get("industry_context", {}).get("urgency", "normal"),
                "response": result.get("response", {}),
                "conversation_context": result.get("conversation_context", {}),
                "customer_data": result.get("customer_data", {})
            })
            
            logger.info(f"Universal processing complete - Intent: {state['intent']}, Urgency: {state['urgency']}")
            
        except Exception as e:
            logger.error(f"Universal processing error: {e}")
            state["errors"].append(f"Universal processing failed: {str(e)}")
            state["response"] = {
                "message": "I apologize, but I'm experiencing technical difficulties. Please try calling back.",
                "agent": "error_handler",
                "success": False
            }
        
        return state
    
    async def _communication_processing(self, state: SimpleAgentState) -> SimpleAgentState:
        """Optional communication processing for multi-channel responses"""
        
        try:
            logger.info("Processing communication enhancements")
            
            # Only process if we need communication enhancements
            if state.get("urgency") in ["high", "critical"] or state.get("intent") == "appointment":
                
                result = await self.communication_agent.process(state)
                
                # Update response with communication enhancements
                enhanced_response = result.get("response", {})
                if enhanced_response:
                    state["response"] = enhanced_response
                    state["conversation_context"].update(
                        result.get("conversation_context", {})
                    )
            
        except Exception as e:
            logger.error(f"Communication processing error: {e}")
            # Don't fail the whole flow for communication issues
            state["errors"].append(f"Communication enhancement failed: {str(e)}")
        
        return state
    
    async def _complete_processing(self, state: SimpleAgentState) -> SimpleAgentState:
        """Complete processing and finalize response"""
        
        logger.info(f"Completing processing for customer {state['customer_id']}")
        
        # Ensure we have a response
        if not state.get("response"):
            state["response"] = {
                "message": "Thank you for contacting us. How can I help you today?",
                "agent": "fallback",
                "industry": self.industry
            }
        
        # Add processing metadata
        response = state["response"]
        response.update({
            "industry": self.industry,
            "client_id": self.client_id,
            "processed_by": "simple_voice_agent_graph",
            "intent_detected": state.get("intent", "unknown"),
            "urgency_level": state.get("urgency", "normal")
        })
        
        state["completed"] = True
        return state
    
    def _should_communicate(self, state: SimpleAgentState) -> Literal["communicate", "complete"]:
        """Determine if additional communication processing is needed"""
        
        # Skip communication for simple responses
        urgency = state.get("urgency", "normal")
        intent = state.get("intent", "unknown")
        
        # High priority items get communication enhancement
        if urgency in ["high", "critical"]:
            return "communicate"
        
        # Appointments might need followup communication
        if intent == "appointment":
            return "communicate"
        
        # Most responses can complete directly
        return "complete"
    
    def compile(self) -> Any:
        """Compile the simplified graph"""
        return self.graph.compile(checkpointer=self.checkpointer)
    
    async def process_request(
        self,
        customer_id: str,
        phone_number: str,
        channel: str,
        message: str,
        additional_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Process request through simplified graph"""
        
        # Initialize simplified state
        initial_state: SimpleAgentState = {
            "customer_id": customer_id,
            "phone_number": phone_number,
            "channel": channel,
            "industry": self.industry,
            "current_message": message,
            "messages": [],
            "intent": "",
            "urgency": "normal",
            "response": {},
            "conversation_context": {},
            "customer_data": {},
            "current_agent": "",
            "completed": False,
            "errors": []
        }
        
        # Add additional data if provided
        if additional_data:
            initial_state.update(additional_data)
        
        try:
            # Compile and run the graph
            compiled_graph = self.compile()
            
            # Execute workflow
            config = {"configurable": {"thread_id": f"{customer_id}_{channel}"}}
            result = await compiled_graph.ainvoke(initial_state, config)
            
            logger.info(f"Simple graph processing completed for customer {customer_id}")
            return result["response"]
            
        except Exception as e:
            logger.error(f"Simple graph processing failed for customer {customer_id}: {e}")
            return {
                "message": "I apologize for the technical difficulty. Please try calling back in a moment.",
                "success": False,
                "error": str(e),
                "agent": "simple_graph_error",
                "industry": self.industry
            }


def get_simple_voice_graph(industry: str, client_id: str) -> SimpleVoiceAgentGraph:
    """Get a simple voice agent graph for the specified industry"""
    return SimpleVoiceAgentGraph(industry, client_id)