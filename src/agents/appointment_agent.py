"""
Appointment Agent - Handles appointment booking, scheduling, and management.
"""
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

import aiohttp
from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent
from ..core.config import get_settings
from ..core.ai_reasoning import ResponseFormat
from ..database.client_mvp import get_mvp_database
from ..database.models_mvp import AppointmentCreate, AppointmentUpdate

logger = logging.getLogger(__name__)


class AppointmentAgent(BaseAgent):
    """Agent specialized in appointment booking and management"""
    
    def __init__(self, industry_name: str = "general", client_id: str = "default"):
        super().__init__("appointment_agent")
        self.settings = get_settings()
        self.industry_name = industry_name
        self.client_id = client_id
        self.business_hours = {
            "monday": {"start": "09:00", "end": "17:00"},
            "tuesday": {"start": "09:00", "end": "17:00"},
            "wednesday": {"start": "09:00", "end": "17:00"},
            "thursday": {"start": "09:00", "end": "17:00"},
            "friday": {"start": "09:00", "end": "17:00"},
            "saturday": {"start": "10:00", "end": "14:00"},
            "sunday": {"closed": True}
        }
        self.service_types = {
            "consultation": {"duration": 60, "price": 0, "description": "Initial consultation"},
            "service_call": {"duration": 120, "price": 150, "description": "On-site service"},
            "follow_up": {"duration": 30, "price": 0, "description": "Follow-up appointment"},
            "emergency": {"duration": 90, "price": 200, "description": "Emergency service"}
        }
    
    def get_system_prompt(self) -> str:
        return """You are an Appointment Agent specializing in booking and managing appointments.

Your responsibilities:
1. Handle appointment requests and booking
2. Check availability and suggest optimal times
3. Manage appointment modifications and cancellations
4. Coordinate with GoHighLevel calendar system
5. Send confirmations and reminders

Services you can book:
- Initial consultations (60 min, free)
- Service calls (120 min, $150)
- Follow-up appointments (30 min, free)
- Emergency services (90 min, $200)

Business hours:
- Monday-Friday: 9:00 AM - 5:00 PM
- Saturday: 10:00 AM - 2:00 PM
- Sunday: Closed

Key principles:
1. Always confirm customer details before booking
2. Suggest 2-3 available time options
3. Clearly communicate service details and pricing
4. Send confirmation via customer's preferred channel
5. Handle conflicts and rescheduling gracefully

Your tone should be:
- Helpful and accommodating
- Clear about availability and requirements
- Professional but friendly
- Solution-focused for scheduling conflicts"""
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process appointment-related requests"""
        start_time = time.time()
        
        try:
            logger.info(f"Appointment agent processing for customer {state['customer_id']}")
            
            # Analyze appointment request
            appointment_request = await self._analyze_appointment_request(state)
            self._add_action(state, "appointment_request_analyzed", appointment_request)
            
            # Handle different appointment scenarios
            if appointment_request["action"] == "book_new":
                result = await self._handle_new_booking(state, appointment_request)
            elif appointment_request["action"] == "reschedule":
                result = await self._handle_reschedule(state, appointment_request)
            elif appointment_request["action"] == "cancel":
                result = await self._handle_cancellation(state, appointment_request)
            elif appointment_request["action"] == "check_status":
                result = await self._handle_status_check(state, appointment_request)
            else:
                result = await self._handle_general_inquiry(state, appointment_request)
            
            # Generate appointment response
            response = await self._generate_appointment_response(state, result, appointment_request)
            
            # Update state with appointment data
            updates = {
                "appointment_data": {
                    "request": appointment_request,
                    "result": result,
                    "processed_at": time.time()
                },
                "response": response,
                "conversation_context": {
                    **state.get("conversation_context", {}),
                    "appointment_handled": True,
                    "service_type": appointment_request.get("service_type")
                }
            }
            
            # Determine next agent
            if result.get("requires_communication"):
                updates["next_agent"] = "communication"
            elif result.get("requires_ghl_sync"):
                updates["next_agent"] = "crm_integration" 
            else:
                updates["next_agent"] = "response"
            
            # Record metrics
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_metric("processing_time_ms", processing_time, {
                "action": appointment_request["action"],
                "service_type": appointment_request.get("service_type")
            })
            await self._record_interaction(
                state=state,
                request_data={
                    "message": state.get("current_message", ""),
                    "appointment_request": appointment_request
                },
                response_data={
                    "result": result,
                    "response": response
                },
                processing_time_ms=processing_time,
                success=True
            )
            
            logger.info(f"Appointment processing completed for customer {state['customer_id']}")
            return self._update_state(state, updates)
            
        except Exception as e:
            logger.error(f"Appointment agent error for customer {state['customer_id']}: {e}")
            self._add_error(state, f"Appointment processing failed: {str(e)}")
            
            # Generate fallback response
            fallback_response = self._generate_fallback_response(state)
            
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
                "appointment_error": str(e),
                "next_agent": "communication"
            })
    
    async def _analyze_appointment_request(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the appointment request from customer message"""
        
        message = state.get("current_message", "").lower()
        entities = state.get("entities", {})
        customer_data = state.get("customer_data", {})
        
        request = {
            "action": "book_new",  # Default action
            "service_type": "consultation",  # Default service
            "preferred_dates": [],
            "preferred_times": [],
            "urgency": "normal",
            "specific_requirements": []
        }
        
        # Determine action type (order matters - more specific patterns first)
        if any(word in message for word in ["cancel", "cancelled"]):
            request["action"] = "cancel"
        elif any(word in message for word in ["reschedule", "change", "move", "different time"]):
            request["action"] = "reschedule"
        elif any(phrase in message for phrase in ["what is my", "when is my", "what time", "my next", "my appointment", "see my", "find my", "check my"]):
            request["action"] = "check_status"
        elif any(word in message for word in ["status", "when is"]):
            request["action"] = "check_status"
        elif any(word in message for word in ["book", "schedule", "new appointment", "available"]):
            request["action"] = "book_new"
        else:
            request["action"] = "general_inquiry"
        
        # Determine service type
        if any(word in message for word in ["emergency", "urgent", "asap"]):
            request["service_type"] = "emergency"
            request["urgency"] = "high"
        elif any(word in message for word in ["consultation", "discuss", "talk"]):
            request["service_type"] = "consultation"
        elif any(word in message for word in ["service", "repair", "fix", "on-site"]):
            request["service_type"] = "service_call"
        elif any(word in message for word in ["follow up", "followup", "check-in"]):
            request["service_type"] = "follow_up"
        
        # Extract dates and times from entities
        if entities.get("dates"):
            request["preferred_dates"] = entities["dates"]
        if entities.get("times"):
            request["preferred_times"] = entities["times"]
        
        # Extract specific requirements
        requirements = []
        if "morning" in message:
            requirements.append("morning_preferred")
        if "afternoon" in message:
            requirements.append("afternoon_preferred")
        if "today" in message:
            requirements.append("same_day")
        if "tomorrow" in message:
            requirements.append("next_day")
        
        request["specific_requirements"] = requirements
        
        # LLM analysis for complex requests
        if not request["preferred_dates"] and not request["preferred_times"]:
            llm_analysis = await self._llm_analyze_appointment_request(state)
            request.update(llm_analysis)
        
        return request
    
    async def _handle_new_booking(
        self, 
        state: Dict[str, Any], 
        request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle new appointment booking"""
        
        # Use Fast Function Handler for real GHL appointment slots
        try:
            from ..services.vapi.fast_function_handlers import FastFunctionHandlers
            handler = FastFunctionHandlers()
            
            # Get customer phone for appointment booking
            customer_phone = state.get("contact_data", {}).get("phone", "")
            if not customer_phone:
                # Try to get from webhook data
                customer_phone = state.get("webhook_data", {}).get("phone", "")
            
            if customer_phone:
                # Use Fast Function Handler to get real available slots
                slots_result = await handler.handle_get_free_slots_fast(
                    {"phone": customer_phone, "service_type": request.get("service_type", "consultation")}, 
                    "appointment-booking"
                )
                
                if slots_result.get("success") and slots_result.get("slots"):
                    available_slots = slots_result["slots"][:3]  # Top 3 options
                    
                    return {
                        "success": True,
                        "message": f"I found available {request['service_type']} appointments. Here are your options:",
                        "suggested_slots": available_slots,
                        "service_details": self.service_types.get(request["service_type"], {}),
                        "requires_confirmation": True,
                        "fast_handler_available": True
                    }
            
        except Exception as e:
            logger.warning(f"Fast Function Handler booking failed, falling back to basic logic: {e}")
        
        # Fallback: Get available slots using basic logic
        available_slots = await self._get_available_slots(
            request.get("service_type", "consultation"),
            request.get("preferred_dates", []),
            request.get("preferred_times", [])
        )
        
        if not available_slots:
            return {
                "success": False,
                "message": "I don't see any available slots for your preferred times. Let me suggest some alternatives.",
                "suggested_slots": await self._get_next_available_slots(request["service_type"]),
                "requires_communication": True
            }
        
        # For now, suggest slots rather than immediately booking
        # In production, this could auto-book if clear preference
        suggested_slots = available_slots[:3]  # Show top 3 options
        
        return {
            "success": True,
            "message": f"I found available {request['service_type']} appointments. Here are your options:",
            "suggested_slots": suggested_slots,
            "service_details": self.service_types.get(request["service_type"], {}),
            "requires_confirmation": True,
            "requires_ghl_sync": True
        }
    
    async def _handle_reschedule(
        self, 
        state: Dict[str, Any], 
        request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle appointment rescheduling"""
        
        # Get existing appointments for customer
        customer_appointments = await self._get_customer_appointments(state["customer_id"])
        
        if not customer_appointments:
            return {
                "success": False,
                "message": "I don't see any existing appointments to reschedule. Would you like to book a new appointment instead?",
                "suggested_action": "book_new",
                "requires_communication": True
            }
        
        # Find the most recent upcoming appointment
        # Handle both local DB format and GHL format
        upcoming_appointments = []
        current_time = datetime.now()
        
        for appt in customer_appointments:
            # Check appointment status (GHL might use different field names)
            status = appt.get("status", appt.get("appointmentStatus", "")).lower()
            if status not in ["scheduled", "confirmed", "booked"]:
                continue
                
            # Parse appointment date (handle different formats)
            appt_time = None
            # Check for scheduled_time first (our mapped field from GHL)
            if "scheduled_time" in appt:
                appt_time = appt["scheduled_time"]
            elif "scheduled_at" in appt:
                appt_time = appt["scheduled_at"]
            elif "startTime" in appt:
                appt_time = appt["startTime"]
            elif "dateTime" in appt:
                appt_time = appt["dateTime"]
                
            if appt_time:
                # Convert to datetime if it's a string
                if isinstance(appt_time, str):
                    try:
                        from dateutil import parser
                        appt_time = parser.parse(appt_time)
                    except:
                        continue
                        
                if appt_time > current_time:
                    upcoming_appointments.append(appt)
        
        if not upcoming_appointments:
            return {
                "success": False,
                "message": "I don't see any upcoming appointments to reschedule. Would you like to book a new appointment?",
                "suggested_action": "book_new",
                "requires_communication": True
            }
        
        appointment_to_reschedule = upcoming_appointments[0]
        
        # Get new available slots
        available_slots = await self._get_available_slots(
            appointment_to_reschedule.get("service_type", "consultation"),
            request.get("preferred_dates", []),
            request.get("preferred_times", [])
        )
        
        return {
            "success": True,
            "message": f"I can help you reschedule your {appointment_to_reschedule['service_type']} appointment currently scheduled for {appointment_to_reschedule['scheduled_at']}.",
            "current_appointment": appointment_to_reschedule,
            "suggested_slots": available_slots[:3],
            "requires_confirmation": True,
            "requires_ghl_sync": True,
            "requires_communication": True
        }
    
    async def _handle_cancellation(
        self, 
        state: Dict[str, Any], 
        request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle appointment cancellation"""
        
        customer_appointments = await self._get_customer_appointments(state["customer_id"])
        
        if not customer_appointments:
            return {
                "success": False,
                "message": "I don't see any appointments to cancel. If you have an appointment reference number, please provide it.",
                "requires_communication": True
            }
        
        # Find upcoming appointments (use same logic as reschedule)
        upcoming_appointments = []
        current_time = datetime.now()
        
        for appt in customer_appointments:
            # Check appointment status (GHL might use different field names)
            status = appt.get("status", appt.get("appointmentStatus", "")).lower()
            if status not in ["scheduled", "confirmed", "booked"]:
                continue
                
            # Parse appointment date (handle different formats)
            appt_time = None
            # Check for scheduled_time first (our mapped field from GHL)
            if "scheduled_time" in appt:
                appt_time = appt["scheduled_time"]
            elif "scheduled_at" in appt:
                appt_time = appt["scheduled_at"]
            elif "startTime" in appt:
                appt_time = appt["startTime"]
            elif "dateTime" in appt:
                appt_time = appt["dateTime"]
                
            if appt_time:
                # Convert to datetime if it's a string
                if isinstance(appt_time, str):
                    try:
                        from dateutil import parser
                        appt_time = parser.parse(appt_time)
                    except:
                        continue
                        
                if appt_time > current_time:
                    upcoming_appointments.append(appt)
        
        if not upcoming_appointments:
            return {
                "success": False,
                "message": "I don't see any upcoming appointments to cancel.",
                "requires_communication": True
            }
        
        appointment_to_cancel = upcoming_appointments[0]
        
        return {
            "success": True,
            "message": f"I can cancel your {appointment_to_cancel['service_type']} appointment scheduled for {appointment_to_cancel['scheduled_at']}.",
            "appointment_to_cancel": appointment_to_cancel,
            "cancellation_policy": "Appointments can be cancelled up to 24 hours in advance without charge.",
            "requires_confirmation": True,
            "requires_ghl_sync": True,
            "requires_communication": True
        }
    
    async def _handle_status_check(
        self, 
        state: Dict[str, Any], 
        request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle appointment status check"""
        
        customer_appointments = await self._get_customer_appointments(state["customer_id"])
        
        if not customer_appointments:
            customer_name = state.get("customer_data", {}).get("first_name", "")
            name_text = f"Hi {customer_name}! " if customer_name else ""
            return {
                "success": False,
                "message": f"{name_text}I don't see any appointments on record for you. Would you like to schedule one?",
                "requires_communication": True
            }
        
        # Find upcoming appointments (use same logic as reschedule)
        upcoming_appointments = []
        current_time = datetime.now()
        
        for appt in customer_appointments:
            # Check appointment status (GHL might use different field names)
            status = appt.get("status", appt.get("appointmentStatus", "")).lower()
            if status not in ["scheduled", "confirmed", "booked"]:
                continue
                
            # Parse appointment date (handle different formats)
            appt_time = None
            # Check for scheduled_time first (our mapped field from GHL)
            if "scheduled_time" in appt:
                appt_time = appt["scheduled_time"]
            elif "scheduled_at" in appt:
                appt_time = appt["scheduled_at"]
            elif "startTime" in appt:
                appt_time = appt["startTime"]
            elif "dateTime" in appt:
                appt_time = appt["dateTime"]
                
            if appt_time:
                # Convert to datetime if it's a string
                if isinstance(appt_time, str):
                    try:
                        from dateutil import parser
                        appt_time = parser.parse(appt_time)
                    except:
                        continue
                        
                if appt_time > current_time:
                    upcoming_appointments.append((appt_time, appt))
        
        if not upcoming_appointments:
            customer_name = state.get("customer_data", {}).get("first_name", "")
            name_text = f"Hi {customer_name}! " if customer_name else ""
            return {
                "success": True,
                "message": f"{name_text}You don't have any upcoming appointments scheduled. Would you like to book one?",
                "past_appointments": len(customer_appointments),
                "requires_communication": True
            }
        
        # Sort by appointment time to get the next (soonest) appointment
        upcoming_appointments.sort(key=lambda x: x[0])
        next_appointment = upcoming_appointments[0][1]  # Get the appointment object
        
        customer_name = state.get("customer_data", {}).get("first_name", "")
        name_text = f"Hi {customer_name}! " if customer_name else ""
        
        # Format the appointment time nicely
        next_appt_time = upcoming_appointments[0][0]  # Get the datetime object
        formatted_time = next_appt_time.strftime("%A, %B %d at %I:%M %p")
        
        # Get appointment title or service type
        appt_title = next_appointment.get('title', next_appointment.get('service_type', 'appointment'))
        
        return {
            "success": True,
            "message": f"{name_text}Your next appointment is '{appt_title}' scheduled for {formatted_time}.",
            "next_appointment": next_appointment,
            "total_upcoming": len(upcoming_appointments),
            "requires_communication": True
        }
    
    async def _handle_general_inquiry(
        self, 
        state: Dict[str, Any], 
        request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle general appointment inquiries"""
        
        return {
            "success": True,
            "message": "I can help you with appointment scheduling. We offer consultations, service calls, and follow-up appointments.",
            "services": self.service_types,
            "business_hours": self.business_hours,
            "next_steps": "What type of service are you interested in, and when would work best for you?",
            "requires_communication": True
        }
    
    async def _get_available_slots(
        self,
        service_type: str,
        preferred_dates: List[str],
        preferred_times: List[str]
    ) -> List[Dict[str, Any]]:
        """Get available appointment slots"""
        
        service_duration = self.service_types.get(service_type, {}).get("duration", 60)
        
        # Generate slots for next 2 weeks
        available_slots = []
        current_date = datetime.now().date()
        
        for days_ahead in range(1, 15):  # Next 2 weeks
            check_date = current_date + timedelta(days=days_ahead)
            day_name = check_date.strftime("%A").lower()
            
            # Skip if closed
            if self.business_hours.get(day_name, {}).get("closed"):
                continue
            
            # Get business hours for this day
            hours = self.business_hours.get(day_name, {})
            if not hours or hours.get("closed"):
                continue
            
            start_time = datetime.strptime(hours["start"], "%H:%M").time()
            end_time = datetime.strptime(hours["end"], "%H:%M").time()
            
            # Generate time slots (simplified - would check actual bookings)
            current_slot = datetime.combine(check_date, start_time)
            end_datetime = datetime.combine(check_date, end_time)
            
            while current_slot + timedelta(minutes=service_duration) <= end_datetime:
                # Skip lunch hour (12:00-13:00)
                if not (12 <= current_slot.hour < 13):
                    slot_info = {
                        "datetime": current_slot.isoformat(),
                        "date": check_date.isoformat(),
                        "time": current_slot.strftime("%I:%M %p"),
                        "day": day_name.title(),
                        "duration": service_duration,
                        "available": True  # Simplified - would check actual availability
                    }
                    available_slots.append(slot_info)
                
                current_slot += timedelta(minutes=30)  # 30-minute intervals
        
        # Filter based on preferences if provided
        if preferred_dates or preferred_times:
            filtered_slots = []
            for slot in available_slots:
                if preferred_dates:
                    # Simple date matching (would be enhanced with better parsing)
                    slot_date = slot["date"]
                    if any(date in slot_date for date in preferred_dates):
                        filtered_slots.append(slot)
                elif preferred_times:
                    # Simple time matching
                    slot_time = slot["time"]
                    if any(time in slot_time for time in preferred_times):
                        filtered_slots.append(slot)
                else:
                    filtered_slots.append(slot)
            return filtered_slots[:10]  # Limit results
        
        return available_slots[:10]  # Return first 10 slots
    
    async def _get_next_available_slots(self, service_type: str) -> List[Dict[str, Any]]:
        """Get next available slots when preferred times aren't available"""
        
        # Return next available slots starting from tomorrow
        return await self._get_available_slots(service_type, [], [])
    
    async def _get_customer_appointments(
        self, 
        customer_id: str, 
        response_format: ResponseFormat = ResponseFormat.STANDARD
    ) -> List[Dict[str, Any]]:
        """
        Get customer's appointments from GHL with format control.
        
        Args:
            customer_id: Customer ID to look up
            response_format: How much appointment data to include
                - MINIMAL: Just date/time and status
                - STANDARD: + service type, location
                - FULL: + all metadata, notes, calendar info
        """
        
        try:
            logger.info(f"🔍 APPOINTMENT AGENT: Starting appointment lookup for {customer_id}")
            
            # Initialize GHL integration to get real appointments
            from ..integrations.ghl_integration import GHLIntegration
            from ..core.crm_config import get_crm_config
            
            ghl_config = get_crm_config("ghl", self.client_id)
            
            # Use async context manager to ensure proper cleanup
            async with GHLIntegration(ghl_config) as ghl_integration:
                # Authenticate with GHL
                logger.info(f"🔐 APPOINTMENT AGENT: Authenticating with GHL...")
                auth_success = await ghl_integration.authenticate()
                if not auth_success:
                    logger.error("❌ APPOINTMENT AGENT: Failed to authenticate with GHL for appointment lookup")
                    return []
                
                logger.info(f"✅ APPOINTMENT AGENT: GHL authentication successful")
                
                # Get real appointments from GHL
                logger.info(f"📞 APPOINTMENT AGENT: Calling GHL API for appointments...")
                appointments = await ghl_integration.get_contact_appointments(customer_id)
                logger.info(f"📊 APPOINTMENT AGENT: Received {len(appointments)} appointments from GHL")
                
                if appointments:
                    logger.info(f"📋 APPOINTMENT AGENT: Sample appointment: {appointments[0]}")
                    
                    # Log each appointment for debugging
                    for i, apt in enumerate(appointments):
                        logger.info(f"📝 APPOINTMENT AGENT: Appointment {i+1}: ID={apt.get('appointment_id', apt.get('id'))}, Status={apt.get('status', apt.get('appointmentStatus'))}, ScheduledTime={apt.get('scheduled_time', apt.get('startTime'))}")
                else:
                    logger.warning(f"📭 APPOINTMENT AGENT: No appointments returned from GHL for contact {customer_id}")
                
                # Session automatically closed by context manager
            
            # Apply response format filtering
            filtered_appointments = self._filter_appointments_by_format(appointments, response_format)
            logger.info(f"📊 APPOINTMENT AGENT: Filtered to {len(filtered_appointments)} appointments ({response_format.value} format)")
            
            return filtered_appointments
            
        except Exception as e:
            logger.error(f"💥 APPOINTMENT AGENT: Exception getting appointments from GHL: {e}")
            import traceback
            logger.error(f"📍 APPOINTMENT AGENT: Full traceback: {traceback.format_exc()}")
            return []
    
    def _filter_appointments_by_format(self, appointments: List[Dict[str, Any]], response_format: ResponseFormat) -> List[Dict[str, Any]]:
        """Filter appointment data based on response format requirements"""
        if not appointments:
            return appointments
        
        filtered_appointments = []
        
        for apt in appointments:
            if response_format == ResponseFormat.MINIMAL:
                # Only essential appointment info
                filtered_apt = {
                    "appointment_id": apt.get("appointment_id", apt.get("id")),
                    "scheduled_time": apt.get("scheduled_time", apt.get("startTime")),
                    "status": apt.get("status", apt.get("appointmentStatus", "confirmed"))
                }
            
            elif response_format == ResponseFormat.STANDARD:
                # Standard appointment info
                filtered_apt = {
                    "appointment_id": apt.get("appointment_id", apt.get("id")),
                    "scheduled_time": apt.get("scheduled_time", apt.get("startTime")),
                    "end_time": apt.get("end_time", apt.get("endTime")),
                    "status": apt.get("status", apt.get("appointmentStatus", "confirmed")),
                    "title": apt.get("title", apt.get("service", "Service Appointment")),
                    "service_type": apt.get("service_type", apt.get("service")),
                    "location": apt.get("location", apt.get("address"))
                }
            
            else:  # ResponseFormat.FULL
                # Complete appointment data
                filtered_apt = apt.copy()
            
            # Only include if we have essential data
            if filtered_apt.get("scheduled_time"):
                filtered_appointments.append(filtered_apt)
        
        return filtered_appointments
    
    async def _generate_appointment_response(
        self,
        state: Dict[str, Any],
        result: Dict[str, Any],
        request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate appropriate response based on appointment processing result"""
        
        base_response = {
            "agent": self.agent_type,
            "appointment_action": request["action"],
            "success": result.get("success", True)
        }
        
        if result.get("success"):
            if "suggested_slots" in result:
                # Format slot suggestions
                slots = result["suggested_slots"][:3]  # Top 3 options
                slot_text = "\n".join([
                    f"• {slot['day']} {slot['date']} at {slot['time']}" 
                    for slot in slots
                ])
                
                base_response["message"] = f"{result['message']}\n\n{slot_text}\n\nWhich time works best for you?"
                base_response["suggested_slots"] = slots
                
                # Add service details
                if "service_details" in result:
                    service = result["service_details"]
                    base_response["service_info"] = {
                        "duration": f"{service.get('duration', 60)} minutes",
                        "price": f"${service.get('price', 0)}" if service.get('price') else "No charge",
                        "description": service.get("description", "")
                    }
            else:
                base_response["message"] = result["message"]
        else:
            base_response["message"] = result["message"]
            base_response["error"] = result.get("error")
        
        # Add next steps
        if result.get("requires_confirmation"):
            base_response["next_steps"] = "Please confirm your preferred time and I'll book the appointment for you."
        elif result.get("suggested_action"):
            base_response["next_steps"] = f"Would you like me to help you {result['suggested_action'].replace('_', ' ')}?"
        
        return base_response
    
    async def _llm_analyze_appointment_request(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Use LLM to analyze complex appointment requests"""
        
        try:
            message = state.get("current_message", "")
            
            analysis_prompt = f"""
            Analyze this appointment request and extract structured information:
            
            Customer message: "{message}"
            
            Please identify:
            1. What type of service they want (consultation, service_call, follow_up, emergency)
            2. Any specific dates or days mentioned
            3. Any specific times or time preferences
            4. Urgency level (normal, high, emergency)
            5. Any special requirements
            
            Format as JSON with keys: service_type, preferred_dates, preferred_times, urgency, requirements
            """
            
            messages = [HumanMessage(content=analysis_prompt)]
            response = await self._call_llm(messages, temperature=0.2)
            
            # Parse LLM response (simplified - would use proper JSON parsing)
            return {
                "llm_analysis": response,
                "analysis_available": True
            }
            
        except Exception as e:
            logger.error(f"LLM appointment analysis failed: {e}")
            return {
                "llm_analysis_error": str(e),
                "analysis_available": False
            }
    
    def _generate_fallback_response(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate fallback response when appointment processing fails"""
        
        return {
            "message": "I apologize, but I'm having trouble with the appointment booking system right now. Please call us directly at [phone number] to schedule your appointment, or I can have someone call you back within the hour.",
            "agent": self.agent_type,
            "fallback": True,
            "alternative_contact": True,
            "requires_manual_followup": True
        }