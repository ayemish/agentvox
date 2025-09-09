"""
LangGraph multiagent orchestration graph.
Defines the workflow and routing between different agents.
"""
import logging
from typing import Any, Dict, List, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from ..agents.appointment_agent import AppointmentAgent
from ..agents.communication_agent import CommunicationAgent
from ..agents.context_agent import ContextAgent
from ..agents.customer_journey_agent import CustomerJourneyAgent
from ..agents.data_agent import DataAgent
from ..agents.emergency_agent import EmergencyAgent
from ..agents.crm_integration_agent import CRMIntegrationAgent
from ..agents.voice_processing_agent import VoiceProcessingAgent
from ..agents.master_orchestrator import MasterOrchestrator
from ..agents.universal_voice_agent import UniversalVoiceAgent

logger = logging.getLogger(__name__)


class AgentState(TypedDict):
    """Shared state passed between agents"""
    # Core data
    customer_id: str
    phone_number: str
    channel: str
    
    # Messages and context
    messages: List[BaseMessage]
    current_message: str
    conversation_context: Dict[str, Any]
    
    # Processing results
    voice_data: Dict[str, Any]
    transcription: str
    intent: str
    entities: Dict[str, Any]
    sentiment: str
    
    # Customer data
    customer_data: Dict[str, Any]
    journey_stage: str
    priority_level: int
    
    # Agent routing
    current_agent: str
    next_agent: str
    agent_history: List[str]
    
    # Response data
    response: Dict[str, Any]
    actions_taken: List[Dict[str, Any]]
    requires_followup: bool
    
    # Error handling
    errors: List[str]
    retry_count: int
    
    # Integration data
    ghl_data: Dict[str, Any]
    appointment_data: Dict[str, Any]
    
    # Emergency handling
    is_emergency: bool
    emergency_type: str


