"""
Base agent class providing common functionality for all agents.
"""
import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_openai import ChatOpenAI

from ..core.config import get_settings
from ..core.langsmith_config import LangSmithTracer, log_agent_interaction, trace_agent_method
from ..database.client import get_database
from ..database.models import AgentInteractionCreate, AgentMetricBase

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all agents in the multiagent system"""
    
    def __init__(self, agent_type: str):
        self.agent_type = agent_type
        self.agent_name = agent_type  # For LangSmith tracing
        self.settings = get_settings()
        self.llm = ChatOpenAI(
            model=self.settings.openai_model,
            api_key=self.settings.openai_api_key,
            temperature=0.1
        )
        self._metrics: List[Dict[str, Any]] = []
        
    @abstractmethod
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process the current state and return updated state"""
        pass
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Get the system prompt for this agent"""
        pass
    
    async def _record_interaction(
        self,
        state: Dict[str, Any],
        request_data: Dict[str, Any],
        response_data: Dict[str, Any],
        processing_time_ms: int,
        success: bool = True,
        error_message: Optional[str] = None
    ) -> None:
        """Record agent interaction in database and LangSmith"""
        try:
            # Record in database
            db = await get_database()
            interaction = AgentInteractionCreate(
                customer_id=state["customer_id"],
                agent_type=self.agent_type,
                interaction_type="process",
                request_data=request_data,
                response_data=response_data,
                processing_time_ms=processing_time_ms,
                success=success,
                error_message=error_message
            )
            await db.create_interaction(interaction)
            
            # Also log to LangSmith for tracing
            log_agent_interaction(
                agent_name=self.agent_type,
                input_data=request_data,
                output_data=response_data,
                processing_time_ms=processing_time_ms,
                success=success,
                error_message=error_message,
                metadata={
                    "customer_id": state.get("customer_id"),
                    "interaction_type": "process"
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to record interaction for {self.agent_type}: {e}")
    
    async def _record_metric(
        self,
        metric_name: str,
        metric_value: float,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Record performance metric"""
        try:
            db = await get_database()
            metric = AgentMetricBase(
                agent_type=self.agent_type,
                metric_name=metric_name,
                metric_value=metric_value,
                metadata=metadata
            )
            await db.record_agent_metric(metric)
        except Exception as e:
            logger.error(f"Failed to record metric for {self.agent_type}: {e}")
    
    def _update_state(self, state: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
        """Safely update state with new data"""
        # Update current agent
        state["current_agent"] = self.agent_type
        
        # Add to agent history
        if "agent_history" not in state:
            state["agent_history"] = []
        if self.agent_type not in state["agent_history"]:
            state["agent_history"].append(self.agent_type)
        
        # Apply updates
        for key, value in updates.items():
            state[key] = value
        
        return state
    
    def _add_error(self, state: Dict[str, Any], error: str) -> None:
        """Add error to state"""
        if "errors" not in state:
            state["errors"] = []
        state["errors"].append(f"{self.agent_type}: {error}")
        logger.error(f"Agent {self.agent_type} error: {error}")
    
    def _add_action(self, state: Dict[str, Any], action: str, details: Dict[str, Any] = None) -> None:
        """Add action taken to state"""
        if "actions_taken" not in state:
            state["actions_taken"] = []
        
        action_record = {
            "agent": self.agent_type,
            "action": action,
            "timestamp": time.time(),
            "details": details or {}
        }
        state["actions_taken"].append(action_record)
        logger.info(f"Agent {self.agent_type} action: {action}")
    
    @trace_agent_method("llm_call", ["llm", "openai"])
    async def _call_llm(
        self,
        messages: List[BaseMessage],
        temperature: Optional[float] = None
    ) -> str:
        """Call LLM with error handling and retry logic"""
        max_retries = self.settings.max_agent_retries
        
        for attempt in range(max_retries):
            try:
                with LangSmithTracer(
                    operation_name="llm_invocation",
                    agent_name=self.agent_type,
                    tags=["llm", "openai", f"attempt_{attempt + 1}"],
                    metadata={
                        "model": self.settings.openai_model,
                        "temperature": temperature,
                        "attempt": attempt + 1,
                        "max_retries": max_retries
                    }
                ) as tracer:
                    if temperature is not None:
                        llm = ChatOpenAI(
                            model=self.settings.openai_model,
                            api_key=self.settings.openai_api_key,
                            temperature=temperature
                        )
                    else:
                        llm = self.llm
                    
                    tracer.add_metadata("message_count", len(messages))
                    response = await llm.ainvoke(messages)
                    tracer.add_metadata("response_length", len(response.content))
                    return response.content
                
            except Exception as e:
                logger.warning(f"LLM call attempt {attempt + 1} failed: {e}")
                if attempt == max_retries - 1:
                    raise e
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
    
    def _create_messages(self, state: Dict[str, Any], user_input: str) -> List[BaseMessage]:
        """Create message list for LLM call"""
        messages = [
            HumanMessage(content=self.get_system_prompt())
        ]
        
        # Add conversation context if available
        if "conversation_context" in state and state["conversation_context"]:
            context_msg = f"Context: {state['conversation_context']}"
            messages.append(HumanMessage(content=context_msg))
        
        # Add current user input
        messages.append(HumanMessage(content=user_input))
        
        return messages
    
    async def _with_timeout(self, coro, timeout_seconds: Optional[int] = None):
        """Execute coroutine with timeout"""
        timeout = timeout_seconds or self.settings.agent_timeout_seconds
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError:
            raise TimeoutError(f"Agent {self.agent_type} timed out after {timeout} seconds")
    
    def _extract_entities(self, text: str) -> Dict[str, Any]:
        """Basic entity extraction - can be enhanced with NER"""
        entities = {}
        
        # Simple pattern matching for common entities
        import re
        
        # Phone numbers
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        phones = re.findall(phone_pattern, text)
        if phones:
            entities["phones"] = phones
        
        # Email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            entities["emails"] = emails
        
        # Dates (simple patterns)
        date_pattern = r'\b\d{1,2}/\d{1,2}/\d{4}\b|\b\d{1,2}-\d{1,2}-\d{4}\b'
        dates = re.findall(date_pattern, text)
        if dates:
            entities["dates"] = dates
        
        # Times
        time_pattern = r'\b\d{1,2}:\d{2}(?:\s*[APap][Mm])?\b'
        times = re.findall(time_pattern, text)
        if times:
            entities["times"] = times
        
        return entities
    
    def _classify_intent(self, text: str) -> str:
        """Basic intent classification - can be enhanced with ML model"""
        text_lower = text.lower()
        
        # Emergency patterns
        emergency_keywords = ["emergency", "urgent", "help", "crisis", "911"]
        if any(keyword in text_lower for keyword in emergency_keywords):
            return "emergency"
        
        # Appointment patterns
        appointment_keywords = ["appointment", "schedule", "book", "meeting", "available"]
        if any(keyword in text_lower for keyword in appointment_keywords):
            return "appointment"
        
        # Information request patterns
        info_keywords = ["what", "how", "when", "where", "who", "why", "information"]
        if any(keyword in text_lower for keyword in info_keywords):
            return "information_request"
        
        # Complaint patterns
        complaint_keywords = ["problem", "issue", "complaint", "wrong", "error", "broken"]
        if any(keyword in text_lower for keyword in complaint_keywords):
            return "complaint"
        
        return "general_inquiry"
    
    def _analyze_sentiment(self, text: str) -> str:
        """Basic sentiment analysis - can be enhanced with ML model"""
        text_lower = text.lower()
        
        positive_words = ["good", "great", "excellent", "happy", "satisfied", "thank", "appreciate"]
        negative_words = ["bad", "terrible", "awful", "angry", "frustrated", "hate", "disappointed"]
        
        positive_score = sum(1 for word in positive_words if word in text_lower)
        negative_score = sum(1 for word in negative_words if word in text_lower)
        
        if positive_score > negative_score:
            return "positive"
        elif negative_score > positive_score:
            return "negative"
        else:
            return "neutral"