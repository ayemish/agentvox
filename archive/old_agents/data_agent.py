"""
Data Agent - Handles customer data retrieval, management, and enrichment.
"""
import logging
import time
from typing import Any, Dict, List, Optional
from uuid import UUID

from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent
from ..database.client_mvp import get_mvp_database
from ..database.models_mvp import CustomerCreate, CustomerUpdate

logger = logging.getLogger(__name__)


class DataAgent(BaseAgent):
    """Agent responsible for customer data management and enrichment"""
    
    def __init__(self):
        super().__init__("data_agent")
    
    def get_system_prompt(self) -> str:
        return """You are a Data Agent managing customer information and data operations.

Your responsibilities:
1. Retrieve and manage customer data from multiple sources
2. Enrich customer profiles with interaction history
3. Validate and clean customer data
4. Handle data privacy and compliance requirements
5. Coordinate data updates across systems

Data sources you work with:
- Internal customer database (Supabase)
- GoHighLevel CRM system
- Interaction history and conversation logs
- External data enrichment services
- Voice and communication analytics

Key operations:
- Customer lookup and profile retrieval
- Data validation and normalization
- Profile enrichment and updates
- Privacy compliance (GDPR, CCPA)
- Data quality monitoring

Always ensure:
1. Data accuracy and consistency
2. Privacy compliance and consent
3. Efficient data retrieval and caching
4. Proper data validation and cleaning
5. Audit trails for data changes"""
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process customer data requirements"""
        start_time = time.time()
        
        try:
            logger.info(f"Data agent processing for customer {state['customer_id']}")
            
            # Get or create customer record
            customer_data = await self._get_or_create_customer(state)
            self._add_action(state, "customer_data_retrieved", {
                "customer_id": customer_data.get("id"),
                "is_new": customer_data.get("is_new_customer", False)
            })
            
            # Enrich customer data with additional information
            enriched_data = await self._enrich_customer_data(customer_data, state)
            
            # Update customer record with latest interaction
            updated_data = await self._update_customer_interaction(enriched_data, state)
            
            # Get customer interaction history
            interaction_history = await self._get_interaction_history(state["customer_id"])
            
            # Perform data analysis
            data_insights = await self._analyze_customer_data(updated_data, interaction_history, state)
            
            # Update state with customer data
            updates = {
                "customer_data": {
                    **updated_data,
                    "interaction_history": interaction_history,
                    "data_insights": data_insights,
                    "last_updated": time.time()
                },
                "conversation_context": {
                    **state.get("conversation_context", {}),
                    "customer_known": True,
                    "customer_tier": data_insights.get("customer_tier"),
                    "interaction_count": len(interaction_history)
                }
            }
            
            # Determine next agent based on data insights
            if data_insights.get("requires_ghl_sync"):
                updates["next_agent"] = "crm_integration"
            elif data_insights.get("high_value_customer"):
                updates["next_agent"] = "customer_journey"
            elif state.get("intent") == "appointment":
                updates["next_agent"] = "appointment"
            else:
                updates["next_agent"] = "communication"
            
            # Record metrics
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_metric("processing_time_ms", processing_time, {
                "customer_tier": data_insights.get("customer_tier"),
                "is_new_customer": updated_data.get("is_new_customer", False)
            })
            await self._record_interaction(
                state=state,
                request_data={
                    "customer_id": state["customer_id"],
                    "phone_number": state.get("phone_number")
                },
                response_data={
                    "customer_found": bool(customer_data),
                    "data_enriched": True,
                    "insights": data_insights
                },
                processing_time_ms=processing_time,
                success=True
            )
            
            logger.info(f"Data processing completed for customer {state['customer_id']}")
            return self._update_state(state, updates)
            
        except Exception as e:
            logger.error(f"Data agent error for customer {state['customer_id']}: {e}")
            self._add_error(state, f"Data processing failed: {str(e)}")
            
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_interaction(
                state=state,
                request_data={"customer_id": state["customer_id"]},
                response_data={"error": str(e)},
                processing_time_ms=processing_time,
                success=False,
                error_message=str(e)
            )
            
            # Continue with minimal customer data
            return self._update_state(state, {
                "customer_data": {
                    "id": state["customer_id"],
                    "phone": state.get("phone_number", ""),
                    "data_error": str(e)
                },
                "next_agent": "communication"
            })
    
    async def _get_or_create_customer(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Get existing customer or create new record"""
        
        phone_number = state.get("phone_number", "")
        customer_id = state.get("customer_id")
        
        db = await get_mvp_database()
        
        # Try to find existing customer by phone number
        if phone_number:
            customer = await db.get_customer_by_phone(phone_number)
            if customer:
                logger.info(f"Found existing customer: {customer.id}")
                return {
                    **customer.model_dump(),
                    "is_new_customer": False
                }
        
        # Try to find by customer_id if provided
        if customer_id:
            try:
                customer_uuid = UUID(customer_id)
                customer = await db.get_customer(customer_uuid)
                if customer:
                    logger.info(f"Found customer by ID: {customer.id}")
                    return {
                        **customer.model_dump(),
                        "is_new_customer": False
                    }
            except (ValueError, TypeError):
                logger.warning(f"Invalid customer ID format: {customer_id}")
        
        # Create new customer
        logger.info(f"Creating new customer for phone: {phone_number}")
        return await self._create_new_customer(state)
    
    async def _create_new_customer(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Create new customer record"""
        
        phone_number = state.get("phone_number", "")
        
        # Extract any customer information from the conversation
        customer_info = self._extract_customer_info(state)
        
        customer_data = CustomerCreate(
            phone=phone_number,
            first_name=customer_info.get("first_name"),
            last_name=customer_info.get("last_name"),
            email=customer_info.get("email"),
            lifecycle_stage="lead",  # New customers start as leads
            priority_level=state.get("priority_level", 3)
        )
        
        db = await get_mvp_database()
        new_customer = await db.create_customer(customer_data)
        
        logger.info(f"Created new customer: {new_customer.id}")
        return {
            **new_customer.dict(),
            "is_new_customer": True
        }
    
    def _extract_customer_info(self, state: Dict[str, Any]) -> Dict[str, Optional[str]]:
        """Extract customer information from conversation"""
        
        message = state.get("current_message", "").lower()
        entities = state.get("entities", {})
        
        info = {
            "first_name": None,
            "last_name": None,
            "email": None
        }
        
        # Extract from entities if available
        if entities.get("emails"):
            info["email"] = entities["emails"][0]
        
        # Simple name extraction (would be enhanced with NER)
        if "my name is" in message:
            name_part = message.split("my name is")[-1].strip()
            name_words = name_part.split()[:2]  # Take first 2 words as name
            if len(name_words) >= 1:
                info["first_name"] = name_words[0].title()
            if len(name_words) >= 2:
                info["last_name"] = name_words[1].title()
        
        return info
    
    async def _enrich_customer_data(self, customer_data: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich customer data with additional information"""
        
        enriched_data = customer_data.copy()
        
        # Add real-time insights
        enriched_data["current_channel"] = state.get("channel")
        enriched_data["current_intent"] = state.get("intent")
        enriched_data["current_sentiment"] = state.get("sentiment")
        
        # Calculate customer metrics
        interaction_count = len(customer_data.get("interaction_history", []))
        enriched_data["total_interactions"] = interaction_count
        
        # Determine customer tier based on interaction history and data
        customer_tier = self._calculate_customer_tier(customer_data, interaction_count)
        enriched_data["customer_tier"] = customer_tier
        
        # Add time-based insights
        created_at = customer_data.get("created_at")
        if created_at:
            if isinstance(created_at, str):
                # Parse datetime string if needed
                pass
            days_since_creation = (time.time() - time.mktime(created_at.timetuple())) / 86400 if hasattr(created_at, 'timetuple') else 0
            enriched_data["days_as_customer"] = int(days_since_creation)
            enriched_data["is_recent_customer"] = days_since_creation < 30
        
        # Add communication preferences
        enriched_data["communication_preferences"] = self._infer_communication_preferences(
            customer_data, 
            state
        )
        
        return enriched_data
    
    def _calculate_customer_tier(self, customer_data: Dict[str, Any], interaction_count: int) -> str:
        """Calculate customer tier based on various factors"""
        
        lifecycle_stage = customer_data.get("lifecycle_stage", "lead")
        priority_level = customer_data.get("priority_level", 3)
        
        # High-value indicators
        if lifecycle_stage == "customer" and interaction_count > 10:
            return "premium"
        elif lifecycle_stage == "customer" and interaction_count > 5:
            return "standard"
        elif priority_level >= 4:
            return "priority"
        elif lifecycle_stage == "qualified":
            return "prospect"
        else:
            return "basic"
    
    def _infer_communication_preferences(
        self, 
        customer_data: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Infer customer communication preferences"""
        
        preferences = {
            "preferred_channel": state.get("channel", "voice"),
            "response_time_expectation": "standard",  # immediate, fast, standard, flexible
            "communication_style": "professional",   # casual, professional, formal
            "contact_frequency": "normal"            # minimal, normal, frequent
        }
        
        # Adjust based on current interaction
        intent = state.get("intent", "")
        if intent == "emergency":
            preferences["response_time_expectation"] = "immediate"
        elif intent == "appointment":
            preferences["contact_frequency"] = "frequent"  # More touchpoints for appointments
        
        # Adjust based on customer tier
        tier = customer_data.get("customer_tier", "basic")
        if tier in ["premium", "priority"]:
            preferences["response_time_expectation"] = "fast"
            preferences["communication_style"] = "professional"
        
        return preferences
    
    async def _update_customer_interaction(
        self, 
        customer_data: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update customer record with current interaction details"""
        
        customer_id = customer_data.get("id")
        if not customer_id:
            return customer_data
        
        try:
            # Prepare update data
            update_data = CustomerUpdate(
                lifecycle_stage=state.get("journey_stage") or customer_data.get("lifecycle_stage"),
                priority_level=max(
                    state.get("priority_level", 3),
                    customer_data.get("priority_level", 3)
                )
            )
            
            # Update in database
            db = await get_mvp_database()
            updated_customer = await db.update_customer(UUID(str(customer_id)), update_data)
            
            if updated_customer:
                return {
                    **updated_customer.model_dump(),
                    **customer_data  # Preserve enriched data
                }
            
        except Exception as e:
            logger.error(f"Failed to update customer interaction: {e}")
        
        return customer_data
    
    async def _get_interaction_history(self, customer_id: str) -> List[Dict[str, Any]]:
        """Get customer interaction history"""
        
        try:
            db = await get_mvp_database()
            interactions = await db.get_customer_interactions(
                UUID(customer_id), 
                limit=20  # Get recent interactions
            )
            
            return [interaction.model_dump() for interaction in interactions]
            
        except Exception as e:
            logger.error(f"Failed to get interaction history: {e}")
            return []
    
    async def _analyze_customer_data(
        self,
        customer_data: Dict[str, Any],
        interaction_history: List[Dict[str, Any]],
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze customer data to generate insights"""
        
        insights = {
            "customer_tier": customer_data.get("customer_tier", "basic"),
            "engagement_level": "medium",
            "churn_risk": "low",
            "upsell_opportunity": False,
            "requires_ghl_sync": False,
            "high_value_customer": False
        }
        
        interaction_count = len(interaction_history)
        
        # Analyze engagement level
        if interaction_count > 15:
            insights["engagement_level"] = "high"
        elif interaction_count < 3:
            insights["engagement_level"] = "low"
        
        # Analyze churn risk
        if interaction_history:
            recent_interactions = [i for i in interaction_history if i.get("created_at")]
            if recent_interactions:
                # Check for negative sentiment in recent interactions
                negative_count = sum(1 for i in recent_interactions[-5:] 
                                   if i.get("response_data", {}).get("sentiment") == "negative")
                if negative_count >= 2:
                    insights["churn_risk"] = "medium"
                if negative_count >= 3:
                    insights["churn_risk"] = "high"
        
        # Determine if high-value customer
        tier = customer_data.get("customer_tier", "basic")
        if tier in ["premium", "priority"] or customer_data.get("priority_level", 3) >= 4:
            insights["high_value_customer"] = True
        
        # Check if GHL sync needed
        if not customer_data.get("ghl_contact_id") or customer_data.get("is_new_customer"):
            insights["requires_ghl_sync"] = True
        
        # Upsell opportunity analysis
        if (tier == "standard" and 
            insights["engagement_level"] == "high" and 
            state.get("intent") in ["information_request", "appointment"]):
            insights["upsell_opportunity"] = True
        
        # LLM-based analysis for complex patterns
        if interaction_count > 5:
            llm_insights = await self._llm_analyze_customer_patterns(
                customer_data, 
                interaction_history, 
                state
            )
            insights.update(llm_insights)
        
        return insights
    
    async def _llm_analyze_customer_patterns(
        self,
        customer_data: Dict[str, Any],
        interaction_history: List[Dict[str, Any]],
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use LLM to analyze complex customer patterns"""
        
        try:
            # Prepare interaction summary for LLM
            recent_intents = [
                i.get("request_data", {}).get("intent", "unknown") 
                for i in interaction_history[-10:]
            ]
            
            analysis_prompt = f"""
            Analyze this customer's interaction patterns:
            
            Customer tier: {customer_data.get('customer_tier')}
            Total interactions: {len(interaction_history)}
            Recent intents: {recent_intents}
            Current intent: {state.get('intent')}
            Current sentiment: {state.get('sentiment')}
            Days as customer: {customer_data.get('days_as_customer', 'unknown')}
            
            Provide insights on:
            1. Customer satisfaction level (high/medium/low)
            2. Likelihood to recommend (high/medium/low) 
            3. Next best action for this customer
            4. Any patterns or concerns you notice
            
            Be concise and actionable.
            """
            
            messages = [HumanMessage(content=analysis_prompt)]
            response = await self._call_llm(messages, temperature=0.3)
            
            return {
                "llm_analysis": response,
                "analysis_timestamp": time.time(),
                "pattern_analysis_available": True
            }
            
        except Exception as e:
            logger.error(f"LLM customer analysis failed: {e}")
            return {
                "llm_analysis_error": str(e),
                "pattern_analysis_available": False
            }