class VoiceAgentGraph:
    """LangGraph implementation for multiagent voice processing"""
    
    def __init__(self):
        self.agents = self._initialize_agents()
        self.graph = self._build_graph()
        self.checkpointer = MemorySaver()
        
    def _initialize_agents(self) -> Dict[str, Any]:
        """Initialize all agents"""
        return {
            "master_orchestrator": MasterOrchestrator(),
            "voice_processing": VoiceProcessingAgent(),
            "customer_journey": CustomerJourneyAgent(), 
            "crm_integration": CRMIntegrationAgent("plumbing", "demo_client"),
            "communication": CommunicationAgent(),
            "data": DataAgent(),
            "emergency": EmergencyAgent(),
            "appointment": AppointmentAgent(),
            "context": ContextAgent()
        }
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        
        # Create the state graph
        graph = StateGraph(AgentState)
        
        # Add all agent nodes
        for agent_name, agent in self.agents.items():
            graph.add_node(agent_name, agent.process)
        
        # Add routing logic node
        graph.add_node("route_request", self._route_request)
        graph.add_node("handle_response", self._handle_response)
        
        # Define the workflow edges
        self._add_graph_edges(graph)
        
        # Set entry and exit points
        graph.set_entry_point("master_orchestrator")
        graph.set_finish_point("handle_response")
        
        return graph
    
    def _add_graph_edges(self, graph: StateGraph) -> None:
        """Add edges to define agent routing"""
        
        # Master orchestrator routes to initial processing
        graph.add_edge("master_orchestrator", "route_request")
        
        # Route request determines next agent
        graph.add_conditional_edges(
            "route_request",
            self._determine_next_agent,
            {
                "emergency": "emergency",
                "voice_processing": "voice_processing", 
                "appointment": "appointment",
                "crm_integration": "crm_integration",
                "customer_journey": "customer_journey",
                "communication": "communication",
                "data": "data",
                "context": "context",
                "response": "handle_response"
            }
        )
        
        # All agents can route back to routing logic or to response
        for agent_name in self.agents.keys():
            if agent_name != "master_orchestrator":
                graph.add_conditional_edges(
                    agent_name,
                    self._check_completion,
                    {
                        "continue": "route_request",
                        "complete": "handle_response",
                        "emergency": "emergency"
                    }
                )
    
    async def _route_request(self, state: AgentState) -> AgentState:
        """Route request to appropriate agent based on current state"""
        logger.info(f"Routing request for customer {state['customer_id']}")
        
        # Emergency check first
        if state.get("is_emergency", False):
            state["next_agent"] = "emergency"
            return state
        
        # If no current agent set, start with voice processing for voice channels
        if not state.get("current_agent"):
            if state["channel"] == "voice":
                state["next_agent"] = "voice_processing"
            elif state["channel"] == "sms":
                state["next_agent"] = "communication"
            else:
                state["next_agent"] = "context"
            return state
        
        # Route based on intent and current processing state
        intent = state.get("intent", "")
        
        if "appointment" in intent.lower() or "schedule" in intent.lower():
            state["next_agent"] = "appointment"
        elif "emergency" in intent.lower() or state.get("priority_level", 3) >= 5:
            state["next_agent"] = "emergency"
        elif not state.get("customer_data"):
            state["next_agent"] = "data"
        elif not state.get("crm_data"):
            state["next_agent"] = "crm_integration"
        else:
            state["next_agent"] = "customer_journey"
        
        return state
    
    def _determine_next_agent(self, state: AgentState) -> str:
        """Determine which agent to execute next"""
        return state.get("next_agent", "response")
    
    def _check_completion(self, state: AgentState) -> Literal["continue", "complete", "emergency"]:
        """Check if processing is complete or should continue"""
        
        # Emergency override
        if state.get("is_emergency", False) and state["current_agent"] != "emergency":
            return "emergency"
        
        # Check if we have a response ready
        if state.get("response") and not state.get("requires_followup", False):
            return "complete"
        
        # Continue processing
        return "continue"
    
    async def _handle_response(self, state: AgentState) -> AgentState:
        """Final response handling and cleanup"""
        logger.info(f"Handling final response for customer {state['customer_id']}")
        
        # Ensure response is properly formatted
        if not state.get("response"):
            state["response"] = {
                "message": "I apologize, but I encountered an issue processing your request. Please try again.",
                "success": False,
                "agent": state.get("current_agent", "unknown")
            }
        
        # Add processing metadata
        state["response"]["processing_summary"] = {
            "agents_used": state.get("agent_history", []),
            "total_agents": len(state.get("agent_history", [])),
            "errors": state.get("errors", []),
            "actions_taken": state.get("actions_taken", [])
        }
        
        return state
    
    def compile(self) -> Any:
        """Compile the graph with checkpointing"""
        return self.graph.compile(checkpointer=self.checkpointer)
    
    async def process_request(
        self, 
        customer_id: str,
        phone_number: str,
        channel: str,
        message: str,
        additional_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Process a request through the agent graph"""
        
        # Initialize state
        initial_state: AgentState = {
            "customer_id": customer_id,
            "phone_number": phone_number,
            "channel": channel,
            "messages": [],
            "current_message": message,
            "conversation_context": {},
            "voice_data": {},
            "transcription": message if channel != "voice" else "",
            "intent": "",
            "entities": {},
            "sentiment": "",
            "customer_data": {},
            "journey_stage": "",
            "priority_level": 3,
            "current_agent": "",
            "next_agent": "",
            "agent_history": [],
            "response": {},
            "actions_taken": [],
            "requires_followup": False,
            "errors": [],
            "retry_count": 0,
            "ghl_data": {},
            "appointment_data": {},
            "is_emergency": False,
            "emergency_type": ""
        }
        
        # Add any additional data
        if additional_data:
            initial_state.update(additional_data)
        
        try:
            # Compile and run the graph
            compiled_graph = self.compile()
            
            # Execute the workflow
            config = {"configurable": {"thread_id": f"{customer_id}_{channel}"}}
            result = await compiled_graph.ainvoke(initial_state, config)
            
            logger.info(f"Request processed successfully for customer {customer_id}")
            return result["response"]
            
        except Exception as e:
            logger.error(f"Error processing request for customer {customer_id}: {e}")
            return {
                "message": "I apologize, but I encountered a technical issue. Please try again or contact support.",
                "success": False,
                "error": str(e),
                "agent": "graph_error"
            }


# Global graph instance
_graph_instance = None


def get_voice_agent_graph() -> VoiceAgentGraph:
    """Get the global voice agent graph instance"""
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = VoiceAgentGraph()
    return _graph_instance