"""
Agent 2: Customer Intelligence Agent
Enriches customer data from multiple CRMs and manages customer profiles
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from ...core.multilingual_state import (
    MultilingualAgentState, CustomerProfile, CRMSystem, Industry, 
    SupportedLanguage, IndustryServiceCatalog
)

logger = logging.getLogger(__name__)


class CustomerIntelligenceAgent:
    """
    👤 Agent 2: Customer Intelligence & Multi-CRM Integration
    
    Responsibilities:
    1. Enrich customer data from all CRM systems (GHL, Boulevard, ServiceTitan)
    2. Maintain unified customer profile across systems
    3. Load service history and preferences
    4. Determine industry-specific context
    5. Load payment/billing information
    6. Manage customer language preferences
    """
    
    async def __call__(self, state: MultilingualAgentState) -> MultilingualAgentState:
        """Enrich customer intelligence from all available sources"""
        try:
            logger.info(f"👤 Customer Intelligence processing for {state['customer_id']}")
            
            customer_id = state["customer_id"]
            detected_language = state.get("language_detection", {})
            
            # Step 1: Load customer from primary database
            customer_profile = await self._load_unified_customer_profile(customer_id)
            
            # Step 2: Enrich from CRM systems
            if customer_profile:
                await self._enrich_from_crm_systems(customer_profile)
            else:
                # Create new customer profile
                customer_profile = await self._create_customer_profile(
                    customer_id, 
                    detected_language.get("detected_language", SupportedLanguage.ENGLISH)
                )
            
            # Step 3: Load industry service catalog
            industry_catalog = await self._load_industry_catalog(customer_profile.industry)
            
            # Step 4: Load conversation history
            conversation_history = await self._load_conversation_history(
                customer_profile.id,
                state["channel"]
            )
            
            # Step 5: Update state
            state["customer_profile"] = customer_profile
            state["industry_catalog"] = industry_catalog
            state["conversation_history"] = conversation_history
            
            # Step 6: Determine next agent based on intent
            intent_analysis = state.get("intent_analysis")
            if intent_analysis:
                if intent_analysis.primary_intent.value == "appointment_booking":
                    state["next_agent"] = "appointment_intelligence"
                elif intent_analysis.primary_intent.value == "contact_info_update":
                    state["next_agent"] = "data_operations"
                elif intent_analysis.primary_intent.value in ["payment_inquiry", "gift_card_balance"]:
                    state["next_agent"] = "payment_intelligence"
                else:
                    state["next_agent"] = "response_generation"
            else:
                state["next_agent"] = "response_generation"
            
            logger.info(f"✅ Customer enriched: {customer_profile.get_display_name()} ({customer_profile.preferred_language})")
            return state
            
        except Exception as e:
            logger.error(f"❌ Customer Intelligence failed: {e}")
            state["errors"].append(f"Customer enrichment failed: {str(e)}")
            state["next_agent"] = "response_generation"
            return state
    
    async def _load_unified_customer_profile(self, customer_id: str) -> Optional[CustomerProfile]:
        """Load customer from unified Supabase database"""
        try:
            from ...database.client_mvp import get_mvp_database
            db = await get_mvp_database()
            
            # Try to find by GHL contact ID first
            customer_record = await db.get_customer_by_phone("plumbing", customer_id.replace("+1", ""))
            
            if customer_record:
                return CustomerProfile(
                    id=str(customer_record.id),
                    phone=customer_record.phone,
                    email=customer_record.email,
                    first_name=customer_record.first_name,
                    last_name=customer_record.last_name,
                    preferred_language=SupportedLanguage(customer_record.metadata.get("preferred_language", "en")),
                    primary_crm=CRMSystem.GOHIGHLEVEL,
                    crm_contact_ids={
                        CRMSystem.GOHIGHLEVEL: customer_record.crm_contacts.get("ghl", "")
                    },
                    industry=Industry(customer_record.industry_key),
                    lifetime_value=customer_record.lifetime_value
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to load customer profile: {e}")
            return None
    
    async def _enrich_from_crm_systems(self, customer_profile: CustomerProfile):
        """Enrich customer data from all connected CRM systems"""
        
        # Enrich from GoHighLevel
        if CRMSystem.GOHIGHLEVEL in customer_profile.crm_contact_ids:
            await self._enrich_from_ghl(customer_profile)
        
        # Enrich from Boulevard (for medical spas, beauty salons)
        if customer_profile.industry in [Industry.MEDICAL_SPAS, Industry.BEAUTY_SALONS]:
            await self._enrich_from_boulevard(customer_profile)
        
        # Enrich from ServiceTitan (for home services)
        if customer_profile.industry in [Industry.PLUMBING, Industry.HVAC, Industry.ROOFING]:
            await self._enrich_from_servicetitan(customer_profile)
    
    async def _enrich_from_ghl(self, customer_profile: CustomerProfile):
        """Enrich from GoHighLevel CRM"""
        try:
            from ...integrations.ghl_integration import GHLIntegration
            from ...core.crm_config import get_crm_config
            
            ghl_config = get_crm_config("ghl", "tennessee_standard")
            ghl = GHLIntegration(ghl_config)
            await ghl.authenticate()
            
            ghl_contact_id = customer_profile.crm_contact_ids.get(CRMSystem.GOHIGHLEVEL)
            if ghl_contact_id:
                contact_data = await ghl.get_contact(ghl_contact_id)
                if contact_data:
                    # Update profile with GHL data
                    customer_profile.email = contact_data.get("email") or customer_profile.email
                    customer_profile.first_name = contact_data.get("firstName") or customer_profile.first_name
                    customer_profile.last_name = contact_data.get("lastName") or customer_profile.last_name
                    
                    # Extract address information
                    customer_profile.address1 = contact_data.get("address1")
                    customer_profile.city = contact_data.get("city")
                    customer_profile.state = contact_data.get("state")
                    customer_profile.postal_code = contact_data.get("postalCode")
                    
                    logger.info(f"✅ Enriched from GHL: {customer_profile.get_display_name()}")
            
        except Exception as e:
            logger.error(f"GHL enrichment failed: {e}")
    
    async def _enrich_from_boulevard(self, customer_profile: CustomerProfile):
        """Enrich from Boulevard CRM (future implementation)"""
        # TODO: Implement Boulevard API integration
        # Will include: treatment history, gift card balance, payment methods, provider preferences
        logger.info("🔄 Boulevard enrichment - not yet implemented")
        
        # Mock data structure for now
        customer_profile.gift_card_balance = 0.0
        customer_profile.service_history = []
    
    async def _enrich_from_servicetitan(self, customer_profile: CustomerProfile):
        """Enrich from ServiceTitan (future implementation)"""
        # TODO: Implement ServiceTitan API integration  
        # Will include: job history, technician preferences, equipment serviced, warranty info
        logger.info("🔄 ServiceTitan enrichment - not yet implemented")
    
    async def _create_customer_profile(self, customer_id: str, detected_language: SupportedLanguage) -> CustomerProfile:
        """Create new customer profile"""
        
        # Determine industry from customer ID or context (basic heuristic)
        industry = Industry.PLUMBING  # Default
        
        # Phone number as customer ID suggests it's a new contact
        return CustomerProfile(
            id=customer_id,
            phone=customer_id,
            preferred_language=detected_language,
            primary_crm=CRMSystem.GOHIGHLEVEL,
            industry=industry
        )
    
    async def _load_industry_catalog(self, industry: Industry) -> IndustryServiceCatalog:
        """Load industry-specific service catalog"""
        
        # Industry-specific service catalogs
        service_catalogs = {
            Industry.IMMIGRATION_LAW: {
                "services": [
                    {"id": "consultation", "name": "Immigration Consultation", "duration": 60, "price": 200},
                    {"id": "document_review", "name": "Document Review", "duration": 30, "price": 150},
                    {"id": "court_representation", "name": "Court Representation", "duration": 120, "price": 500},
                    {"id": "application_filing", "name": "Application Filing", "duration": 90, "price": 350}
                ],
                "pricing_tiers": {"basic": 200, "standard": 350, "premium": 500}
            },
            Industry.MEDICAL_SPAS: {
                "services": [
                    {"id": "botox", "name": "Botox Treatment", "duration": 30, "price": 300},
                    {"id": "facial", "name": "HydraFacial", "duration": 60, "price": 150},
                    {"id": "laser", "name": "Laser Hair Removal", "duration": 45, "price": 200},
                    {"id": "consultation", "name": "Aesthetic Consultation", "duration": 30, "price": 100}
                ],
                "gift_card_denominations": [50, 100, 200, 500, 1000]
            },
            Industry.PLUMBING: {
                "services": [
                    {"id": "emergency_repair", "name": "Emergency Repair", "duration": 60, "price": 150},
                    {"id": "inspection", "name": "Pipe Inspection", "duration": 45, "price": 100},
                    {"id": "water_heater", "name": "Water Heater Service", "duration": 90, "price": 200},
                    {"id": "maintenance", "name": "Routine Maintenance", "duration": 30, "price": 80}
                ]
            }
        }
        
        catalog_data = service_catalogs.get(industry, {"services": [], "pricing_tiers": {}})
        
        return IndustryServiceCatalog(
            industry=industry,
            services=catalog_data.get("services", []),
            pricing_tiers=catalog_data.get("pricing_tiers", {}),
            treatment_categories=catalog_data.get("treatment_categories"),
            gift_card_denominations=catalog_data.get("gift_card_denominations"),
            job_types=catalog_data.get("job_types")
        )
    
    async def _load_conversation_history(self, customer_id: str, channel: str) -> List[Dict[str, Any]]:
        """Load recent conversation history"""
        try:
            from ...database.client_mvp import get_mvp_database
            db = await get_mvp_database()
            
            conversations = await db.get_customer_conversations(
                customer_id=customer_id,
                channel=channel,
                limit=1
            )
            
            if conversations:
                messages = await db.get_conversation_messages(
                    conversation_id=conversations[0].id,
                    limit=10
                )
                
                return [
                    {
                        "content": msg.content,
                        "direction": msg.direction,
                        "timestamp": msg.created_at.isoformat(),
                        "sender_type": msg.sender_type
                    }
                    for msg in messages
                ]
            
            return []
            
        except Exception as e:
            logger.error(f"Failed to load conversation history: {e}")
            return []