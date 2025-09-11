"""
Base agent class providing common functionality for all agents.
"""
import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

from ..core.config import get_settings
from ..core.langsmith_config import LangSmithTracer, log_agent_interaction, trace_agent_method
from ..core.llm_factory import get_llm_for_agent
from ..core.ai_reasoning import get_ai_reasoning
from ..core.state_persistence import get_state_persistence_service
from ..database.client_mvp import get_mvp_database
from ..database.models_mvp import AgentInteractionCreate, AgentMetricBase

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all agents in the multiagent system"""
    
    def __init__(self, agent_type: str):
        self.agent_type = agent_type
        self.agent_name = agent_type  # For LangSmith tracing
        self.settings = get_settings()
        # Use agent-specific model from LLM factory
        self.llm = get_llm_for_agent(agent_type, temperature=0.1)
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
            db = await get_mvp_database()
            interaction = AgentInteractionCreate(
                customer_id=state["customer_id"],
                agent_type=self.agent_type,
                request_data=request_data,
                response_data=response_data,
                processing_time_ms=processing_time_ms,
                success=success,
                error_message=error_message
            )
            await db.record_agent_interaction(interaction)
            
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
            db = await get_mvp_database()
            metric = AgentMetricBase(
                agent_type=self.agent_type,
                metric_name=metric_name,
                metric_value=metric_value,
                metadata=metadata or {}
            )
            await db.record_agent_metric(metric)
        except Exception as e:
            logger.error(f"Failed to record metric for {self.agent_type}: {e}")
    
    async def _persist_state(
        self,
        state: Dict[str, Any],
        save_messages: bool = True,
        save_customer_updates: bool = True
    ) -> None:
        """Persist agent state to Supabase for conversation history"""
        try:
            persistence_service = get_state_persistence_service()
            result = await persistence_service.save_conversation_state(
                state=state,
                save_messages=save_messages,
                save_customer_updates=save_customer_updates
            )
            
            if result:
                logger.info(f"Agent {self.agent_type} persisted state: {list(result.keys())}")
            else:
                logger.warning(f"Agent {self.agent_type} failed to persist state")
                
        except Exception as e:
            logger.error(f"Failed to persist state for {self.agent_type}: {e}")
    
    async def _load_conversation_context(
        self,
        customer_id: str,
        channel: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Load conversation context from Supabase"""
        try:
            persistence_service = get_state_persistence_service()
            context = await persistence_service.load_conversation_context(customer_id, channel)
            
            if context:
                logger.info(f"Agent {self.agent_type} loaded conversation context for customer {customer_id}")
            
            return context
            
        except Exception as e:
            logger.error(f"Failed to load conversation context for {self.agent_type}: {e}")
            return None
    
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
                        llm = get_llm_for_agent(self.agent_type, temperature=temperature)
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
    
    async def _extract_entities(self, text: str, entity_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """AI-powered entity extraction replacing regex patterns"""
        try:
            ai_reasoning = get_ai_reasoning()
            return await ai_reasoning.extract_entities(text, entity_types)
        except Exception as e:
            logger.warning(f"AI entity extraction failed, using fallback: {e}")
            return self._extract_entities_fallback(text)
    
    def _extract_entities_fallback(self, text: str) -> Dict[str, Any]:
        """Fallback regex-based entity extraction"""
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
    
    async def _classify_intent(
        self, 
        text: str, 
        conversation_history: Optional[List[str]] = None,
        customer_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """AI-powered intent classification replacing keyword matching"""
        try:
            ai_reasoning = get_ai_reasoning()
            analysis = await ai_reasoning.analyze_intent(
                message=text,
                conversation_history=conversation_history,
                customer_context=customer_context,
                industry="general"
            )
            return analysis.primary_intent.value
        except Exception as e:
            logger.warning(f"AI intent classification failed, using fallback: {e}")
            return self._classify_intent_fallback(text)
    
    def _classify_intent_fallback(self, text: str) -> str:
        """Fallback keyword-based intent classification"""
        text_lower = text.lower()
        
        # Emergency patterns
        emergency_keywords = ["emergency", "urgent", "help", "crisis", "911"]
        if any(keyword in text_lower for keyword in emergency_keywords):
            return "emergency"
        
        # Appointment patterns
        appointment_keywords = ["appointment", "schedule", "book", "meeting", "available"]
        if any(keyword in text_lower for keyword in appointment_keywords):
            return "appointment_booking"
        
        # Information request patterns
        info_keywords = ["what", "how", "when", "where", "who", "why", "information"]
        if any(keyword in text_lower for keyword in info_keywords):
            return "general_inquiry"
        
        # Complaint patterns
        complaint_keywords = ["problem", "issue", "complaint", "wrong", "error", "broken"]
        if any(keyword in text_lower for keyword in complaint_keywords):
            return "complaint"
        
        return "general_inquiry"
    
    async def _analyze_sentiment(self, text: str) -> str:
        """AI-powered sentiment analysis replacing word counting"""
        try:
            # Use LLM for sophisticated sentiment analysis
            system_prompt = """Analyze the sentiment of the customer message. Consider:
            1. Emotional tone and language
            2. Context and implications
            3. Satisfaction/dissatisfaction indicators
            4. Urgency and stress levels
            
            Return only one word: positive, negative, or neutral"""
            
            messages = [
                HumanMessage(content=f"{system_prompt}\n\nCustomer message: {text}")
            ]
            
            response = await self.llm.ainvoke(messages)
            sentiment = response.content.strip().lower()
            
            # Validate response
            if sentiment in ["positive", "negative", "neutral"]:
                return sentiment
            else:
                return self._analyze_sentiment_fallback(text)
                
        except Exception as e:
            logger.warning(f"AI sentiment analysis failed, using fallback: {e}")
            return self._analyze_sentiment_fallback(text)
    
    def _analyze_sentiment_fallback(self, text: str) -> str:
        """Fallback word-based sentiment analysis"""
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