"""
Contact Update Agent - AI-powered field resolution and contact updates
Uses LangGraph best practices for intelligent contact management
"""
import json
import logging
import time
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent
from ..core.ai_reasoning import get_ai_reasoning, ResponseFormat

logger = logging.getLogger(__name__)


class ContactUpdateAgent(BaseAgent):
    """Agent for intelligent contact updates using AI field resolution"""
    
    def __init__(self, industry_key: str, client_id: str):
        super().__init__("contact_update")
        self.industry_key = industry_key
        self.client_id = client_id
    
    def get_system_prompt(self) -> str:
        return """You are a Contact Update Agent that intelligently processes contact information updates.

Your responsibilities:
1. Analyze customer messages for contact update requests
2. Extract and validate contact field values using AI reasoning
3. Map natural language to appropriate CRM fields
4. Execute contact updates through CRM integration
5. Provide clear confirmation to customers

Core capabilities:
- Parse address changes from natural language
- Handle phone, email, name updates
- Validate field formats (zip codes, phone numbers, emails)
- Support flexible field name variations
- Confirm updates with customers

Always prioritize:
1. Data accuracy and validation
2. Clear customer communication
3. Proper error handling
4. Field format consistency

Use AI reasoning to understand customer intent and extract structured data."""
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process contact update request using AI-powered field resolution"""
        start_time = time.time()
        
        try:
            customer_id = state.get("customer_id")
            message = state.get("current_message", "")
            
            logger.info(f"Contact update agent processing for customer {customer_id}")
            
            # Step 1: AI-powered field extraction and validation
            field_analysis = await self._analyze_contact_fields(message, state)
            
            if not field_analysis.get("has_update_request"):
                return self._update_state(state, {
                    "response": {"content": "I don't see any contact information to update in your message. Please let me know what you'd like to change."},
                    "next_agent": "communication"
                })
            
            # Step 2: Validate and normalize extracted fields
            validated_fields = await self._validate_extracted_fields(field_analysis.get("extracted_fields", {}))
            
            if not validated_fields:
                return self._update_state(state, {
                    "response": {"content": "I couldn't extract valid contact information from your message. Please provide the specific details you'd like to update."},
                    "next_agent": "communication"
                })
            
            # Step 3: Execute contact update through CRM
            update_result = await self._execute_contact_update(customer_id, validated_fields, state)
            
            # Step 4: Generate intelligent response
            response = await self._generate_update_response(validated_fields, update_result)
            
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_interaction(
                state=state,
                request_data={"message": message, "customer_id": customer_id},
                response_data={"fields_updated": list(validated_fields.keys()), "success": update_result.get("success", False)},
                processing_time_ms=processing_time,
                success=update_result.get("success", False)
            )
            
            return self._update_state(state, {
                "response": response,
                "contact_update_result": update_result,
                "updated_fields": validated_fields,
                "next_agent": "communication"
            })
            
        except Exception as e:
            logger.error(f"Contact update agent error for customer {customer_id}: {e}")
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_interaction(
                state=state,
                request_data={"message": message, "customer_id": customer_id},
                response_data={"error": str(e)},
                processing_time_ms=processing_time,
                success=False,
                error_message=str(e)
            )
            
            return self._update_state(state, {
                "response": {"content": "I had trouble processing your contact update. Please try again or contact us directly."},
                "error": str(e),
                "next_agent": "communication"
            })
    
    async def _analyze_contact_fields(self, message: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """Use AI to analyze message and extract contact field updates"""
        try:
            ai_reasoning = get_ai_reasoning()
            
            # Create specialized prompt for contact field extraction
            analysis_prompt = f"""
            Analyze the customer message to extract contact information updates.
            
            Customer message: "{message}"
            
            Extract the following information:
            1. Does the message contain a request to update contact information?
            2. What specific fields are mentioned (address, phone, email, name)?
            3. What are the exact values for each field?
            4. Parse addresses into components (street, city, state, zip)
            
            Return structured data for any fields found.
            """
            
            # Use AI reasoning with conversation context
            conversation_context = state.get("conversation_context", {})
            
            analysis = await ai_reasoning.analyze_message(
                message=analysis_prompt,
                context={
                    "conversation_history": conversation_context.get("messages", []),
                    "customer_data": state.get("customer_data", {}),
                    "analysis_type": "contact_field_extraction"
                },
                response_format=ResponseFormat.DETAILED
            )
            
            # Extract structured field data from AI response
            extracted_fields = {}
            
            # Parse AI analysis for field updates
            entities = analysis.entities or {}
            
            # Look for address components in entities
            if hasattr(entities, 'addresses') and entities.addresses:
                address = entities.addresses[0] if isinstance(entities.addresses, list) else entities.addresses
                if address:
                    if hasattr(address, 'street'): extracted_fields["address1"] = address.street
                    if hasattr(address, 'city'): extracted_fields["city"] = address.city  
                    if hasattr(address, 'state'): extracted_fields["state"] = address.state
                    if hasattr(address, 'postalCode'): extracted_fields["postalCode"] = address.postalCode
            
            # Look for other contact fields in entities
            if hasattr(entities, 'phoneNumbers') and entities.phoneNumbers:
                extracted_fields["phone"] = entities.phoneNumbers[0] if isinstance(entities.phoneNumbers, list) else entities.phoneNumbers
                
            if hasattr(entities, 'emails') and entities.emails:
                extracted_fields["email"] = entities.emails[0] if isinstance(entities.emails, list) else entities.emails
                
            if hasattr(entities, 'names') and entities.names:
                name = entities.names[0] if isinstance(entities.names, list) else entities.names
                if hasattr(name, 'first'): extracted_fields["firstName"] = name.first
                if hasattr(name, 'last'): extracted_fields["lastName"] = name.last
            
            # Fallback: Parse address from message text using regex patterns
            if not extracted_fields:
                extracted_fields = self._parse_address_fallback(message)
            
            return {
                "has_update_request": analysis.intent.primary_intent.value in ["contact_info_update", "address_update"] or bool(extracted_fields),
                "extracted_fields": extracted_fields,
                "analysis_confidence": analysis.intent.confidence,
                "ai_reasoning": analysis.intent.reasoning
            }
            
        except Exception as e:
            logger.error(f"AI field analysis failed: {e}")
            # Fallback to simple parsing
            return {
                "has_update_request": any(keyword in message.lower() for keyword in ["update", "change", "new address"]),
                "extracted_fields": self._parse_address_fallback(message),
                "analysis_confidence": 0.5,
                "ai_reasoning": f"Fallback parsing due to AI error: {e}"
            }
    
    def _parse_address_fallback(self, message: str) -> Dict[str, Any]:
        """Fallback address parsing using regex patterns"""
        import re
        
        extracted = {}
        
        # Address pattern: number + street name + optional unit
        address_pattern = r'(\d+(?:\s+\w+)*\s+(?:street|st|avenue|ave|drive|dr|road|rd|lane|ln|way|boulevard|blvd|circle|cir|court|ct|place|pl)(?:\s+(?:apt|unit|suite|ste)\.?\s*\w+)?)'
        address_match = re.search(address_pattern, message, re.IGNORECASE)
        if address_match:
            extracted["address1"] = address_match.group(1).strip()
        
        # City, State ZIP pattern
        city_state_zip = r'([a-zA-Z\s]+),\s*([a-zA-Z]{2})\s+(\d{5}(?:-\d{4})?)'
        csz_match = re.search(city_state_zip, message)
        if csz_match:
            extracted["city"] = csz_match.group(1).strip()
            extracted["state"] = csz_match.group(2).upper()
            extracted["postalCode"] = csz_match.group(3)
        
        # Phone pattern
        phone_pattern = r'(\+?1?[-.\s]?)?(\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})'
        phone_match = re.search(phone_pattern, message)
        if phone_match:
            extracted["phone"] = phone_match.group(0).strip()
        
        # Email pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, message)
        if email_match:
            extracted["email"] = email_match.group(0)
        
        return extracted
    
    async def _validate_extracted_fields(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and normalize extracted field values"""
        validated = {}
        
        for field, value in fields.items():
            if not value:
                continue
                
            # Clean and validate based on field type
            if field in ["address1", "city"]:
                # Address fields - basic cleaning
                clean_value = str(value).strip()
                if len(clean_value) > 2:
                    validated[field] = clean_value
                    
            elif field == "state":
                # State - normalize to 2-letter code
                state_value = str(value).strip().upper()
                if len(state_value) == 2 and state_value.isalpha():
                    validated[field] = state_value
                elif len(state_value) > 2:
                    # Could implement state name to abbreviation mapping
                    validated[field] = state_value[:2]
                    
            elif field in ["postalCode", "zip", "zipCode"]:
                # ZIP code validation
                import re
                zip_clean = re.sub(r'[^\d-]', '', str(value))
                if re.match(r'^\d{5}(-\d{4})?$', zip_clean):
                    validated["postalCode"] = zip_clean
                    
            elif field == "phone":
                # Phone number cleaning and validation
                import re
                phone_clean = re.sub(r'[^\d+]', '', str(value))
                if len(phone_clean) >= 10:
                    validated[field] = phone_clean
                    
            elif field == "email":
                # Email validation
                import re
                email_value = str(value).strip().lower()
                if re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email_value):
                    validated[field] = email_value
                    
            elif field in ["firstName", "lastName"]:
                # Name fields - basic cleaning
                name_value = str(value).strip().title()
                if len(name_value) > 1:
                    validated[field] = name_value
        
        logger.info(f"Field validation: {len(fields)} input fields -> {len(validated)} validated fields")
        return validated
    
    async def _execute_contact_update(self, customer_id: str, fields: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute contact update through Fast Function Handler"""
        try:
            # Get customer phone for lookup
            customer_data = state.get("customer_data", {})
            phone = customer_data.get("phone") or state.get("phone_number")
            
            if not phone:
                return {"success": False, "error": "Customer phone number not found"}
            
            # Use Fast Function Handler for the update
            from ..services.vapi.fast_function_handlers import FastFunctionHandlers
            handler = FastFunctionHandlers()
            
            # Map our validated fields to handler format
            handler_params = {"phone": phone}
            handler_params.update(fields)
            
            # Convert our field names to handler expected names
            field_name_mapping = {
                "address1": "address",
                "postalCode": "zip_code",
                "firstName": "first_name", 
                "lastName": "last_name"
            }
            
            for our_field, handler_field in field_name_mapping.items():
                if our_field in handler_params:
                    handler_params[handler_field] = handler_params.pop(our_field)
            
            logger.info(f"Executing contact update with params: {handler_params}")
            
            # Call the handler
            result = await handler.handle_update_contact_info_fast(handler_params, "contact-update")
            
            logger.info(f"Contact update result: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Contact update execution failed: {e}")
            return {"success": False, "error": f"Update failed: {str(e)}"}
    
    async def _generate_update_response(self, fields: Dict[str, Any], update_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate intelligent response about the contact update"""
        try:
            if update_result.get("success"):
                # Success response
                updated_items = []
                if "address" in fields or "address1" in fields:
                    address_parts = []
                    if fields.get("address1") or fields.get("address"):
                        address_parts.append(fields.get("address1") or fields.get("address"))
                    if fields.get("city"):
                        address_parts.append(fields.get("city"))
                    if fields.get("state"):
                        address_parts.append(fields.get("state"))
                    if fields.get("postalCode"):
                        address_parts.append(fields.get("postalCode"))
                    
                    if address_parts:
                        updated_items.append(f"address to {', '.join(address_parts)}")
                
                if fields.get("phone"):
                    updated_items.append(f"phone number to {fields['phone']}")
                if fields.get("email"):
                    updated_items.append(f"email to {fields['email']}")
                if fields.get("firstName") or fields.get("lastName"):
                    name_parts = [fields.get("firstName", ""), fields.get("lastName", "")]
                    updated_items.append(f"name to {' '.join(name_parts).strip()}")
                
                if updated_items:
                    message = f"✅ I've successfully updated your {', '.join(updated_items)}. Your contact information is now current in our system."
                else:
                    message = "✅ Your contact information has been updated successfully."
                    
                return {"content": message, "success": True}
            else:
                # Error response
                error_msg = update_result.get("error", "Unknown error occurred")
                return {
                    "content": f"❌ I wasn't able to update your contact information: {error_msg}. Please try again or contact us directly.",
                    "success": False
                }
        
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return {
                "content": "I processed your update request, but had trouble generating a response. Please verify your information was updated correctly.",
                "success": False
            }