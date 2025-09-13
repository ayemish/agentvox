"""
GoHighLevel CRM Integration
"""
import asyncio
import aiohttp
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

from ..core.crm_config import CRMConfig, CRMIntegration
from ..core.config import get_settings

logger = logging.getLogger(__name__)


class GHLIntegration(CRMIntegration):
    """GoHighLevel CRM integration implementation"""
    
    def __init__(self, config: CRMConfig, client_id: Optional[str] = None):
        self.config = config
        self.settings = get_settings()
        self.client_id = client_id
        self.access_token: Optional[str] = None
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session"""
        if self.session is None:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.config.timeout_seconds)
            )
        return self.session
    
    async def authenticate(self) -> bool:
        """Authenticate with GoHighLevel using PIT (Personal Integration Token)"""
        try:
            # Get client-specific PIT token if client_id provided
            pit_token = None
            if self.client_id:
                try:
                    from ..core.client_config import get_client_config
                    client_config = get_client_config(self.client_id)
                    pit_token = client_config.get_ghl_pit_token()
                except Exception as e:
                    logger.warning(f"Failed to get client-specific GHL token: {e}")
            
            # Fallback to global settings
            if not pit_token:
                pit_token = self.settings.ghl_api_key
                
            if not pit_token:
                logger.error("GHL PIT token not configured - authentication required")
                return False
            
            # Set PIT token as access token
            self.access_token = pit_token
            
            # Test the authentication by making a simple API call
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            # Test with a simple endpoint that works with PIT tokens
            location_id = self.settings.ghl_location_id
            if not location_id:
                logger.error("GHL location ID not configured - required for PIT token authentication")
                return False
                
            test_url = f"{self.config.endpoints.base_url}/contacts/?locationId={location_id}&limit=1"
            
            async with session.get(test_url, headers=headers) as response:
                if response.status == 200:
                    logger.info("Successfully authenticated with GoHighLevel using PIT token")
                    return True
                else:
                    response_text = await response.text()
                    logger.error(f"GHL authentication failed: {response.status} - {response_text}")
                    return False
                    
        except Exception as e:
            logger.error(f"GHL authentication error: {e}")
            return False
    
    async def create_contact(self, contact_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new contact in GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            # Map our fields to GHL fields
            ghl_data = self._map_fields_to_ghl(contact_data)
            
            # Add location ID if required
            if self.settings.ghl_location_id:
                ghl_data["locationId"] = self.settings.ghl_location_id
            
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.contacts_endpoint}"
            
            async with session.post(url, json=ghl_data, headers=headers) as response:
                if response.status in [200, 201]:
                    result = await response.json()
                    logger.info(f"GHL create contact RAW response: {result}")
                    logger.info(f"Response keys available: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
                    logger.info(f"Contact ID from response: {result.get('id')}")
                    mapped_result = self._map_fields_from_ghl(result)
                    logger.info(f"Mapped contact result: {mapped_result}")
                    return mapped_result
                else:
                    error_text = await response.text()
                    
                    # Handle duplicate contact error by returning existing contact ID
                    if response.status == 400 and "duplicated contacts" in error_text:
                        try:
                            import json
                            error_data = json.loads(error_text)
                            existing_contact_id = error_data.get("meta", {}).get("contactId")
                            if existing_contact_id:
                                logger.info(f"Contact already exists, using existing ID: {existing_contact_id}")
                                return {"id": existing_contact_id, "firstName": ghl_data.get("firstName"), "lastName": ghl_data.get("lastName")}
                        except:
                            pass
                    
                    logger.error(f"Failed to create GHL contact: {response.status} - {error_text}")
                    logger.error(f"Request data was: {ghl_data}")
                    logger.error(f"Request URL was: {url}")
                    raise Exception(f"GHL create contact failed: {response.status} - {error_text}")
                    
        except Exception as e:
            logger.error(f"Error creating GHL contact: {e}")
            raise
    
    async def update_contact(self, contact_id: str, contact_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing contact in GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            ghl_data = self._map_fields_to_ghl(contact_data)
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.contacts_endpoint}/{contact_id}"
            
            async with session.put(url, json=ghl_data, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"Updated GHL contact: {contact_id}")
                    return self._map_fields_from_ghl(result)
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to update GHL contact: {response.status} - {error_text}")
                    raise Exception(f"GHL update contact failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error updating GHL contact {contact_id}: {e}")
            raise
    
    async def get_contact(self, contact_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve contact by ID from GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.contacts_endpoint}/{contact_id}"
            
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    return self._map_fields_from_ghl(result)
                elif response.status == 404:
                    return None
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to get GHL contact: {response.status} - {error_text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting GHL contact {contact_id}: {e}")
            return None
    
    async def search_contacts(self, search_criteria: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search contacts in GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            # Build query parameters for GHL search
            params = {}
            
            # Add location ID for GHL API access control (required)
            if self.settings.ghl_location_id:
                params["locationId"] = self.settings.ghl_location_id
            
            # GHL search uses 'query' parameter for general search including phone
            search_query = []
            if "phone" in search_criteria:
                search_query.append(search_criteria["phone"])
            if "email" in search_criteria:
                search_query.append(search_criteria["email"])
            if "name" in search_criteria:
                search_query.append(search_criteria["name"])
            
            if search_query:
                params["query"] = " ".join(search_query)
            
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.contacts_endpoint}"
            
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    result = await response.json()
                    contacts = result.get("contacts", []) if isinstance(result, dict) else result
                    return [self._map_fields_from_ghl(contact) for contact in contacts]
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to search GHL contacts: {response.status} - {error_text}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error searching GHL contacts: {e}")
            return []
    
    async def create_appointment(self, appointment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new appointment in GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-07-28"  # Required version for appointments endpoint
            }
            
            # Map appointment data to GHL format
            ghl_data = self._map_appointment_to_ghl(appointment_data)
            logger.info(f"GHL appointment request data: {ghl_data}")
            
            # Use the correct appointments endpoint from API docs
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.appointments_endpoint}"
            logger.info(f"GHL appointment URL: {url}")
            logger.info(f"GHL appointment headers: {headers}")
            
            async with session.post(url, json=ghl_data, headers=headers) as response:
                if response.status in [200, 201]:
                    result = await response.json()
                    logger.info(f"GHL create appointment RAW response: {result}")
                    logger.info(f"GHL appointment ID from response: {result.get('id')}")
                    mapped_result = self._map_appointment_from_ghl(result)
                    logger.info(f"Mapped appointment result: {mapped_result}")
                    return mapped_result
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to create GHL appointment: {response.status} - {error_text}")
                    logger.error(f"Request data was: {ghl_data}")
                    logger.error(f"Request URL was: {url}")
                    
                    # Handle specific error cases
                    if response.status == 403:
                        raise Exception(f"GHL calendar permission denied - check API token scopes and calendar access")
                    elif response.status == 404:
                        raise Exception(f"GHL calendar not found - check calendar ID: {ghl_data.get('calendarId')}")
                    else:
                        raise Exception(f"GHL create appointment failed: {response.status} - {error_text}")
                    
        except Exception as e:
            logger.error(f"Error creating GHL appointment: {e}")
            raise
    
    async def update_appointment(self, appointment_id: str, appointment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing appointment in GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            ghl_data = self._map_appointment_to_ghl(appointment_data)
            
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.appointments_endpoint}/{appointment_id}"
            
            async with session.put(url, json=ghl_data, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"Updated GHL appointment: {appointment_id}")
                    return self._map_appointment_from_ghl(result)
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to update GHL appointment: {response.status} - {error_text}")
                    raise Exception(f"GHL update appointment failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error updating GHL appointment {appointment_id}: {e}")
            raise
    
    async def cancel_appointment(self, appointment_id: str, notes: str = "") -> Dict[str, Any]:
        """Cancel/delete appointment in GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-04-15"  # Correct API version for calendar events
            }
            
            # Use the correct delete event endpoint from GHL API docs
            url = f"{self.config.endpoints.base_url}/calendars/events/{appointment_id}"
            
            # Based on API docs, DELETE requests may need an empty body
            # Add timeout to prevent hanging
            import asyncio
            async with asyncio.timeout(10):  # 10 second timeout
                async with session.delete(url, json={}, headers=headers) as response:
                    if response.status in [200, 201]:
                        result = await response.json()
                        logger.info(f"Cancelled GHL appointment: {appointment_id}")
                        return result
                    else:
                        error_text = await response.text()
                        logger.error(f"Failed to cancel GHL appointment: {response.status} - {error_text}")
                        raise Exception(f"GHL cancel appointment failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error cancelling GHL appointment {appointment_id}: {e}")
            raise

    async def create_contact_note(self, contact_id: str, note_body: str) -> Dict[str, Any]:
        """Create a note for a contact in GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-07-28"  # Version per GHL docs
            }
            
            note_data = {
                "body": note_body
            }
            
            url = f"{self.config.endpoints.base_url}/contacts/{contact_id}/notes"
            
            logger.info(f"Creating note for contact {contact_id}")
            
            async with session.post(url, json=note_data, headers=headers) as response:
                if response.status in [200, 201]:
                    result = await response.json()
                    logger.info(f"Successfully created note for contact {contact_id}")
                    return result
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to create GHL note: {response.status} - {error_text}")
                    raise Exception(f"GHL create note failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error creating GHL note for contact {contact_id}: {e}")
            raise
    
    async def get_contact_appointments(self, contact_id: str) -> List[Dict[str, Any]]:
        """Get appointments for a specific contact using GHL API"""
        try:
            logger.info(f"🔍 Starting appointment lookup for contact: {contact_id}")
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            # Use the correct GHL API endpoint for contact appointments
            # Per GHL API docs: GET /contacts/{contactId}/appointments
            url = f"{self.config.endpoints.base_url}/contacts/{contact_id}/appointments"
            logger.info(f"📍 Making GHL API request to: {url}")
            
            async with session.get(url, headers=headers) as response:
                logger.info(f"📊 GHL API response status: {response.status}")
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"📋 Raw GHL API response: {result}")
                    
                    # GHL returns appointments as "events" in the API response
                    if isinstance(result, list):
                        appointments = result
                        logger.info(f"✅ Found appointments as direct list: {len(appointments)} items")
                    elif isinstance(result, dict) and "events" in result:
                        appointments = result["events"]
                        logger.info(f"✅ Found appointments in 'events' key: {len(appointments)} items")
                    elif isinstance(result, dict) and "appointments" in result:
                        appointments = result["appointments"]
                        logger.info(f"✅ Found appointments in 'appointments' key: {len(appointments)} items")
                    else:
                        appointments = []
                        logger.warning(f"❌ No appointments found in response. Response keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
                    
                    logger.info(f"🎯 Total appointments found: {len(appointments)}")
                    
                    if appointments:
                        logger.info(f"📝 Sample appointment structure: {appointments[0]}")
                        try:
                            mapped_appointments = []
                            for i, apt in enumerate(appointments):
                                logger.info(f"🔄 Mapping appointment {i+1}/{len(appointments)}: {apt.get('id', 'No ID')}")
                                try:
                                    mapped = self._map_appointment_from_ghl(apt)
                                    mapped_appointments.append(mapped)
                                    logger.info(f"✅ Mapped appointment {i+1}: {mapped.get('id', 'No ID')} - {mapped.get('appointmentStatus', 'No Status')}")
                                except Exception as single_mapping_error:
                                    logger.error(f"❌ Error mapping single appointment {i+1}: {single_mapping_error}")
                                    # Use raw appointment as fallback for this one
                                    mapped_appointments.append(apt)
                                    logger.info(f"🔄 Using raw appointment {i+1} as fallback")
                            
                            logger.info(f"🎉 Successfully processed {len(mapped_appointments)} appointments")
                            return mapped_appointments
                        except Exception as mapping_error:
                            logger.error(f"❌ Error in appointment mapping loop: {mapping_error}")
                            logger.error(f"🔍 Returning raw appointments as complete fallback")
                            return appointments
                    else:
                        logger.info(f"📭 No appointments returned for contact {contact_id}")
                        return []
                else:
                    error_text = await response.text()
                    logger.error(f"❌ GHL API failed: {response.status} - {error_text}")
                    return []
                    
        except Exception as e:
            logger.error(f"💥 Exception in get_contact_appointments for {contact_id}: {e}")
            import traceback
            logger.error(f"📍 Full traceback: {traceback.format_exc()}")
            return []
    
    def _map_appointment_from_ghl(self, ghl_appointment: Dict[str, Any]) -> Dict[str, Any]:
        """Map GHL appointment format to standard appointment format"""
        try:
            logger.info(f"🗂️  Mapping GHL appointment with keys: {list(ghl_appointment.keys())}")
            logger.info(f"📋 Original appointment data: {ghl_appointment}")
            
            # GHL appointments come with this structure:
            # - appointmentStatus: 'confirmed', 'cancelled', etc.
            # - startTime: '2025-09-12 14:00:00'
            # - endTime: '2025-09-12 14:20:00'
            # - title: 'Appointment Title'
            # - id: 'unique_appointment_id'
            
            mapped = {
                "id": ghl_appointment.get("id"),
                "title": ghl_appointment.get("title", "Appointment"),
                "startTime": ghl_appointment.get("startTime"),
                "endTime": ghl_appointment.get("endTime"),
                "appointmentStatus": ghl_appointment.get("appointmentStatus"),
                "status": ghl_appointment.get("appointmentStatus"),  # Duplicate for compatibility
                "contactId": ghl_appointment.get("contactId"),
                "calendarId": ghl_appointment.get("calendarId"),
                "address": ghl_appointment.get("address"),
                "notes": ghl_appointment.get("notes", ""),
                "assignedUserId": ghl_appointment.get("assignedUserId"),
                "dateAdded": ghl_appointment.get("dateAdded"),
                "dateUpdated": ghl_appointment.get("dateUpdated"),
                # Keep original data for reference
                "_original_ghl_data": ghl_appointment
            }
            
            logger.info(f"✅ Mapped appointment result: {mapped}")
            return mapped
            
        except Exception as e:
            logger.error(f"❌ Error mapping GHL appointment: {e}")
            logger.error(f"🔍 Input appointment data: {ghl_appointment}")
            # Return original data if mapping fails
            return ghl_appointment
    
    async def get_available_slots(self, date_range: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get available appointment slots from GoHighLevel using correct API format"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Accept": "application/json", 
                "Version": "2021-04-15"  # Correct API version for free-slots endpoint
            }
            
            # Debug log the exact authorization header being used
            logger.info(f"Authorization header: {headers['Authorization']}")
            logger.info(f"Access token: {self.access_token[:15]}...")
            
            calendar_id = self.settings.ghl_calendar_id or date_range.get("calendar_id")
            logger.info(f"Using calendar ID: {calendar_id} (from settings: {self.settings.ghl_calendar_id})")
            
            if not calendar_id:
                logger.warning("No calendar ID configured for GHL availability check")
                return []
            
            # Convert date strings to timestamps (GHL expects milliseconds)
            from datetime import datetime
            start_date_str = date_range.get("start_date", "")
            end_date_str = date_range.get("end_date", "")
            
            if start_date_str:
                start_dt = datetime.strptime(start_date_str, "%Y-%m-%d")
                start_timestamp = int(start_dt.timestamp() * 1000)
            else:
                logger.error("start_date is required for free slots")
                return []
                
            if end_date_str:
                end_dt = datetime.strptime(end_date_str, "%Y-%m-%d")
                # Set to end of day (23:59:59)
                end_dt = end_dt.replace(hour=23, minute=59, second=59)
                end_timestamp = int(end_dt.timestamp() * 1000)
            else:
                # Default to same day end
                end_dt = start_dt.replace(hour=23, minute=59, second=59)
                end_timestamp = int(end_dt.timestamp() * 1000)
            
            # Build query parameters as required by GHL API
            params = {
                "startDate": start_timestamp,
                "endDate": end_timestamp
            }
            
            # Use correct GHL free-slots endpoint format
            url = f"{self.config.endpoints.base_url}/calendars/{calendar_id}/free-slots"
            
            logger.info(f"Getting GHL free slots: {url} with params: {params}")
            logger.info(f"Calendar ID: {calendar_id}, Start: {start_timestamp}, End: {end_timestamp}")
            
            
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"GHL free-slots response: {result}")
                    
                    # GHL returns slots grouped by date: {"2025-09-11": {"slots": [...]}
                    if isinstance(result, list):
                        return result
                    elif isinstance(result, dict):
                        # Extract slots from date-grouped response
                        all_slots = []
                        for date_key, date_data in result.items():
                            if isinstance(date_data, dict) and "slots" in date_data:
                                for slot in date_data["slots"]:
                                    all_slots.append({
                                        "date": date_key,
                                        "time": slot,
                                        "datetime": slot
                                    })
                        return all_slots
                    else:
                        return []
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to get GHL free slots: {response.status} - {error_text}")
                    logger.error(f"Request URL: {url}")
                    logger.error(f"Request params: {params}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error getting GHL availability: {e}")
            return []
    
    def _map_fields_to_ghl(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Map our standard fields to GHL format"""
        ghl_data = {}
        
        field_mapping = self.config.field_mapping
        
        # Prioritize direct GHL format first, then fall back to mapped fields
        if "firstName" in data:
            ghl_data["firstName"] = data["firstName"]
        elif "first_name" in data:
            ghl_data[field_mapping.first_name] = data["first_name"]
            
        if "lastName" in data:
            ghl_data["lastName"] = data["lastName"]
        elif "last_name" in data:
            ghl_data[field_mapping.last_name] = data["last_name"]
            
        if "phone" in data:
            ghl_data["phone"] = data["phone"]
        elif "phone_number" in data:
            ghl_data[field_mapping.phone_number] = data["phone_number"]
            
        if "email" in data:
            ghl_data["email"] = data["email"]
        
        # Pass through direct GHL format fields
        ghl_format_fields = ["name", "source", "tags", "customFields", "companyName", "address1", "city", "state", "postalCode"]
        for field in ghl_format_fields:
            if field in data:
                ghl_data[field] = data[field]
        
        # Map custom fields (legacy format)
        for our_field, ghl_field in field_mapping.custom_fields.items():
            if our_field in data:
                ghl_data[ghl_field] = data[our_field]
        
        return ghl_data
    
    def _map_fields_from_ghl(self, ghl_data: Dict[str, Any]) -> Dict[str, Any]:
        """Map GHL data back to our standard format"""
        data = {}
        
        # Handle nested contact structure - GHL API returns contact data under "contact" key
        contact_data = ghl_data.get("contact", ghl_data)  # Use nested contact or fall back to root
        
        # Map direct GHL fields first  
        data["id"] = contact_data.get("id")  # Use "id" instead of customer_id for contact ID
        data["phone"] = contact_data.get("phone")
        data["email"] = contact_data.get("email") 
        data["firstName"] = contact_data.get("firstName")
        data["lastName"] = contact_data.get("lastName")
        data["name"] = contact_data.get("name") or f"{contact_data.get('firstName', '')} {contact_data.get('lastName', '')}".strip()
        
        # Map address fields
        data["address1"] = contact_data.get("address1")
        data["city"] = contact_data.get("city") 
        data["state"] = contact_data.get("state")
        data["postalCode"] = contact_data.get("postalCode")
        data["country"] = contact_data.get("country")
        
        # Legacy format for backward compatibility
        field_mapping = self.config.field_mapping
        if not data["id"]:
            data["customer_id"] = contact_data.get(field_mapping.customer_id)
        if not data["phone"]:
            data["phone_number"] = contact_data.get(field_mapping.phone_number)
        if not data["email"]:
            data["email"] = contact_data.get(field_mapping.email)
        if not data["firstName"]:
            data["first_name"] = contact_data.get(field_mapping.first_name)
        if not data["lastName"]:
            data["last_name"] = contact_data.get(field_mapping.last_name)
        
        # Map custom fields back
        for our_field, ghl_field in field_mapping.custom_fields.items():
            if ghl_field in ghl_data:
                data[our_field] = ghl_data[ghl_field]
        
        return data
    
    def _map_appointment_to_ghl(self, appointment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Map appointment data to GHL format - Based on official API docs"""
        # Hardcode location ID for now since app needs restart to pick up env var changes
        location_id = self.settings.ghl_location_id or "nzRSWNuVjRpYxyPoZYx6"
        calendar_id = self.settings.ghl_calendar_id or "WXx2zpJfOCPuIolzdxZq"
        
        # Parse start time and generate end time (1 hour later by default)
        start_time = appointment_data.get("scheduled_time")
        end_time = appointment_data.get("end_time")
        
        if start_time and not end_time:
            # Generate end time (1 hour after start time)
            from datetime import datetime, timedelta
            try:
                if 'T' in start_time:
                    start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                else:
                    start_dt = datetime.fromisoformat(start_time)
                end_dt = start_dt + timedelta(hours=1)
                end_time = end_dt.isoformat()
            except:
                end_time = start_time  # Fallback
        
        # Format according to GHL API docs - ONLY required fields
        ghl_data = {
            "calendarId": appointment_data.get("calendar_id") or calendar_id,
            "locationId": location_id,
            "contactId": appointment_data.get("customer_id"),
            "startTime": start_time
        }
        
        return ghl_data
    
    def _map_appointment_from_ghl(self, ghl_data: Dict[str, Any]) -> Dict[str, Any]:
        """Map GHL appointment data to our format"""
        return {
            "appointment_id": ghl_data.get("id"),
            "scheduled_time": ghl_data.get("startTime"),
            "end_time": ghl_data.get("endTime"),
            "service_type": ghl_data.get("title"),
            "notes": ghl_data.get("notes"),
            "customer_id": ghl_data.get("contactId"),
            "status": ghl_data.get("status") or ghl_data.get("appointmentStatus")  # Handle both field names
        }
    
    def _format_time_slot(self, slot_data: Dict[str, Any]) -> Dict[str, Any]:
        """Format time slot data"""
        return {
            "start_time": slot_data.get("startTime"),
            "end_time": slot_data.get("endTime"),
            "duration": slot_data.get("duration", 60),
            "available": True
        }
    

    async def reschedule_appointment(self, appointment_id: str, new_datetime: str, reason: Optional[str] = None) -> Dict[str, Any]:
        """Reschedule an appointment in GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-04-15"  # Correct version for reschedule per GHL docs
            }
            
            # Calculate end time (1 hour after start)
            from datetime import datetime, timedelta
            try:
                start_dt = datetime.fromisoformat(new_datetime.replace('Z', '+00:00'))
                end_dt = start_dt + timedelta(hours=1)
                end_datetime = end_dt.isoformat()
            except:
                end_datetime = new_datetime  # Fallback
            
            # Use fields as per GHL official documentation
            reschedule_data = {
                "startTime": new_datetime,
                "endTime": end_datetime,
                "appointmentStatus": "confirmed",
                "ignoreFreeSlotValidation": True,  # Allow rescheduling to any time
                "toNotify": False  # Don't send notifications during reschedule
            }
            
            # Use correct update appointment endpoint from GHL API docs
            url = f"{self.config.endpoints.base_url}/calendars/events/appointments/{appointment_id}"
            
            async with session.put(url, json=reschedule_data, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"Rescheduled GHL appointment: {appointment_id} to {new_datetime}")
                    return self._map_appointment_from_ghl(result)
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to reschedule GHL appointment: {response.status} - {error_text}")
                    raise Exception(f"GHL reschedule appointment failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error rescheduling GHL appointment {appointment_id}: {e}")
            raise

    async def get_calendar_details(self, calendar_id: Optional[str] = None) -> Dict[str, Any]:
        """Get calendar details and settings from GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            calendar_id = calendar_id or self.settings.ghl_calendar_id
            if not calendar_id:
                raise Exception("No calendar ID provided or configured")
            
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.custom_endpoints['calendars']}/{calendar_id}"
            
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"Retrieved GHL calendar details for: {calendar_id}")
                    return result
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to get GHL calendar: {response.status} - {error_text}")
                    raise Exception(f"GHL get calendar failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error getting GHL calendar {calendar_id}: {e}")
            raise

    async def get_appointment_details(self, appointment_id: str) -> Dict[str, Any]:
        """Get specific appointment details from GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.appointments_endpoint}/{appointment_id}"
            
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"Retrieved GHL appointment: {appointment_id}")
                    return self._map_appointment_from_ghl(result)
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to get GHL appointment: {response.status} - {error_text}")
                    raise Exception(f"GHL get appointment failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error getting GHL appointment {appointment_id}: {e}")
            raise

    async def list_appointments(self, contact_id: str, date_range: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        """List appointments for a contact from GoHighLevel"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            params = {"contactId": contact_id}
            if date_range:
                if "start_date" in date_range:
                    params["startDate"] = date_range["start_date"]
                if "end_date" in date_range:
                    params["endDate"] = date_range["end_date"]
            
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.appointments_endpoint}"
            
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    result = await response.json()
                    appointments = result.get("appointments", [])
                    logger.info(f"Retrieved {len(appointments)} GHL appointments for contact: {contact_id}")
                    return [self._map_appointment_from_ghl(apt) for apt in appointments]
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to list GHL appointments: {response.status} - {error_text}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error listing GHL appointments for {contact_id}: {e}")
            return []

    async def check_availability(self, calendar_id: Optional[str] = None, date_time: Optional[str] = None, duration_minutes: int = 60) -> Dict[str, Any]:
        """Check if a specific time slot is available in GoHighLevel calendar"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            calendar_id = calendar_id or self.settings.ghl_calendar_id
            if not calendar_id:
                raise Exception("No calendar ID provided or configured")
            
            params = {}
            if date_time:
                params["startDate"] = date_time
            if duration_minutes:
                params["duration"] = duration_minutes
            
            # Use free-slots endpoint to check availability
            url = f"{self.config.endpoints.base_url}{self.config.endpoints.custom_endpoints['free_slots'].format(calendar_id=calendar_id)}"
            
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    result = await response.json()
                    slots = result.get("slots", [])
                    
                    # Check if requested time is available
                    if date_time:
                        is_available = any(slot.get("startTime") == date_time for slot in slots)
                        return {
                            "available": is_available,
                            "requested_time": date_time,
                            "alternative_slots": slots[:5] if not is_available else []
                        }
                    
                    return {
                        "available": len(slots) > 0,
                        "available_slots": slots
                    }
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to check GHL availability: {response.status} - {error_text}")
                    return {"available": False, "error": error_text}
                    
        except Exception as e:
            logger.error(f"Error checking GHL availability: {e}")
            return {"available": False, "error": str(e)}

    async def send_message(self, contact_id: str, message: str, channel_type: str, channel_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Send message through the same channel it was received from"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Version": "2021-07-28"  # Required for GHL API
            }
            
            # Build message payload based on channel type
            message_data = {
                "contactId": contact_id,
                "locationId": self.settings.ghl_location_id,
                "message": message
            }
            
            # Channel-specific configuration
            if channel_type.upper() == "SMS":
                message_data["type"] = "SMS"
                
            elif channel_type.upper() == "EMAIL":
                message_data["type"] = "Email"
                if channel_metadata:
                    message_data["subject"] = channel_metadata.get("subject", "Response from Tennessee Standard Plumbing")
                    message_data["emailMessageId"] = channel_metadata.get("thread_id")  # For email threading
                    
            elif channel_type.upper() == "WEBCHAT":
                message_data["type"] = "GMB" 
                # Note: GHL uses "GMB" type for website chat
                
            elif channel_type.upper() == "FACEBOOK":
                message_data["type"] = "FB" 
                if channel_metadata:
                    message_data["altId"] = channel_metadata.get("fb_thread_id")
                    
            elif channel_type.upper() == "INSTAGRAM":
                message_data["type"] = "IG"
                if channel_metadata:
                    message_data["altId"] = channel_metadata.get("ig_thread_id")
                    
            elif channel_type.upper() == "WHATSAPP":
                message_data["type"] = "WhatsApp"
                
            elif channel_type.upper() == "GOOGLE_REVIEWS":
                message_data["type"] = "GMB"
                message_data["replyMessageBody"] = message
                
            else:
                # Default to SMS if channel type unknown
                message_data["type"] = "SMS"
                logger.warning(f"Unknown channel type '{channel_type}', defaulting to SMS")
            
            url = f"{self.config.endpoints.base_url}/conversations/messages"
            
            async with session.post(url, json=message_data, headers=headers) as response:
                if response.status in [200, 201]:
                    result = await response.json()
                    logger.info(f"Sent {channel_type} message to contact {contact_id}")
                    return {
                        "success": True,
                        "message_id": result.get("messageId"),
                        "channel": channel_type,
                        "status": "sent",
                        "ghl_response": result
                    }
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to send {channel_type} message: {response.status} - {error_text}")
                    raise Exception(f"Message send failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error sending {channel_type} message to {contact_id}: {e}")
            raise

    async def send_sms(self, contact_id: str, message: str) -> Dict[str, Any]:
        """Send SMS message (convenience method)"""
        return await self.send_message(contact_id, message, "SMS")

    async def send_email(self, contact_id: str, message: str, subject: str = "Message from Tennessee Standard Plumbing", thread_id: Optional[str] = None) -> Dict[str, Any]:
        """Send email message (convenience method)"""
        metadata = {"subject": subject}
        if thread_id:
            metadata["thread_id"] = thread_id
        return await self.send_message(contact_id, message, "EMAIL", metadata)

    async def send_webchat_message(self, contact_id: str, message: str) -> Dict[str, Any]:
        """Send website chat message (convenience method)"""
        return await self.send_message(contact_id, message, "WEBCHAT")

    async def send_facebook_message(self, contact_id: str, message: str, fb_thread_id: Optional[str] = None) -> Dict[str, Any]:
        """Send Facebook message (convenience method)"""
        metadata = {"fb_thread_id": fb_thread_id} if fb_thread_id else None
        return await self.send_message(contact_id, message, "FACEBOOK", metadata)

    async def send_instagram_message(self, contact_id: str, message: str, ig_thread_id: Optional[str] = None) -> Dict[str, Any]:
        """Send Instagram message (convenience method)"""
        metadata = {"ig_thread_id": ig_thread_id} if ig_thread_id else None
        return await self.send_message(contact_id, message, "INSTAGRAM", metadata)

    async def get_conversation_history(self, contact_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get conversation history for a contact across all channels"""
        try:
            session = await self._get_session()
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Version": "2021-07-28"
            }
            
            params = {
                "contactId": contact_id,
                "limit": limit
            }
            
            url = f"{self.config.endpoints.base_url}/conversations/search"
            
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    result = await response.json()
                    conversations = result.get("conversations", [])
                    
                    # Extract message history across all channels
                    message_history = []
                    for conv in conversations:
                        for message in conv.get("messages", []):
                            message_history.append({
                                "id": message.get("id"),
                                "channel": message.get("type", "unknown"),
                                "direction": message.get("direction", "unknown"),
                                "content": message.get("body", ""),
                                "timestamp": message.get("dateAdded"),
                                "contact_id": contact_id,
                                "conversation_id": conv.get("id")
                            })
                    
                    # Sort by timestamp (newest first)
                    message_history.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
                    
                    logger.info(f"Retrieved {len(message_history)} messages for contact {contact_id}")
                    return message_history[:limit]
                    
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to get conversation history: {response.status} - {error_text}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error getting conversation history for {contact_id}: {e}")
            return []

    def detect_message_channel(self, webhook_data: Dict[str, Any]) -> str:
        """Detect which channel a webhook message came from"""
        message_type = webhook_data.get("type", "").upper()
        
        channel_mapping = {
            "SMS": "SMS",
            "EMAIL": "EMAIL", 
            "GMB": "WEBCHAT",  # Google My Business / Website chat
            "FB": "FACEBOOK",
            "IG": "INSTAGRAM",
            "WHATSAPP": "WHATSAPP",
            "CALL": "VOICE"
        }
        
        detected_channel = channel_mapping.get(message_type, "SMS")  # Default to SMS
        logger.info(f"Detected message channel: {detected_channel} from webhook type: {message_type}")
        
        return detected_channel

    async def respond_to_webhook_message(self, webhook_data: Dict[str, Any], ai_response: str) -> Dict[str, Any]:
        """Respond to a webhook message using the same channel it came from"""
        try:
            # Extract contact and channel info from webhook
            contact_id = webhook_data.get("contactId") or webhook_data.get("contact_id")
            if not contact_id:
                raise Exception("No contact ID found in webhook data")
            
            # Detect the original channel
            original_channel = self.detect_message_channel(webhook_data)
            
            # Extract any channel-specific metadata for threading
            channel_metadata = {}
            if original_channel == "EMAIL":
                channel_metadata["subject"] = f"Re: {webhook_data.get('subject', '')}"
                channel_metadata["thread_id"] = webhook_data.get("conversationId")
            elif original_channel == "FACEBOOK":
                channel_metadata["fb_thread_id"] = webhook_data.get("altId")
            elif original_channel == "INSTAGRAM":
                channel_metadata["ig_thread_id"] = webhook_data.get("altId")
            
            # Send response through the same channel
            response_result = await self.send_message(
                contact_id=contact_id,
                message=ai_response,
                channel_type=original_channel,
                channel_metadata=channel_metadata if channel_metadata else None
            )
            
            logger.info(f"Successfully responded via {original_channel} to contact {contact_id}")
            return response_result
            
        except Exception as e:
            logger.error(f"Error responding to webhook message: {e}")
            raise

    async def close(self):
        """Close the integration and clean up resources"""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def __aenter__(self):
        """Context manager entry"""
        await self.authenticate()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - ensure cleanup"""
        await self.close()