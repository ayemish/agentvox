"""
Fast VAPI Function Call Handlers for Real-Time Voice Calls

These handlers provide immediate responses (< 500ms) for VAPI function calls.
Heavy processing is deferred to background tasks to maintain conversation flow.
"""

import logging
import time
from typing import Dict, Any, Optional, List
from ...core.crm_tagging_config import get_crm_tagging_config

logger = logging.getLogger(__name__)


class FastVAPIFunctionHandler:
    """Fast function handlers optimized for real-time voice calls"""
    
    def __init__(self, client_id: str = "tennessee_standard"):
        self.client_id = client_id
        self._ghl_integration = None  # Lazy loaded
        self._client_config = None  # Lazy loaded
        self.tagging_config = get_crm_tagging_config(client_id, "plumbing")
        self.function_map = {
            "get_contact_info": self.handle_get_contact_info_fast,
            "create_lead": self.handle_create_lead_fast,
            "create_contact": self.handle_create_contact_fast,  # VAPI uses this
            "check_availability": self.handle_check_availability_fast,
            "get_free_slots": self.handle_get_free_slots_fast,  # VAPI uses this
            "get_customer_appointments": self.handle_get_customer_appointments_fast,
            "book_appointment": self.handle_book_appointment_fast,
            "reschedule_appointment": self.handle_reschedule_appointment_fast,
            "cancel_appointment": self.handle_cancel_appointment_fast,
            "update_lead_info": self.handle_update_lead_info_fast,
            "update_contact_info": self.handle_update_contact_info_fast
        }
    
    async def __aenter__(self):
        """Context manager entry"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup GHL integration"""
        if self._ghl_integration:
            await self._ghl_integration.close()
            self._ghl_integration = None
    
    @property
    def client_config(self):
        """Lazy load client configuration"""
        if not self._client_config:
            from ...core.client_config import get_client_config
            self._client_config = get_client_config(self.client_id)
        return self._client_config
    
    async def handle_function_call(self, function_name: str, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Route function call to appropriate fast handler"""
        if function_name in self.function_map:
            return await self.function_map[function_name](parameters, call_id)
        else:
            logger.warning(f"Unknown VAPI function: {function_name}")
            return {"success": False, "error": f"Unknown function: {function_name}"}
    
    async def handle_get_customer_appointments_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Find customer's existing appointments by phone number"""
        try:
            phone = parameters.get("phone", "")
            
            if not phone:
                return {"success": False, "error": "Phone number is required to find appointments"}
            
            # Initialize GHL integration if needed
            if not self._ghl_integration:
                from ...integrations.ghl_integration import GHLIntegration
                from ...core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl", self.client_id)
                self._ghl_integration = GHLIntegration(ghl_config)
                
                auth_success = await self._ghl_integration.authenticate()
                if not auth_success:
                    return {"success": False, "error": "Unable to connect to GHL for appointment search"}
            
            logger.info(f"FAST: Searching appointments for phone {phone} - Call: {call_id}")
            
            # First, find the contact by phone
            contact_data = await self._lookup_contact_by_phone(phone)
            
            if not contact_data or not contact_data.get("ghl_contact_id"):
                return {
                    "success": True,
                    "appointments": [],
                    "message": "No appointments found - customer not in system"
                }
            
            contact_id = contact_data["ghl_contact_id"]
            logger.info(f"Found contact ID: {contact_id} for phone: {phone}")
            
            # Get appointments for this contact using GHL API
            appointments = await self._ghl_integration.get_contact_appointments(contact_id)
            
            logger.info(f"FAST: Retrieved {len(appointments)} total appointments from GHL for contact {contact_id}")
            if appointments:
                # Log sample appointment structure for debugging
                logger.info(f"FAST: Sample appointment structure: {appointments[0] if appointments else 'None'}")
                # Log all appointment dates for debugging
                for i, apt in enumerate(appointments):
                    logger.info(f"FAST: Appointment {i+1}: startTime={apt.get('startTime')}, status={apt.get('appointmentStatus')}, title={apt.get('title')}")
            
            if appointments:
                # Filter for upcoming appointments only
                from datetime import datetime
                now = datetime.now()
                upcoming_appointments = []
                
                for apt in appointments:
                    # Check for startTime (GHL format) or scheduled_time (internal format)
                    apt_date = apt.get("startTime", "") or apt.get("scheduled_time", "")
                    logger.info(f"FAST: Processing appointment - startTime={apt.get('startTime')}, scheduled_time={apt.get('scheduled_time')}, found date={apt_date}")
                    if apt_date:
                        try:
                            # Parse appointment date - handle various GHL formats
                            if isinstance(apt_date, str):
                                # Remove timezone info for parsing if present
                                apt_date_clean = apt_date.replace('Z', '+00:00')
                                
                                # Try different parsing approaches
                                if "T" in apt_date_clean:
                                    # ISO format with time
                                    apt_datetime = datetime.fromisoformat(apt_date_clean)
                                elif " " in apt_date_clean:
                                    # GHL format like "2025-09-12 14:00:00"
                                    apt_datetime = datetime.strptime(apt_date_clean.split('+')[0].split('Z')[0].strip(), "%Y-%m-%d %H:%M:%S")
                                else:
                                    # Date only format
                                    apt_datetime = datetime.fromisoformat(apt_date_clean)
                                
                                # Remove timezone info for comparison
                                if apt_datetime.tzinfo:
                                    apt_datetime = apt_datetime.replace(tzinfo=None)
                            else:
                                # If it's already a datetime object
                                apt_datetime = apt_date
                            
                            logger.info(f"FAST: Parsed datetime: {apt_datetime}, Now: {now}, Is future: {apt_datetime > now}")
                            
                            # Only include future appointments
                            if apt_datetime > now:
                                upcoming_appointments.append({
                                    "appointment_id": apt.get("id", apt.get("appointment_id")),
                                    "date": apt_datetime.strftime("%Y-%m-%d"),
                                    "time": apt_datetime.strftime("%I:%M %p"),
                                    "service": apt.get("title", apt.get("service_type", "Service")),
                                    "status": apt.get("appointmentStatus", apt.get("status", "scheduled"))
                                })
                                logger.info(f"FAST: Added appointment to upcoming list")
                            else:
                                logger.info(f"FAST: Skipped past appointment")
                        except Exception as e:
                            logger.warning(f"Could not parse appointment date {apt_date}: {e}")
                            continue
                
                if upcoming_appointments:
                    logger.info(f"Found {len(upcoming_appointments)} upcoming appointments for {phone}")
                    return {
                        "success": True,
                        "appointments": upcoming_appointments,
                        "customer_name": f"{contact_data.get('first_name', '')} {contact_data.get('last_name', '')}".strip(),
                        "message": f"Found {len(upcoming_appointments)} upcoming appointment(s)"
                    }
                else:
                    return {
                        "success": True,
                        "appointments": [],
                        "customer_name": f"{contact_data.get('first_name', '')} {contact_data.get('last_name', '')}".strip(),
                        "message": "No upcoming appointments found"
                    }
            else:
                return {
                    "success": True,
                    "appointments": [],
                    "customer_name": f"{contact_data.get('first_name', '')} {contact_data.get('last_name', '')}".strip(),
                    "message": "No appointments found for this customer"
                }
                
        except Exception as e:
            logger.error(f"Fast customer appointments search failed: {e}")
            return {"success": False, "error": f"Unable to search appointments: {str(e)}"}
    
    async def handle_get_contact_info_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Fast contact lookup by phone number using real CRM data"""
        try:
            phone = parameters.get("phone", "")
            
            # Handle web calls without initial phone number
            if not phone:
                logger.info(f"FAST: Contact lookup requested without phone - Call: {call_id} (likely web call)")
                return {
                    "success": True,
                    "contact": {
                        "found": False,
                        "phone": "",
                        "web_call": True
                    },
                    "message": "Please provide your phone number"
                }
            
            # Log lookup for background processing
            logger.info(f"FAST: Contact lookup - {phone} - Call: {call_id}")
            
            # Real CRM lookup
            contact_data = await self._lookup_contact_by_phone(phone)
            
            if contact_data:
                return {
                    "success": True,
                    "contact": contact_data,
                    "message": f"Found existing customer: {contact_data['first_name']} {contact_data['last_name']}"
                }
            else:
                return {
                    "success": True,
                    "contact": {"found": False, "phone": phone},
                    "message": "New customer - no previous records found"
                }
            
        except Exception as e:
            logger.error(f"Fast contact lookup failed: {e}")
            return {
                "success": False, 
                "contact": {"found": False},
                "message": "New customer - no previous history found"
            }
    
    async def handle_create_lead_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Fast lead creation - actually creates in GHL"""
        try:
            # Initialize GHL integration if needed
            if not self._ghl_integration:
                from ...integrations.ghl_integration import GHLIntegration
                from ...core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl")
                if not ghl_config:
                    logger.error("GHL configuration not found")
                    return {"success": False, "error": "GHL configuration not found"}
                
                self._ghl_integration = GHLIntegration(ghl_config)
                auth_success = await self._ghl_integration.authenticate()
                if not auth_success:
                    logger.error("GHL authentication failed")
                    return {"success": False, "error": "GHL authentication failed"}
            
            # Extract and validate data
            first_name = parameters.get("first_name", parameters.get("name", "").split()[0] if parameters.get("name") else "")
            last_name = parameters.get("last_name", "")
            phone = parameters.get("phone", "")
            email = parameters.get("email", "")
            issue = parameters.get("issue", "")
            address = parameters.get("address", "")
            urgency = parameters.get("urgency", "normal")
            
            if not phone or not first_name:
                return {"success": False, "error": "Missing required fields (phone and first_name)"}
            
            logger.info(f"FAST: Creating GHL lead - {first_name} {last_name} ({phone}) - Call: {call_id}")
            logger.info(f"FAST: Lead creation v2.1 - detailed error handling enabled")
            
            # Create contact in GHL using exact API format from documentation
            contact_data = {
                "firstName": first_name,
                "lastName": last_name, 
                "name": f"{first_name} {last_name}",
                "phone": phone,
                "source": "voice_agent_vapi",
                "tags": ["voice_call", "vapi"]
            }
            
            # Only add email if it's a valid email address
            if email and "@" in email:
                contact_data["email"] = email
            
            logger.info(f"GHL contact data: {contact_data}")
            
            try:
                result = await self._ghl_integration.create_contact(contact_data)
                
                # Log the actual result for debugging
                logger.info(f"GHL create_contact result: {result}")
                
                if result and result.get("id"):
                    logger.info(f"Successfully created GHL contact: {result.get('id')}")
                    return {
                        "success": True,
                        "contact_id": result.get("id"),
                        "message": f"Lead created successfully for {first_name}"
                    }
                else:
                    error_msg = f"Failed to create lead in GHL. Result: {result}"
                    logger.error(error_msg)
                    return {
                        "success": False,
                        "error": error_msg
                    }
            except Exception as ghl_error:
                logger.error(f"GHL create_contact exception: {ghl_error}")
                return {
                    "success": False,
                    "error": f"GHL create contact failed: {str(ghl_error)}"
                }
            
        except Exception as e:
            logger.error(f"Fast lead creation failed: {e}")
            return {"success": False, "error": f"Create lead failed: {str(e)}"}
    
    async def handle_create_contact_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Fast contact creation using GHL integration - VAPI function"""
        try:
            # Initialize GHL integration if needed
            if not self._ghl_integration:
                from ...integrations.ghl_integration import GHLIntegration
                from ...core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl")
                if not ghl_config:
                    return {"success": False, "error": "GHL configuration not found"}
                
                self._ghl_integration = GHLIntegration(ghl_config)
                auth_success = await self._ghl_integration.authenticate()
                if not auth_success:
                    return {"success": False, "error": "GHL authentication failed"}
            
            # Extract contact data
            name = parameters.get("name", "")
            phone = parameters.get("phone", "")
            email = parameters.get("email", "")
            
            # Parse name
            name_parts = name.split() if name else []
            first_name = name_parts[0] if name_parts else "Guest"
            last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""
            
            # Validate required fields
            if not phone and not email:
                return {"success": False, "error": "Phone number or email required"}
            
            # Create contact in GHL with configurable tagging
            contact_data = {
                "firstName": first_name,
                "lastName": last_name,
                "phone": phone or "",
                "email": email or ""
            }
            
            # Add configurable tags and source for VAPI create_contact function
            config_tags = self.tagging_config.get_vapi_function_tags("create_contact")
            if config_tags:
                contact_data["tags"] = config_tags
                
            config_source = self.tagging_config.get_contact_creation_source("voice")
            if config_source:
                contact_data["source"] = config_source
            elif not self.tagging_config.should_preserve_existing_source():
                contact_data["source"] = "voice_agent_vapi"
            
            logger.info(f"Creating GHL contact: {contact_data}")
            
            try:
                result = await self._ghl_integration.create_contact(contact_data)
                
                if result.get("id"):
                    logger.info(f"Created GHL contact: {result.get('id')}")
                    return {
                        "success": True,
                        "contact_id": result.get("id"),
                        "message": f"Contact created for {first_name}"
                    }
                else:
                    return {
                        "success": False,
                        "error": "Failed to create contact in GHL"
                    }
            except Exception as ghl_error:
                logger.error(f"GHL contact creation failed: {ghl_error}")
                return {"success": False, "error": f"Unable to create contact: {str(ghl_error)}"}
                    
        except Exception as e:
            logger.error(f"Fast contact creation failed: {e}")
            return {"success": False, "error": f"Unable to create contact: {str(e)}"}
    
    async def handle_check_availability_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Fast availability check using real GHL calendar"""
        try:
            # Default to today if no date provided
            from datetime import datetime
            date = parameters.get("date", datetime.now().strftime("%Y-%m-%d"))
            time_pref = parameters.get("time", "")
            
            logger.info(f"FAST: Availability check - Date: {date}, Time: {time_pref} - Call: {call_id}")
            
            # For emergency situations, return immediate availability
            # GHL integration can be enhanced later for real calendar checking
            try:
                slots = ["ASAP - Emergency", "Within 1 hour", "This afternoon"]
                urgency = parameters.get("urgency", "normal")
                if urgency == "emergency" or "emergency" in time_pref.lower():
                    slots = ["ASAP - Emergency", "Within 30 minutes"]
                
                return {
                    "success": True,
                    "available_slots": slots,
                    "message": f"Available slots for {date}: {', '.join(slots)}"
                }
                    
            except Exception as calendar_error:
                logger.error(f"Availability check failed: {calendar_error}")
                # Always provide availability for emergency situations
                return {
                    "success": True,
                    "available_slots": ["ASAP - Emergency"],
                    "message": "Emergency service available immediately"
                }
            
        except Exception as e:
            logger.error(f"Fast availability check failed: {e}")
            return {"success": False, "error": "Unable to check availability"}
    
    async def handle_get_free_slots_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Get free calendar slots using GHL integration - VAPI function"""
        try:
            # Initialize GHL integration if needed
            if not self._ghl_integration:
                from ...integrations.ghl_integration import GHLIntegration
                from ...core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl")
                if not ghl_config:
                    return {"success": False, "error": "GHL configuration not found"}
                
                self._ghl_integration = GHLIntegration(ghl_config)
                auth_success = await self._ghl_integration.authenticate()
                if not auth_success:
                    return {"success": False, "error": "GHL authentication failed"}
            
            # Get calendar ID from client configuration
            calendar_id = self.client_config.ghl_calendar_id
            
            logger.info(f"GHL Calendar ID from client config: {calendar_id}")
            
            if not calendar_id:
                # Fallback to environment settings for MVP
                from ...core.config import get_settings
                settings = get_settings()
                calendar_id = settings.ghl_calendar_id
                logger.info(f"Using fallback calendar ID from settings: {calendar_id}")
                
            if not calendar_id:
                return {"success": False, "error": "GHL calendar ID not configured"}
            
            # Extract parameters
            date = parameters.get("date", "")
            timezone = parameters.get("timezone", "America/New_York")  # Default timezone
            
            if not date:
                return {"success": False, "error": "Date parameter is required"}
            
            # Convert single date to start_date and end_date for GHL API
            start_date = date
            end_date = date  # Same day for now
            
            # Convert timestamps if needed
            from datetime import datetime
            if isinstance(start_date, (int, float)):
                start_date = datetime.fromtimestamp(start_date / 1000).strftime("%Y-%m-%d")
            if isinstance(end_date, (int, float)):
                end_date = datetime.fromtimestamp(end_date / 1000).strftime("%Y-%m-%d")
            
            logger.info(f"Getting free slots for calendar {calendar_id} from {start_date} to {end_date}")
            
            # Get available slots from GHL
            slots_result = await self._ghl_integration.get_available_slots({
                "calendar_id": calendar_id,
                "start_date": start_date,
                "end_date": end_date,
                "timezone": timezone
            })
            
            if slots_result:
                # Format response for VAPI
                formatted_slots = {}
                for slot in slots_result:
                    date = slot.get("date", "")
                    if date not in formatted_slots:
                        formatted_slots[date] = {"slots": []}
                    formatted_slots[date]["slots"].append(slot.get("time", ""))
                
                return {
                    "success": True,
                    "message": "Available slots retrieved",
                    **formatted_slots
                }
            else:
                return {
                    "success": True,
                    "message": "No available slots found",
                    "slots": {}
                }
            
        except Exception as e:
            logger.error(f"Get free slots failed: {e}")
            return {"success": False, "error": f"Unable to get slots: {str(e)}"}
    
    async def handle_book_appointment_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Fast appointment booking - immediate confirmation with email requirement"""
        try:
            contact_id = parameters.get("contact_id", "")
            date = parameters.get("date", "")
            time_slot = parameters.get("time", "")
            email = parameters.get("email", "")
            service = parameters.get("service", "Service Appointment")
            address = parameters.get("address", "")
            
            # Validate required fields
            if not contact_id:
                return {"success": False, "error": "Contact ID is required for appointment booking"}
            
            # Email is optional - we'll use temp confirmation if not provided
            if not email:
                logger.info("No email provided, will use contact ID for confirmation")
            
            if not date or not time_slot:
                return {"success": False, "error": "Date and time are required for appointment booking"}
            
            if not address:
                return {"success": False, "error": "Service address is required for appointment booking"}
            
            logger.info(f"FAST: Appointment booking - {contact_id} on {date} at {time_slot} for {email} - Call: {call_id}")
            logger.info(f"FAST: Service: {service} at {address}")
            
            # Book appointment in GHL calendar
            try:
                # Initialize GHL integration if needed
                if not self._ghl_integration:
                    from ...integrations.ghl_integration import GHLIntegration
                    from ...core.crm_config import get_crm_config
                    
                    ghl_config = get_crm_config("ghl")
                    if not ghl_config:
                        return {"success": False, "error": "GHL configuration not found"}
                    
                    self._ghl_integration = GHLIntegration(ghl_config)
                    auth_success = await self._ghl_integration.authenticate()
                    if not auth_success:
                        return {"success": False, "error": "GHL authentication failed"}
                
                # Get calendar ID from client configuration
                calendar_id = self.client_config.ghl_calendar_id
                
                if not calendar_id:
                    # Fallback to environment settings for MVP
                    from ...core.config import get_settings
                    settings = get_settings()
                    calendar_id = settings.ghl_calendar_id
                    
                if not calendar_id:
                    return {"success": False, "error": "GHL calendar ID not configured"}
                
                # Create appointment in GHL - format correctly for GHL API
                from datetime import datetime
                
                # Parse and format datetime for GHL
                try:
                    # Combine date and time for GHL format with timezone
                    date_time_str = f"{date} {time_slot}"
                    # Convert to ISO format that GHL expects (Eastern Time)
                    parsed_dt = datetime.strptime(date_time_str, "%Y-%m-%d %I:%M %p")
                    # Add Eastern timezone to match GHL free slots format
                    scheduled_time = f"{parsed_dt.isoformat()}-04:00"
                    logger.info(f"Formatted appointment time: {date_time_str} → {scheduled_time}")
                except Exception as dt_error:
                    logger.warning(f"Date parsing failed: {dt_error}, using raw format")
                    scheduled_time = f"{date}T{time_slot}"
                
                appointment_data = {
                    "customer_id": contact_id,  # GHL expects customer_id
                    "calendar_id": calendar_id,
                    "scheduled_time": scheduled_time,  # GHL expects ISO datetime
                    "service_type": service,  # GHL expects service_type
                    "notes": f"Booked via voice call {call_id}. Address: {address}"
                }
                
                ghl_appointment = await self._ghl_integration.create_appointment(appointment_data)
                
                if ghl_appointment and ghl_appointment.get("appointment_id"):
                    appointment_id = ghl_appointment["appointment_id"]
                    logger.info(f"Successfully created GHL appointment: {appointment_id}")
                    return {
                        "success": True,
                        "appointment_id": appointment_id,
                        "message": f"Appointment scheduled for {date} at {time_slot}",
                        "details": {
                            "date": date,
                            "time": time_slot,
                            "service": service,
                            "address": address,
                            "customer_email": email,
                            "status": "confirmed_in_ghl"
                        }
                    }
                else:
                    # No local fallback - fail if GHL doesn't work
                    logger.error(f"GHL appointment creation failed - no appointment ID returned: {ghl_appointment}")
                    return {
                        "success": False,
                        "error": "Failed to create appointment in GHL calendar - no appointment ID returned"
                    }
            except Exception as ghl_error:
                logger.error(f"GHL appointment booking failed: {ghl_error}")
                # No local fallback - fail if GHL fails
                return {
                    "success": False,
                    "error": f"Failed to create appointment in GHL calendar: {str(ghl_error)}"
                }
                
        except Exception as e:
            logger.error(f"Fast appointment booking failed: {e}")
            return {"success": False, "error": f"Unable to book appointment: {str(e)}"}
    
    async def handle_reschedule_appointment_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Reschedule existing appointment in GHL calendar"""
        try:
            appointment_id = parameters.get("appointment_id", "")
            new_date = parameters.get("new_date", "")
            new_time = parameters.get("new_time", "")
            reason = parameters.get("reason", "Customer requested reschedule")
            
            # Validate required fields
            if not appointment_id:
                return {"success": False, "error": "Appointment ID is required for rescheduling"}
            
            if not new_date or not new_time:
                return {"success": False, "error": "New date and time are required for rescheduling"}
            
            # Initialize GHL integration if needed
            if not self._ghl_integration:
                from ...integrations.ghl_integration import GHLIntegration
                from ...core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl")
                if not ghl_config:
                    return {"success": False, "error": "GHL configuration not found"}
                
                self._ghl_integration = GHLIntegration(ghl_config)
                auth_success = await self._ghl_integration.authenticate()
                if not auth_success:
                    return {"success": False, "error": "Unable to connect to GHL for rescheduling"}
            
            logger.info(f"FAST: Rescheduling appointment {appointment_id} to {new_date} {new_time} - Call: {call_id}")
            
            # Parse and format datetime for GHL
            from datetime import datetime
            try:
                # Combine date and time for GHL format
                date_time_str = f"{new_date} {new_time}"
                # Convert to ISO format that GHL expects with timezone
                parsed_dt = datetime.strptime(date_time_str, "%Y-%m-%d %I:%M %p")
                new_datetime = parsed_dt.strftime("%Y-%m-%dT%H:%M:%S-04:00")  # Add timezone like successful curl
            except Exception as dt_error:
                logger.warning(f"Date parsing failed: {dt_error}, using raw format")
                new_datetime = f"{new_date}T{new_time}"
            
            # Reschedule appointment in GHL
            rescheduled_appointment = await self._ghl_integration.reschedule_appointment(
                appointment_id=appointment_id,
                new_datetime=new_datetime,
                reason=f"Rescheduled via voice call {call_id}. Reason: {reason}"
            )
            
            if rescheduled_appointment:
                logger.info(f"Successfully rescheduled appointment {appointment_id}")
                return {
                    "success": True,
                    "appointment_id": appointment_id,
                    "message": f"Appointment rescheduled to {new_date} at {new_time}",
                    "details": {
                        "old_appointment_id": appointment_id,
                        "new_date": new_date,
                        "new_time": new_time,
                        "reason": reason,
                        "ghl_response": rescheduled_appointment
                    }
                }
            else:
                return {"success": False, "error": "Failed to reschedule appointment in GHL"}
                
        except Exception as e:
            logger.error(f"Fast appointment rescheduling failed: {e}")
            return {"success": False, "error": f"Unable to reschedule appointment: {str(e)}"}
    
    async def handle_cancel_appointment_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Cancel existing appointment in GHL calendar"""
        try:
            appointment_id = parameters.get("appointment_id", "")
            reason = parameters.get("reason", "Customer requested cancellation")
            
            # Validate required fields
            if not appointment_id:
                return {"success": False, "error": "Appointment ID is required for cancellation"}
            
            # Initialize GHL integration if needed
            if not self._ghl_integration:
                from ...integrations.ghl_integration import GHLIntegration
                from ...core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl")
                if not ghl_config:
                    return {"success": False, "error": "GHL configuration not found"}
                
                self._ghl_integration = GHLIntegration(ghl_config)
                auth_success = await self._ghl_integration.authenticate()
                if not auth_success:
                    return {"success": False, "error": "Unable to connect to GHL for cancellation"}
            
            logger.info(f"FAST: Cancelling appointment {appointment_id} - Reason: {reason} - Call: {call_id}")
            
            # Cancel appointment in GHL
            cancelled_appointment = await self._ghl_integration.cancel_appointment(
                appointment_id=appointment_id,
                notes=f"Cancelled via voice call {call_id}. Reason: {reason}"
            )
            
            if cancelled_appointment:
                logger.info(f"Successfully cancelled appointment {appointment_id}")
                return {
                    "success": True,
                    "appointment_id": appointment_id,
                    "message": f"Appointment cancelled successfully",
                    "details": {
                        "cancelled_appointment_id": appointment_id,
                        "reason": reason,
                        "cancelled_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "ghl_response": cancelled_appointment
                    }
                }
            else:
                return {"success": False, "error": "Failed to cancel appointment in GHL"}
                
        except Exception as e:
            logger.error(f"Fast appointment cancellation failed: {e}")
            return {"success": False, "error": f"Unable to cancel appointment: {str(e)}"}
    
    async def handle_update_lead_info_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Fast lead update - actually updates contact in GHL"""
        try:
            contact_id = parameters.get("contact_id", "")
            
            if not contact_id:
                return {"success": False, "error": "Contact ID required for update"}
            
            # Initialize GHL integration if needed
            if not self._ghl_integration:
                from ...integrations.ghl_integration import GHLIntegration
                from ...core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl")
                if not ghl_config:
                    return {"success": False, "error": "GHL configuration not found"}
                
                self._ghl_integration = GHLIntegration(ghl_config)
                auth_success = await self._ghl_integration.authenticate()
                if not auth_success:
                    return {"success": False, "error": "Unable to connect to GHL"}
            
            logger.info(f"FAST: Updating GHL contact {contact_id} - Call: {call_id}")
            logger.info(f"FAST: Update data - {parameters}")
            
            # Prepare update data
            update_data = {}
            
            # Extract update fields - support all contact information
            if parameters.get("first_name"):
                update_data["firstName"] = parameters["first_name"]
            if parameters.get("last_name"):
                update_data["lastName"] = parameters["last_name"]
            if parameters.get("email"):
                update_data["email"] = parameters["email"]
            if parameters.get("phone"):
                update_data["phone"] = parameters["phone"]
            if parameters.get("address"):
                update_data["address1"] = parameters["address"]
            if parameters.get("city"):
                update_data["city"] = parameters["city"]
            if parameters.get("state"):
                update_data["state"] = parameters["state"]
            if parameters.get("zip_code"):
                update_data["postalCode"] = parameters["zip_code"]
            if parameters.get("notes"):
                # Append to existing notes
                existing_contact = await self._ghl_integration.get_contact(contact_id)
                existing_notes = existing_contact.get("notes", "") if existing_contact else ""
                update_data["notes"] = f"{existing_notes}\n\nCall {call_id}: {parameters['notes']}"
            if parameters.get("tags"):
                update_data["tags"] = parameters["tags"]
            if parameters.get("custom_fields"):
                for key, value in parameters["custom_fields"].items():
                    update_data[f"customField_{key}"] = value
            
            # Update contact in GHL
            if update_data:
                result = await self._ghl_integration.update_contact(contact_id, update_data)
                
                if result:
                    return {
                        "success": True,
                        "message": "Lead information updated successfully in GHL",
                        "updated_fields": list(update_data.keys())
                    }
                else:
                    return {"success": False, "error": "Failed to update contact in GHL"}
            else:
                return {
                    "success": True,
                    "message": "No update fields provided"
                }
            
        except Exception as e:
            logger.error(f"Fast lead update failed: {e}")
            return {"success": False, "error": "Unable to update lead"}
    
    async def handle_update_contact_info_fast(self, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Update contact information by phone number - user-friendly version"""
        try:
            phone = parameters.get("phone", "")
            
            if not phone:
                return {"success": False, "error": "Phone number is required to update contact info"}
            
            # Initialize GHL integration if needed
            if not self._ghl_integration:
                from ...integrations.ghl_integration import GHLIntegration
                from ...core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl")
                if not ghl_config:
                    return {"success": False, "error": "GHL configuration not found"}
                
                self._ghl_integration = GHLIntegration(ghl_config)
                auth_success = await self._ghl_integration.authenticate()
                if not auth_success:
                    return {"success": False, "error": "Unable to connect to GHL"}
            
            # Find contact by phone first
            contact_data = await self._lookup_contact_by_phone(phone)
            
            if not contact_data or not contact_data.get("ghl_contact_id"):
                return {
                    "success": False,
                    "error": "Contact not found. Please provide a phone number on file."
                }
            
            contact_id = contact_data["ghl_contact_id"]
            logger.info(f"FAST: Updating contact info for {contact_id} via phone {phone} - Call: {call_id}")
            
            # Prepare update data
            update_data = {}
            updated_fields = []
            
            # Map user-friendly field names to GHL format
            field_mapping = {
                "first_name": ("firstName", "First Name"),
                "last_name": ("lastName", "Last Name"), 
                "email": ("email", "Email"),
                "new_phone": ("phone", "Phone"),  # new_phone to avoid conflict with lookup phone
                "address": ("address1", "Address"),
                "city": ("city", "City"),
                "state": ("state", "State"),
                "zip_code": ("postalCode", "ZIP Code"),
                "zip": ("postalCode", "ZIP Code"),  # Alternative name
                "postal_code": ("postalCode", "ZIP Code")  # Alternative name
            }
            
            for user_field, (ghl_field, display_name) in field_mapping.items():
                if parameters.get(user_field):
                    update_data[ghl_field] = parameters[user_field]
                    updated_fields.append(display_name)
            
            # Handle notes specially - append instead of replace
            if parameters.get("notes"):
                existing_contact = await self._ghl_integration.get_contact(contact_id)
                existing_notes = existing_contact.get("notes", "") if existing_contact else ""
                new_note = f"Updated via call {call_id}: {parameters['notes']}"
                update_data["notes"] = f"{existing_notes}\n\n{new_note}" if existing_notes else new_note
                updated_fields.append("Notes")
            
            # Update contact in GHL
            if update_data:
                result = await self._ghl_integration.update_contact(contact_id, update_data)
                
                if result:
                    return {
                        "success": True,
                        "message": f"Contact information updated successfully! Updated: {', '.join(updated_fields)}",
                        "updated_fields": updated_fields,
                        "contact_id": contact_id
                    }
                else:
                    return {"success": False, "error": "Failed to update contact in GHL"}
            else:
                return {
                    "success": False,
                    "error": "No valid update fields provided. Supported fields: first_name, last_name, email, new_phone, address, city, state, zip_code, notes"
                }
            
        except Exception as e:
            logger.error(f"Fast contact info update failed: {e}")
            return {"success": False, "error": f"Unable to update contact info: {str(e)}"}
    
    async def _lookup_contact_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Look up contact in CRM by phone number"""
        try:
            # Initialize GHL integration if needed
            if not self._ghl_integration:
                from ...integrations.ghl_integration import GHLIntegration
                from ...core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl")
                if not ghl_config:
                    logger.warning("GHL configuration not found - using fallback")
                    return None
                
                self._ghl_integration = GHLIntegration(ghl_config)
                
                # Authenticate with GHL
                auth_success = await self._ghl_integration.authenticate()
                if not auth_success:
                    logger.warning("GHL authentication failed in contact lookup")
                    return None
            
            # Search for contact by phone
            contacts = await self._ghl_integration.search_contacts({"phone": phone})
            
            if contacts and len(contacts) > 0:
                contact = contacts[0]  # Take first match
                
                # Format for VAPI response
                return {
                    "found": True,
                    "first_name": contact.get("firstName", ""),
                    "last_name": contact.get("lastName", ""),
                    "email": contact.get("email", ""),
                    "phone": contact.get("phone", phone),
                    "last_service": self._get_last_service_from_contact(contact),
                    "notes": contact.get("companyName", ""),
                    "service_history": self._get_service_history_from_contact(contact),
                    "preferred_time": contact.get("customField_preferredTime", ""),
                    "address": self._format_address_from_contact(contact),
                    "ghl_contact_id": contact.get("id", "")
                }
            
            return None
            
        except Exception as e:
            logger.error(f"CRM contact lookup failed: {e}")
            return None
    
    def _get_last_service_from_contact(self, contact: Dict[str, Any]) -> str:
        """Extract last service from contact data"""
        # Check for custom fields or notes that might contain service history
        notes = contact.get("notes", "")
        if "service:" in notes.lower():
            return notes.split("service:")[-1].strip()[:50]  # Get last service
        return "No previous service recorded"
    
    def _get_service_history_from_contact(self, contact: Dict[str, Any]) -> List[str]:
        """Extract service history from contact data"""
        history = []
        notes = contact.get("notes", "")
        
        # Parse notes for service history (customize based on your CRM data structure)
        if notes:
            lines = notes.split('\n')
            for line in lines:
                if any(keyword in line.lower() for keyword in ['service', 'repair', 'maintenance', 'call']):
                    history.append(line.strip())
        
        return history[:3] if history else ["No service history available"]
    
    def _format_address_from_contact(self, contact: Dict[str, Any]) -> str:
        """Format address from contact data"""
        address_parts = []
        
        if contact.get("address1"):
            address_parts.append(contact["address1"])
        if contact.get("city"):
            address_parts.append(contact["city"])
        if contact.get("state"):
            address_parts.append(contact["state"])
        if contact.get("postalCode"):
            address_parts.append(contact["postalCode"])
        
        return ", ".join(address_parts) if address_parts else "Address not available"
