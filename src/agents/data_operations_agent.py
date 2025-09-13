"""
Agent 4: Data Operations Agent
Handles all data updates and validation with multilingual support
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from ...core.multilingual_state import (
    MultilingualAgentState, CustomerProfile, CRMSystem, Industry, 
    SupportedLanguage, CRMOperation, IntentType
)

logger = logging.getLogger(__name__)


class DataOperationsAgent:
    """
    📊 Agent 4: Data Operations & Validation
    
    Responsibilities:
    1. Handle contact information updates
    2. Validate data across all systems
    3. Sync customer data between CRMs
    4. Process preference updates (language, communication)
    5. Handle address, phone, email updates
    6. Maintain data integrity across systems
    """
    
    async def __call__(self, state: MultilingualAgentState) -> MultilingualAgentState:
        """Process data operations with validation and multilingual support"""
        try:
            logger.info(f"📊 Data Operations processing for customer {state['customer_id']}")
            
            customer_profile = state["customer_profile"]
            intent_analysis = state["intent_analysis"]
            current_message = state["current_message"]
            
            if not customer_profile or not intent_analysis:
                state["errors"].append("Missing customer profile or intent analysis")
                state["next_agent"] = "response_generation"
                return state
            
            # Extract data updates using AI
            data_updates = await self._extract_data_updates(
                current_message.content,
                customer_profile.preferred_language,
                customer_profile.industry
            )
            
            # Check if this was a data update request but no data was provided
            if not data_updates and intent_analysis.primary_intent in [
                IntentType.CONTACT_INFO_UPDATE,
                IntentType.APPOINTMENT_CHANGE,
                IntentType.APPOINTMENT_RESCHEDULE
            ]:
                # Set flag for clarification needed
                state["requires_clarification"] = {
                    "type": intent_analysis.primary_intent.value,
                    "missing_info": self._determine_missing_info(intent_analysis.primary_intent, current_message.content),
                    "confidence": intent_analysis.confidence
                }
                state["next_agent"] = "response_generation"
                return state
            
            if not data_updates:
                state["next_agent"] = "response_generation"
                return state
            
            # Process different types of updates
            crm_operations = []
            
            if data_updates.get("contact_info"):
                contact_ops = await self._handle_contact_updates(
                    data_updates["contact_info"], 
                    customer_profile
                )
                crm_operations.extend(contact_ops)
            
            if data_updates.get("preferences"):
                pref_ops = await self._handle_preference_updates(
                    data_updates["preferences"],
                    customer_profile
                )
                crm_operations.extend(pref_ops)
            
            if data_updates.get("address_info"):
                address_ops = await self._handle_address_updates(
                    data_updates["address_info"],
                    customer_profile
                )
                crm_operations.extend(address_ops)
            
            # Update state with operations
            state["contact_updates"] = data_updates
            state["crm_operations"].extend(crm_operations)
            
            # Generate confirmation message
            if crm_operations:
                confirmation = await self._generate_update_confirmation(
                    data_updates,
                    customer_profile.preferred_language,
                    len([op for op in crm_operations if op.success])
                )
                state["responses_to_send"].append(confirmation)
            
            state["next_agent"] = "integration_orchestrator"
            
            logger.info(f"✅ Data operations completed: {len(crm_operations)} operations")
            return state
            
        except Exception as e:
            logger.error(f"❌ Data Operations failed: {e}")
            state["errors"].append(f"Data operations failed: {str(e)}")
            state["next_agent"] = "response_generation"
            return state
    
    async def _extract_data_updates(self, 
                                  message: str, 
                                  language: SupportedLanguage,
                                  industry: Industry) -> Dict[str, Any]:
        """Extract data updates using structured AI"""
        
        from langchain_core.messages import HumanMessage, SystemMessage
        from ...core.llm_factory import get_llm_for_agent
        
        llm = get_llm_for_agent("data_operations", temperature=0.1)
        
        system_prompt = f"""You are an AI data intelligence specialist for the {industry.value} industry.

Language: {language.value}

IMPORTANT: Use AI reasoning to understand what the customer wants to update, not just pattern matching.

Analyze the customer message for contact information updates. Consider:

1. **Intent Understanding**: What is the customer actually trying to update?
   - "Update my address to 123 Main St" → address1: "123 Main St"
   - "My new zip is 12345" → postal_code: "12345" 
   - "Change my email to john@example.com" → email: "john@example.com"

2. **Address Intelligence**: 
   - Understand complete addresses vs. partial updates
   - Recognize street addresses, apartment numbers, cities, states, zip codes
   - Don't mix up address components (zip codes are NOT addresses)

