"""
Agent 3: Appointment Intelligence Agent  
Handles all appointment operations with multilingual and multi-industry support
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from ...core.multilingual_state import (
    MultilingualAgentState, CustomerProfile, Industry, SupportedLanguage,
    IndustryServiceCatalog, CRMOperation, CRMSystem
)

logger = logging.getLogger(__name__)


class AppointmentIntelligenceAgent:
    """
    🗓️ Agent 3: Appointment Intelligence & Multi-Industry Scheduling
    
    Responsibilities:
    1. Handle appointment booking across all industries
    2. Manage rescheduling and cancellations  
    3. Check availability across providers/resources
    4. Handle industry-specific scheduling (legal consultations, medical treatments, service calls)
    5. Manage multilingual appointment confirmations
    6. Coordinate with multiple calendar systems (GHL, Boulevard, ServiceTitan)
    """
    
    async def __call__(self, state: MultilingualAgentState) -> MultilingualAgentState:
        """Process appointment requests with industry-specific logic"""
        try:
            logger.info(f"🗓️ Appointment Intelligence processing for customer {state['customer_id']}")
            
            customer_profile = state["customer_profile"]
            intent_analysis = state["intent_analysis"]
            current_message = state["current_message"]
            industry_catalog = state.get("industry_catalog")
            
            if not customer_profile or not intent_analysis:
                state["errors"].append("Missing customer profile or intent analysis")
                state["next_agent"] = "response_generation"
                return state
            
            # Extract appointment details using AI
            appointment_request = await self._extract_appointment_details(
                current_message.content,
                customer_profile.industry,
                customer_profile.preferred_language,
                industry_catalog
            )
            
            # Process based on intent type
            if intent_analysis.primary_intent.value == "appointment_booking":
                result = await self._handle_appointment_booking(appointment_request, customer_profile, state)
            elif intent_analysis.primary_intent.value == "appointment_reschedule":
                result = await self._handle_appointment_reschedule(appointment_request, customer_profile, state)
            elif intent_analysis.primary_intent.value == "appointment_cancel":
                result = await self._handle_appointment_cancellation(appointment_request, customer_profile, state)
            else:
                result = {"success": False, "error": "Unsupported appointment operation"}
            
            # Update state with results
            state["appointment_request"] = appointment_request
            if result.get("crm_operations"):
                state["crm_operations"].extend(result["crm_operations"])
            
            # Queue confirmation message
            if result.get("success"):
                confirmation = await self._generate_appointment_confirmation(
                    appointment_request,
                    customer_profile.preferred_language,
                    result.get("appointment_data", {})
                )
                state["responses_to_send"].append(confirmation)
            
            state["next_agent"] = "integration_orchestrator"
            
            logger.info(f"✅ Appointment processing completed: {result.get('success', False)}")
            return state
            
        except Exception as e:
            logger.error(f"❌ Appointment Intelligence failed: {e}")
            state["errors"].append(f"Appointment processing failed: {str(e)}")
            state["next_agent"] = "response_generation"
            return state
    
    async def _extract_appointment_details(self, 
                                         message: str, 
                                         industry: Industry, 
                                         language: SupportedLanguage,
                                         catalog: Optional[IndustryServiceCatalog]) -> Dict[str, Any]:
        """Extract appointment details using structured AI"""
        
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage, SystemMessage
        from ...core.config import get_settings
        
        settings = get_settings()
        llm = ChatOpenAI(
            model="gpt-4o",
            temperature=0.1,
            api_key=settings.openai_api_key,
            base_url="https://openrouter.ai/api/v1",
        )
        
        # Industry-specific appointment types
        industry_appointments = {
            Industry.IMMIGRATION_LAW: [
                "initial_consultation", "document_review", "status_update",
                "court_preparation", "application_assistance", "emergency_consultation"
            ],
            Industry.MEDICAL_SPAS: [
                "consultation", "botox", "facial", "laser_treatment", 
                "chemical_peel", "dermal_fillers", "follow_up"
            ],
            Industry.PLUMBING: [
                "emergency_repair", "routine_maintenance", "inspection",
                "water_heater_service", "pipe_replacement", "estimate"
            ]
        }
        
        available_services = catalog.services if catalog else []
        appointment_types = industry_appointments.get(industry, ["general_appointment"])
        
        system_prompt = f"""You are an expert appointment scheduling assistant for the {industry.value} industry.

