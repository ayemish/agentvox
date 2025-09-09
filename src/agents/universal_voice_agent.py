"""
Universal Voice Agent - Core framework that works across all industries
with configurable industry-specific overlays.
"""
import logging
import time
from typing import Any, Dict, Optional

from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent
from ..core.industry_config import IndustryConfig, get_industry_config

logger = logging.getLogger(__name__)


class UniversalVoiceAgent(BaseAgent):
    """Universal voice agent that adapts to any industry configuration"""
    
    def __init__(self, industry_name: str, client_id: Optional[str] = None):
        super().__init__("universal_voice_agent")
        self.industry_config = get_industry_config(industry_name, client_id)
        self.client_id = client_id
        
    def get_system_prompt(self) -> str:
        return f"""You are a professional {self.industry_config.display_name} customer service agent.

Industry: {self.industry_config.display_name}
Your expertise includes: {', '.join([st.name for st in self.industry_config.service_types])}

Your responsibilities:
1. Assess customer needs and urgency level
2. Qualify leads and gather necessary information  
3. Handle emergency situations with appropriate protocols
4. Schedule appointments and provide pricing information
5. Deliver exceptional customer service

Emergency indicators for {self.industry_config.name}: {', '.join(self.industry_config.urgency_keywords)}

Qualification questions to ask:
{chr(10).join('- ' + q for q in self.industry_config.qualification_questions)}

Service offerings:
{chr(10).join(f'- {st.name}: {st.description} ({st.duration_minutes} min)' for st in self.industry_config.service_types)}

Compliance requirements: {', '.join(self.industry_config.compliance_requirements)}

Business hours: {self._format_business_hours()}

Your tone should be:
- Professional and knowledgeable about {self.industry_config.name}
- Empathetic to customer concerns
- Confident in your expertise
- Solution-focused and helpful
- Appropriately urgent for emergency situations"""
    
    def _format_business_hours(self) -> str:
        """Format business hours for display"""
        hours_text = []
        for day, hours in self.industry_config.business_hours.items():
            if hours.get('closed'):
                hours_text.append(f"{day.title()}: Closed")
            else:
                hours_text.append(f"{day.title()}: {hours['start']} - {hours['end']}")
        return ', '.join(hours_text)
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process customer interaction using universal cognitive framework"""
        start_time = time.time()
        
        try:
            logger.info(f"Universal agent processing for {self.industry_config.name} - customer {state['customer_id']}")
            
            # Universal cognitive pathway
            context = await self._get_customer_context(state)
            intent = await self._classify_intent(state)
            urgency = await self._assess_urgency(state)
            
            self._add_action(state, "universal_analysis", {
                "industry": self.industry_config.name,
                "intent": intent,
                "urgency": urgency
            })
            
            # Route to appropriate handler based on universal patterns
            if urgency in ["critical", "emergency"]:
                result = await self._handle_emergency(state, context, urgency)
            elif intent == "booking":
                result = await self._handle_booking(state, context)
            elif context.get("lifecycle_stage") == "customer":
                result = await self._handle_existing_customer(state, context)
            else:
                result = await self._handle_new_lead(state, context)
            
            # Update state with results
            updates = {
                "industry_context": {
                    "industry": self.industry_config.name,
                    "intent": intent,
                    "urgency": urgency,
                    "customer_context": context
                },
                "response": result["response"],
                "conversation_context": {
                    **state.get("conversation_context", {}),
                    "industry_processed": True,
                    "industry_name": self.industry_config.name
                }
            }
            
            # Set next agent based on result
            if result.get("requires_appointment"):
                updates["next_agent"] = "appointment"
            elif result.get("requires_communication"):
                updates["next_agent"] = "communication"
            elif result.get("requires_ghl_sync"):
                updates["next_agent"] = "crm_integration"
            else:
                updates["next_agent"] = "response"
            
            # Record metrics
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_metric("processing_time_ms", processing_time, {
                "industry": self.industry_config.name,
                "intent": intent,
                "urgency": urgency
            })
            await self._record_interaction(
                state=state,
                request_data={
                    "message": state.get("current_message", ""),
                    "industry": self.industry_config.name
                },
                response_data=result,
                processing_time_ms=processing_time,
                success=True
            )
            
            logger.info(f"Universal agent completed processing for {self.industry_config.name}")
            return self._update_state(state, updates)
            
        except Exception as e:
            logger.error(f"Universal agent error for {self.industry_config.name}: {e}")
            self._add_error(state, f"Universal processing failed: {str(e)}")
            
            fallback_response = await self._generate_fallback_response(state)
            
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_interaction(
                state=state,
                request_data={"message": state.get("current_message", "")},
                response_data={"error": str(e), "fallback": True},
                processing_time_ms=processing_time,
                success=False,
                error_message=str(e)
            )
            
            return self._update_state(state, {
                "response": fallback_response,
                "next_agent": "communication"
            })
    
    async def _get_customer_context(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Get customer context including industry-specific information"""
        
        base_context = {
            "customer_id": state.get("customer_id"),
            "phone": state.get("phone_number"),
            "channel": state.get("channel"),
            "lifecycle_stage": state.get("customer_data", {}).get("lifecycle_stage", "lead"),
            "interaction_history": state.get("customer_data", {}).get("interaction_history", []),
            "industry": self.industry_config.name
        }
        
        # Add industry-specific context
        customer_data = state.get("customer_data", {})
        if customer_data:
            # Extract industry-relevant information
            if self.industry_config.name == "plumbing":
                base_context["property_type"] = customer_data.get("property_type", "unknown")
                base_context["previous_service_calls"] = len([
                    i for i in base_context["interaction_history"] 
                    if i.get("agent_type") == "appointment_agent"
                ])
            elif self.industry_config.name == "dental":
                base_context["has_insurance"] = customer_data.get("has_insurance", False)
                base_context["last_cleaning"] = customer_data.get("last_cleaning_date")
        
        return base_context
    
    async def _classify_intent(self, state: Dict[str, Any]) -> str:
        """Classify customer intent using industry-specific patterns"""
        
        message = state.get("current_message", "").lower()
        
        # Check industry-specific emergency keywords first
        if any(keyword in message for keyword in self.industry_config.urgency_keywords):
            return "emergency"
        
        # Check for booking/scheduling intent
        booking_keywords = ["appointment", "schedule", "book", "available", "when can"]
        if any(keyword in message for keyword in booking_keywords):
            return "booking"
        
        # Check for service-specific intents
        for service_type in self.industry_config.service_types:
            service_keywords = service_type.name.lower().split()
            if any(keyword in message for keyword in service_keywords):
                return f"service_request_{service_type.name.lower().replace(' ', '_')}"
        
        # Check for pricing inquiry
        pricing_keywords = ["cost", "price", "how much", "estimate", "quote"]
        if any(keyword in message for keyword in pricing_keywords):
            return "pricing_inquiry"
        
        # Default classification using base agent logic
        return super()._classify_intent(message)
    
    async def _assess_urgency(self, state: Dict[str, Any]) -> str:
        """Assess urgency using industry-specific emergency handler"""
        
        transcript = state.get("current_message", "")
        context = await self._get_customer_context(state)
        
        # Use industry-specific emergency handler
        try:
            severity = await self.industry_config.emergency_handler.assess_severity(transcript, context)
            return severity
        except Exception as e:
            logger.error(f"Error assessing urgency with industry handler: {e}")
            # Fall back to basic urgency assessment
            return "medium" if any(
                keyword in transcript.lower() 
                for keyword in ["urgent", "asap", "emergency"]
            ) else "normal"
    
    async def _handle_emergency(
        self, 
        state: Dict[str, Any], 
        context: Dict[str, Any], 
        urgency: str
    ) -> Dict[str, Any]:
        """Handle emergency situations using industry-specific protocols"""
        
        transcript = state.get("current_message", "")
        
        try:
            # Use industry-specific emergency handler
            emergency_response = await self.industry_config.emergency_handler.generate_response(
                transcript, context, urgency
            )
            
            return {
                "response": {
                    "message": emergency_response,
                    "agent": self.agent_type,
                    "emergency_handled": True,
                    "urgency_level": urgency,
                    "industry": self.industry_config.name
                },
                "requires_appointment": urgency in ["critical", "emergency"],
                "requires_communication": True,
                "priority_escalation": urgency == "critical"
            }
            
        except Exception as e:
            logger.error(f"Error handling emergency: {e}")
            return {
                "response": {
                    "message": "I understand this is urgent. Let me connect you with our emergency team immediately.",
                    "agent": self.agent_type,
                    "emergency_handled": True,
                    "fallback": True
                },
                "requires_appointment": True,
                "requires_communication": True
            }
    
    async def _handle_booking(self, state: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle booking requests using industry-specific logic"""
        
        # Determine service type from message
        message = state.get("current_message", "").lower()
        service_type = "general"
        
        for service in self.industry_config.service_types:
            if any(word in message for word in service.name.lower().split()):
                service_type = service.name.lower().replace(' ', '_')
                break
        
        try:
            # Get available slots using industry booking logic
            available_slots = await self.industry_config.booking_logic.get_available_slots(
                service_type=service_type,
                urgency=state.get("urgency", "normal"),
                preferred_times=state.get("entities", {}).get("times", [])
            )
            
            # Calculate pricing
            pricing = await self.industry_config.booking_logic.calculate_pricing(
                service_type=service_type,
                urgency=state.get("urgency", "normal"),
                time_of_day="business_hours",  # Would be calculated from current time
                day_of_week="weekday"  # Would be calculated from current date
            )
            
            # Generate response
            slots_text = ""
            if available_slots:
                slots_text = "I have availability at: " + ", ".join([
                    f"{slot.get('date')} at {slot.get('time')}" 
                    for slot in available_slots[:3]
                ])
            
            pricing_text = ""
            if pricing.get("price_range"):
                price_range = pricing["price_range"]
                pricing_text = f"The estimated cost is ${price_range['min']}-${price_range['max']}"
                if pricing.get("diagnostic_fee", 0) > 0:
                    pricing_text += f" plus a ${pricing['diagnostic_fee']} diagnostic fee"
            
            response_message = f"I can help you schedule {service_type.replace('_', ' ')} service. {slots_text}. {pricing_text}. Which time works best for you?"
            
            return {
                "response": {
                    "message": response_message,
                    "agent": self.agent_type,
                    "service_type": service_type,
                    "available_slots": available_slots,
                    "pricing": pricing,
                    "industry": self.industry_config.name
                },
                "requires_appointment": True,
                "service_details": {
                    "type": service_type,
                    "pricing": pricing,
                    "availability": available_slots
                }
            }
            
        except Exception as e:
            logger.error(f"Error handling booking: {e}")
            return {
                "response": {
                    "message": f"I can help you schedule {service_type.replace('_', ' ')} service. Let me check our availability and get back to you with options.",
                    "agent": self.agent_type,
                    "booking_error": str(e)
                },
                "requires_appointment": True
            }
    
    async def _handle_existing_customer(self, state: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle existing customer interactions"""
        
        customer_name = context.get("customer_data", {}).get("first_name", "")
        greeting = f"Hello {customer_name}! " if customer_name else "Welcome back! "
        
        # Check for service history
        interaction_count = len(context.get("interaction_history", []))
        
        message = f"{greeting}I see you've worked with us before. How can I help you today?"
        
        if interaction_count > 3:
            message = f"{greeting}As one of our valued customers, I'm here to help with any {self.industry_config.name} needs you have."
        
        return {
            "response": {
                "message": message,
                "agent": self.agent_type,
                "customer_recognized": True,
                "interaction_count": interaction_count,
                "industry": self.industry_config.name
            },
            "requires_communication": False,
            "personalization_applied": True
        }
    
    async def _handle_new_lead(self, state: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle new lead qualification"""
        
        # Use industry-specific qualification questions
        qualification_questions = self.industry_config.qualification_questions[:2]  # First 2 questions
        
        service_overview = f"We specialize in {', '.join([st.name for st in self.industry_config.service_types[:3]])}"
        
        message = f"Thank you for contacting us! {service_overview}. To better assist you, {qualification_questions[0]}"
        
        return {
            "response": {
                "message": message,
                "agent": self.agent_type,
                "qualification_started": True,
                "next_questions": qualification_questions[1:],
                "service_types": [st.name for st in self.industry_config.service_types],
                "industry": self.industry_config.name
            },
            "requires_communication": False,
            "lead_qualification": True
        }
    
    async def _generate_fallback_response(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate fallback response when processing fails"""
        
        return {
            "message": f"Thank you for contacting our {self.industry_config.display_name} team. I'm here to help you with your needs. How can I assist you today?",
            "agent": self.agent_type,
            "industry": self.industry_config.name,
            "fallback": True,
            "services_available": [st.name for st in self.industry_config.service_types],
            "business_hours": self._format_business_hours()
        }