3. **Context Awareness**:
   - If they say "my new address is X", extract the FULL address
   - If they say "change my zip to Y", only update postal_code
   - If they provide multiple pieces, extract each appropriately

4. **Cultural Considerations**:
   - Different address formats (US, international)
   - Name variations and preferences
   - Language-specific communication styles

Use your AI intelligence to correctly identify what they want to change and extract it to the right field."""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"""Customer message: "{message}"

Use your AI intelligence to understand what the customer wants to update. 

Key questions to consider:
- What specific information are they providing?
- Which contact field does this information belong to?
- Are they updating one field or multiple fields?
- Is this a complete replacement or partial update?

Extract the updates to the appropriate structured fields.""")
        ]
        
        try:
            from pydantic import BaseModel
            from typing import Optional, Dict
            
            class ContactInfoUpdate(BaseModel):
                phone: Optional[str] = None
                email: Optional[str] = None
                first_name: Optional[str] = None
                last_name: Optional[str] = None
                
            class AddressUpdate(BaseModel):
                address1: Optional[str] = None
                address2: Optional[str] = None
                city: Optional[str] = None
                state: Optional[str] = None
                postal_code: Optional[str] = None
                country: Optional[str] = None
                
            class PreferenceUpdate(BaseModel):
                preferred_language: Optional[str] = None
                communication_method: Optional[str] = None
                best_contact_time: Optional[str] = None
                
            class DataExtraction(BaseModel):
                contact_info: Optional[ContactInfoUpdate] = None
                address_info: Optional[AddressUpdate] = None
                preferences: Optional[PreferenceUpdate] = None
                confidence: float
                extraction_notes: Optional[str] = None
                
            structured_llm = llm.with_structured_output(DataExtraction)
            result = await structured_llm.ainvoke(messages)
            
            # Convert to dict and filter out None values
            extracted = {}
            
            if result.contact_info:
                contact_dict = {k: v for k, v in result.contact_info.model_dump().items() if v is not None}
                if contact_dict:
                    extracted["contact_info"] = contact_dict
            
            if result.address_info:
                address_dict = {k: v for k, v in result.address_info.model_dump().items() if v is not None}
                if address_dict:
                    extracted["address_info"] = address_dict
                    
            if result.preferences:
                pref_dict = {k: v for k, v in result.preferences.model_dump().items() if v is not None}
                if pref_dict:
                    extracted["preferences"] = pref_dict
            
            extracted["confidence"] = result.confidence
            extracted["notes"] = result.extraction_notes
            
            return extracted
            
        except Exception as e:
            logger.error(f"Data extraction failed: {e}")
            return {}
    
    def _determine_missing_info(self, intent: IntentType, message: str) -> str:
        """Determine what information is missing based on intent and message"""
        
        missing_info_map = {
            IntentType.CONTACT_INFO_UPDATE: {
                "keywords": ["address", "phone", "email", "number", "contact"],
                "default": "contact information",
                "specific": {
                    "address": "new address",
                    "phone": "new phone number", 
                    "email": "new email address",
                    "number": "new phone number"
                }
            },
            IntentType.APPOINTMENT_CHANGE: {
                "keywords": ["date", "time", "reschedule", "move"],
                "default": "new appointment date and time",
                "specific": {
                    "date": "new date",
                    "time": "new time",
                    "reschedule": "new date and time"
                }
            }
        }
        
        info_config = missing_info_map.get(intent, {"default": "required information"})
        message_lower = message.lower()
        
        # Check for specific keywords to determine what they want to update
        for keyword, missing in info_config.get("specific", {}).items():
            if keyword in message_lower:
                return missing
        
        return info_config.get("default", "required information")
    
    async def _handle_contact_updates(self, 
                                    contact_info: Dict[str, Any], 
                                    customer_profile: CustomerProfile) -> List[CRMOperation]:
        """Handle contact information updates"""
        
        operations = []
        
        # Update primary CRM (usually GHL)
        if customer_profile.primary_crm == CRMSystem.GOHIGHLEVEL:
            ghl_contact_id = customer_profile.crm_contact_ids.get(CRMSystem.GOHIGHLEVEL)
            if ghl_contact_id:
                
                # Map fields correctly for GHL
                ghl_updates = {}
                if contact_info.get("first_name"):
                    ghl_updates["firstName"] = contact_info["first_name"]
                if contact_info.get("last_name"):
                    ghl_updates["lastName"] = contact_info["last_name"]
                if contact_info.get("email"):
                    ghl_updates["email"] = contact_info["email"]
                if contact_info.get("phone"):
                    ghl_updates["phone"] = contact_info["phone"]
                
                operations.append(CRMOperation(
                    crm_system=CRMSystem.GOHIGHLEVEL,
                    operation_type="update_contact",
                    data={
                        "contact_id": ghl_contact_id,
                        "updates": ghl_updates
                    },
                    language_context=customer_profile.preferred_language,
                    success=True  # Will be updated by Integration Orchestrator
                ))
        
        # Update other CRMs if customer exists in multiple systems
        if customer_profile.industry in [Industry.MEDICAL_SPAS, Industry.BEAUTY_SALONS]:
            # Boulevard updates (future implementation)
            operations.append(CRMOperation(
                crm_system=CRMSystem.BOULEVARD,
                operation_type="update_contact", 
                data=contact_info,
                language_context=customer_profile.preferred_language,
                success=False  # Not implemented yet
            ))
        
        return operations
    
    async def _handle_address_updates(self,
                                    address_info: Dict[str, Any],
                                    customer_profile: CustomerProfile) -> List[CRMOperation]:
        """Handle address updates with proper field mapping"""
        
        operations = []
        
        if customer_profile.primary_crm == CRMSystem.GOHIGHLEVEL:
            ghl_contact_id = customer_profile.crm_contact_ids.get(CRMSystem.GOHIGHLEVEL)
            if ghl_contact_id:
                
                # Map address fields correctly for GHL API
                ghl_address_updates = {}
                
                # GHL uses specific field names
                if address_info.get("address1"):
                    ghl_address_updates["address1"] = address_info["address1"]
                if address_info.get("city"):
                    ghl_address_updates["city"] = address_info["city"]  
                if address_info.get("state"):
                    ghl_address_updates["state"] = address_info["state"]
                if address_info.get("postal_code"):
                    ghl_address_updates["postalCode"] = address_info["postal_code"]  # Note: GHL uses camelCase
                if address_info.get("country"):
                    ghl_address_updates["country"] = address_info["country"]
                
                operations.append(CRMOperation(
                    crm_system=CRMSystem.GOHIGHLEVEL,
                    operation_type="update_contact",
                    data={
                        "contact_id": ghl_contact_id,
                        "updates": ghl_address_updates
                    },
                    language_context=customer_profile.preferred_language,
                    success=True
                ))
        
        return operations
    
    async def _handle_preference_updates(self,
                                       preferences: Dict[str, Any],
                                       customer_profile: CustomerProfile) -> List[CRMOperation]:
        """Handle preference updates"""
        
        operations = []
        
        # Update language preference in CRM custom fields
        if preferences.get("preferred_language"):
            
            custom_fields = {
                "preferred_language": preferences["preferred_language"],
                "last_language_update": datetime.now().isoformat()
            }
            
            if preferences.get("communication_method"):
                custom_fields["preferred_contact_method"] = preferences["communication_method"]
            
            operations.append(CRMOperation(
                crm_system=customer_profile.primary_crm,
                operation_type="update_custom_fields",
                data={
                    "contact_id": customer_profile.crm_contact_ids.get(customer_profile.primary_crm),
                    "custom_fields": custom_fields
                },
                language_context=customer_profile.preferred_language,
                success=True
            ))
        
        return operations
    
    async def _generate_update_confirmation(self,
                                          data_updates: Dict[str, Any],
                                          language: SupportedLanguage,
                                          successful_ops: int) -> Dict[str, Any]:
        """Generate multilingual update confirmation"""
        
        # Multilingual confirmation templates
        confirmations = {
            SupportedLanguage.ENGLISH: "✅ Updated {count} field(s) successfully: {fields}",
            SupportedLanguage.SPANISH: "✅ Se actualizaron {count} campo(s) exitosamente: {fields}",
            SupportedLanguage.RUSSIAN: "✅ Успешно обновлено {count} поле(й): {fields}",
            SupportedLanguage.CHINESE: "✅ 成功更新了 {count} 个字段：{fields}",
            SupportedLanguage.FRENCH: "✅ {count} champ(s) mis à jour avec succès: {fields}",
            # Add more languages as needed...
        }
        
        # Collect updated field names
        updated_fields = []
        if data_updates.get("contact_info"):
            updated_fields.extend(data_updates["contact_info"].keys())
        if data_updates.get("address_info"):
            updated_fields.extend(data_updates["address_info"].keys())
        if data_updates.get("preferences"):
            updated_fields.extend(data_updates["preferences"].keys())
        
        template = confirmations.get(language, confirmations[SupportedLanguage.ENGLISH])
        
        from ...core.multilingual_state import MultilingualResponse, Channel
        
        return MultilingualResponse(
            primary_language=language,
            content=template.format(
                count=successful_ops,
                fields=", ".join(updated_fields[:3])  # Show first 3 fields
            ),
            channel=Channel.SMS,  # Default to SMS for confirmations
            culturally_adapted=True
        )