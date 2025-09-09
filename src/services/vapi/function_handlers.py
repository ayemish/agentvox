"""
VAPI Function Call Handlers

Handles real-time function calls from VAPI during conversations:
- create_lead: Create contacts in CRM
- check_availability: Query calendar availability
- book_appointment: Schedule appointments
- update_lead_info: Update contact information
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class VAPIFunctionHandler:
    """Handles VAPI function calls and routes them to appropriate CRM operations"""
    
    def __init__(self):
        self.function_map = {
            "create_lead": self.handle_create_lead,
            "check_availability": self.handle_check_availability,
            "book_appointment": self.handle_book_appointment,
            "update_lead_info": self.handle_update_lead_info
        }
    
    async def handle_function_call(self, function_name: str, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Route function call to appropriate handler"""
        if function_name in self.function_map:
            return await self.function_map[function_name](parameters, call_id)
        else:
            logger.warning(f"Unknown VAPI function: {function_name}")
            return {"success": False, "error": f"Unknown function: {function_name}"}
    
    async def handle_create_lead(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Create lead in CRM during VAPI call"""
        try:
            from ...agents.crm_integration_agent import CRMIntegrationAgent
            
            # Get client info from call (you'll need to track this)
            industry = "plumbing"  # This should come from call routing
            client_id = "tennessee_standard"  # This should come from VAPI assistant config
            
            # Initialize CRM agent
            crm_agent = CRMIntegrationAgent(industry, client_id)
            
            # Create contact in CRM
            contact_data = {
                "firstName": parameters.get("first_name", parameters.get("name", "").split()[0] if parameters.get("name") else ""),
                "lastName": parameters.get("last_name", " ".join(parameters.get("name", "").split()[1:]) if parameters.get("name") else ""),
                "phone": parameters.get("phone"),
                "email": parameters.get("email"),
                "source": "voice_call",
                "tags": ["voice_lead", parameters.get("urgency", "normal")],
                "customFields": {
                    "call_id": call_id,
                    "issue_description": parameters.get("issue", ""),
                    "urgency_level": parameters.get("urgency", "normal"),
                    "service_address": parameters.get("address", "")
                }
            }
            
            # Process through CRM agent
            state = {
                "customer_data": contact_data,
                "call_id": call_id,
                "channel": "voice",
                "urgency": parameters.get("urgency", "normal")
            }
            
            result = await crm_agent.process(state)
            contact = result.get("crm_data", {}).get("contact", {})
            
            logger.info(f"Created lead in CRM: {contact.get('customer_id')} for call {call_id}")
            
            return {
                "success": True,
                "contact_id": contact.get("customer_id"),
                "message": f"Lead created successfully for {contact_data.get('firstName', 'customer')}"
            }
            
        except Exception as e:
            logger.error(f"Failed to create lead for call {call_id}: {e}")
            return {"success": False, "error": str(e)}

    async def handle_book_appointment(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Book appointment in CRM during VAPI call"""
        try:
            from ...integrations.ghl_integration import GHLIntegration
            from ...core.crm_config import get_crm_config
            
            # Get CRM integration
            ghl_config = get_crm_config("ghl", "tennessee_standard")
            ghl = GHLIntegration(ghl_config)
            
            # Authenticate
            auth_success = await ghl.authenticate()
            if not auth_success:
                return {"success": False, "error": "CRM authentication failed"}
            
            # Book appointment
            appointment_data = {
                "contactId": parameters.get("contact_id"),
                "calendarId": ghl.settings.ghl_calendar_id,
                "startTime": parameters.get("datetime"),
                "title": parameters.get("service", "Service Appointment"),
                "notes": f"Booked via voice call {call_id}. Issue: {parameters.get('notes', '')}\nAddress: {parameters.get('address', '')}"
            }
            
            appointment = await ghl.create_appointment(appointment_data)
            await ghl.close()
            
            logger.info(f"Booked appointment {appointment.get('appointment_id')} for call {call_id}")
            
            return {
                "success": True,
                "appointment_id": appointment.get("appointment_id"),
                "datetime": parameters.get("datetime"),
                "message": f"Appointment booked for {parameters.get('datetime')}"
            }
            
        except Exception as e:
            logger.error(f"Failed to book appointment for call {call_id}: {e}")
            return {"success": False, "error": str(e)}

    async def handle_check_availability(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Check calendar availability during VAPI call"""
        try:
            from ...integrations.ghl_integration import GHLIntegration
            from ...core.crm_config import get_crm_config
            from datetime import datetime, timedelta
            
            # Get CRM integration
            ghl_config = get_crm_config("ghl", "tennessee_standard")
            ghl = GHLIntegration(ghl_config)
            
            # Authenticate
            auth_success = await ghl.authenticate()
            if not auth_success:
                return {"success": False, "error": "CRM authentication failed"}
            
            # Check availability
            date_range = {
                "start_date": parameters.get("date", datetime.now().strftime("%Y-%m-%d")),
                "end_date": parameters.get("end_date", (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"))
            }
            
            slots = await ghl.get_available_slots(date_range)
            await ghl.close()
            
            # Format for VAPI response
            available_times = []
            for slot in slots[:5]:  # Limit to 5 options
                available_times.append({
                    "datetime": slot.get("start_time"),
                    "duration": slot.get("duration", 60),
                    "formatted": slot.get("start_time")  # You might want to format this nicely
                })
            
            return {
                "success": True,
                "available_slots": available_times,
                "message": f"Found {len(available_times)} available time slots"
            }
            
        except Exception as e:
            logger.error(f"Failed to check availability for call {call_id}: {e}")
            return {"success": False, "error": str(e)}

    async def handle_update_lead_info(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Update lead information during VAPI call"""
        try:
            from ...integrations.ghl_integration import GHLIntegration
            from ...core.crm_config import get_crm_config
            
            # Get CRM integration
            ghl_config = get_crm_config("ghl", "tennessee_standard")
            ghl = GHLIntegration(ghl_config)
            
            # Authenticate and update
            auth_success = await ghl.authenticate()
            if not auth_success:
                return {"success": False, "error": "CRM authentication failed"}
            
            contact_id = parameters.get("contact_id")
            update_data = {
                "customFields": parameters.get("custom_fields", {}),
                "tags": parameters.get("tags", [])
            }
            
            # Add notes if provided
            if parameters.get("notes"):
                update_data["notes"] = parameters["notes"]
            
            updated_contact = await ghl.update_contact(contact_id, update_data)
            await ghl.close()
            
            return {
                "success": True,
                "contact_id": contact_id,
                "message": "Lead information updated successfully"
            }
            
        except Exception as e:
            logger.error(f"Failed to update lead info for call {call_id}: {e}")
            return {"success": False, "error": str(e)}