Language: {language.value}
Available appointment types: {appointment_types}
Available services: {[service['name'] for service in available_services]}

Extract appointment details from the customer message:
1. Appointment type/service needed
2. Preferred date and time (if mentioned)
3. Urgency level
4. Special requirements or notes
5. Duration preference
6. Provider/specialist preference (if applicable)

Consider cultural preferences for {language.value}:
- Time zone assumptions
- Business hour expectations
- Scheduling customs
- Family availability considerations"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: '{message}'\n\nExtract structured appointment details.")
        ]
        
        try:
            from pydantic import BaseModel
            from typing import Optional
            
            class AppointmentExtraction(BaseModel):
                service_type: str
                preferred_date: Optional[str]
                preferred_time: Optional[str]
                urgency_level: str
                duration_minutes: Optional[int]
                special_requirements: Optional[str]
                provider_preference: Optional[str]
                confidence: float
                
            structured_llm = llm.with_structured_output(AppointmentExtraction)
            result = await structured_llm.ainvoke(messages)
            
            return result.model_dump()
            
        except Exception as e:
            logger.error(f"Appointment extraction failed: {e}")
            return {
                "service_type": "general_consultation",
                "urgency_level": "normal",
                "confidence": 0.5
            }
    
    async def _handle_appointment_booking(self, 
                                        appointment_request: Dict[str, Any],
                                        customer_profile: CustomerProfile,
                                        state: MultilingualAgentState) -> Dict[str, Any]:
        """Handle new appointment booking"""
        try:
            # Step 1: Check availability
            availability = await self._check_availability(
                appointment_request,
                customer_profile.industry,
                customer_profile.primary_crm
            )
            
            if not availability.get("slots_available"):
                return {
                    "success": False,
                    "error": "No available slots found",
                    "alternative_slots": availability.get("alternative_slots", [])
                }
            
            # Step 2: Create appointment in appropriate system
            crm_operations = []
            
            if customer_profile.primary_crm == CRMSystem.GOHIGHLEVEL:
                # Use existing Fast Function Handler for GHL
                booking_result = await self._book_via_ghl(appointment_request, customer_profile)
                crm_operations.append(CRMOperation(
                    crm_system=CRMSystem.GOHIGHLEVEL,
                    operation_type="create_appointment",
                    data=appointment_request,
                    language_context=customer_profile.preferred_language,
                    success=booking_result.get("success", False)
                ))
            
            elif customer_profile.industry in [Industry.MEDICAL_SPAS, Industry.BEAUTY_SALONS]:
                # Book via Boulevard (future implementation)
                booking_result = await self._book_via_boulevard(appointment_request, customer_profile)
            
            elif customer_profile.industry in [Industry.PLUMBING, Industry.HVAC]:
                # Book via ServiceTitan (future implementation)
                booking_result = await self._book_via_servicetitan(appointment_request, customer_profile)
            
            else:
                booking_result = {"success": False, "error": "Unsupported booking system"}
            
            return {
                "success": booking_result.get("success", False),
                "appointment_data": booking_result.get("appointment_data", {}),
                "crm_operations": crm_operations,
                "confirmation_code": booking_result.get("confirmation_code")
            }
            
        except Exception as e:
            logger.error(f"Appointment booking failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _check_availability(self, 
                                appointment_request: Dict[str, Any],
                                industry: Industry,
                                crm_system: CRMSystem) -> Dict[str, Any]:
        """Check availability across booking systems"""
        
        if crm_system == CRMSystem.GOHIGHLEVEL:
            # Use existing Fast Function Handler
            from ...services.vapi.fast_function_handlers import FastFunctionHandlers
            handler = FastFunctionHandlers()
            
            # Mock availability check for now
            return {
                "slots_available": True,
                "next_available": (datetime.now() + timedelta(days=1)).isoformat(),
                "alternative_slots": [
                    (datetime.now() + timedelta(days=1)).isoformat(),
                    (datetime.now() + timedelta(days=2)).isoformat(),
                    (datetime.now() + timedelta(days=3)).isoformat()
                ]
            }
        
        # Future: Boulevard and ServiceTitan availability checking
        return {"slots_available": True}
    
    async def _book_via_ghl(self, appointment_request: Dict[str, Any], customer_profile: CustomerProfile) -> Dict[str, Any]:
        """Book appointment via GoHighLevel"""
        try:
            from ...services.vapi.fast_function_handlers import FastFunctionHandlers
            handler = FastFunctionHandlers()
            
            # Prepare booking parameters
            booking_params = {
                "phone": customer_profile.phone,
                "service_type": appointment_request.get("service_type", "consultation"),
                "preferred_date": appointment_request.get("preferred_date"),
                "preferred_time": appointment_request.get("preferred_time"),
                "notes": appointment_request.get("special_requirements", "")
            }
            
            # Use existing appointment booking handler
            result = await handler.handle_book_appointment_fast(booking_params, "appointment-booking")
            
            return {
                "success": result.get("success", False),
                "appointment_data": result.get("appointment", {}),
                "confirmation_code": result.get("confirmation_id"),
                "error": result.get("error")
            }
            
        except Exception as e:
            logger.error(f"GHL booking failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _book_via_boulevard(self, appointment_request: Dict[str, Any], customer_profile: CustomerProfile) -> Dict[str, Any]:
        """Book appointment via Boulevard (future implementation)"""
        # TODO: Implement Boulevard API integration
        logger.info("🔄 Boulevard booking - not yet implemented")
        return {"success": False, "error": "Boulevard booking not yet implemented"}
    
    async def _book_via_servicetitan(self, appointment_request: Dict[str, Any], customer_profile: CustomerProfile) -> Dict[str, Any]:
        """Book appointment via ServiceTitan (future implementation)"""
        # TODO: Implement ServiceTitan API integration  
        logger.info("🔄 ServiceTitan booking - not yet implemented")
        return {"success": False, "error": "ServiceTitan booking not yet implemented"}
    
    async def _handle_appointment_reschedule(self, 
                                           appointment_request: Dict[str, Any],
                                           customer_profile: CustomerProfile,
                                           state: MultilingualAgentState) -> Dict[str, Any]:
        """Handle appointment rescheduling"""
        # Implementation for rescheduling logic
        logger.info("🔄 Appointment rescheduling")
        return {"success": True, "message": "Rescheduling functionality to be implemented"}
    
    async def _handle_appointment_cancellation(self,
                                             appointment_request: Dict[str, Any], 
                                             customer_profile: CustomerProfile,
                                             state: MultilingualAgentState) -> Dict[str, Any]:
        """Handle appointment cancellation"""
        # Implementation for cancellation logic
        logger.info("🔄 Appointment cancellation")
        return {"success": True, "message": "Cancellation functionality to be implemented"}
    
    async def _generate_appointment_confirmation(self,
                                               appointment_request: Dict[str, Any],
                                               language: SupportedLanguage,
                                               appointment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate multilingual appointment confirmation"""
        
        # Multilingual confirmation templates
        confirmations = {
            SupportedLanguage.ENGLISH: "✅ Your {service} appointment has been scheduled for {date} at {time}. Confirmation: {confirmation_code}",
            SupportedLanguage.SPANISH: "✅ Su cita de {service} ha sido programada para {date} a las {time}. Confirmación: {confirmation_code}",
            SupportedLanguage.RUSSIAN: "✅ Ваша встреча {service} назначена на {date} в {time}. Подтверждение: {confirmation_code}",
            # Add more languages...
        }
        
        template = confirmations.get(language, confirmations[SupportedLanguage.ENGLISH])
        
        from ...core.multilingual_state import MultilingualResponse, Channel
        
        return MultilingualResponse(
            primary_language=language,
            content=template.format(
                service=appointment_request.get("service_type", "appointment"),
                date=appointment_data.get("date", "TBD"),
                time=appointment_data.get("time", "TBD"),
                confirmation_code=appointment_data.get("confirmation_code", "TBD")
            ),
            channel=Channel.SMS,  # Default to SMS for confirmations
            culturally_adapted=True
        )