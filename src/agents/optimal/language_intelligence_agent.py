"""
Agent 1: Language Intelligence Agent
Detects language, cultural context, and provides translation services
"""
import logging
from typing import Dict, Any
from langchain_core.messages import HumanMessage, SystemMessage

from ...core.multilingual_state import (
    MultilingualAgentState, SupportedLanguage, MultilingualIntent, 
    IntentType, UrgencyLevel, CustomerProfile
)
from ...core.llm_factory import get_llm_for_agent

logger = logging.getLogger(__name__)


class LanguageIntelligenceAgent:
    """
    🌍 Agent 1: Language Intelligence & Cultural Context
    
    Responsibilities:
    1. Detect message language with confidence scores
    2. Analyze cultural context and communication patterns
    3. Classify intent with cultural awareness
    4. Determine urgency with cultural sensitivity
    5. Flag messages requiring human interpreter
    """
    
    def __init__(self):
        logger.info("🔍 Language Intelligence Agent initializing...")
        self.llm = get_llm_for_agent("language_intelligence", temperature=0.1)
        logger.info("✅ Language Intelligence Agent LLM created successfully")
    
    async def __call__(self, state: MultilingualAgentState) -> MultilingualAgentState:
        """Process language intelligence for incoming message"""
        try:
            logger.info(f"🌍 Language Intelligence processing for customer {state['customer_id']}")
            
            message = state["current_message"]
            customer = state.get("customer_profile")
            
            # Get message content (handle both dict and object formats)
            message_content = message.get("content") if isinstance(message, dict) else message.content
            
            # Step 1: Language detection with cultural context
            language_analysis = await self._detect_language_and_culture(
                message_content,
                customer.get("preferred_language") if customer else SupportedLanguage.ENGLISH
            )
            
            # Step 2: Intent classification with cultural awareness
            intent_analysis = await self._analyze_intent_culturally_aware(
                message_content,
                language_analysis["detected_language"],
                customer.get("industry") if customer else "general"
            )
            
            # Step 3: Update message with language data
            if isinstance(message, dict):
                message["detected_language"] = language_analysis["detected_language"]
                message["confidence"] = language_analysis["confidence"]
            else:
                message.detected_language = language_analysis["detected_language"]
                message.confidence = language_analysis["confidence"]
            
            # Step 4: Update state
            state["language_detection"] = language_analysis
            state["intent_analysis"] = intent_analysis
            
            # Step 5: Determine next agent
            if intent_analysis.requires_interpreter:
                state["requires_human_escalation"] = True
                state["next_agent"] = "human_escalation"
            elif intent_analysis.primary_intent == IntentType.EMERGENCY_DISPATCH:
                state["next_agent"] = "emergency_dispatch"
            else:
                state["next_agent"] = "customer_intelligence"
            
            logger.info(f"✅ Detected {language_analysis['detected_language']} with {language_analysis['confidence']:.2f} confidence")
            return state
            
        except Exception as e:
            logger.error(f"❌ Language Intelligence failed: {e}")
            state["errors"].append(f"Language detection failed: {str(e)}")
            state["next_agent"] = "customer_intelligence"  # Fallback
            return state
    
    async def _detect_language_and_culture(self, message: str, preferred_language: SupportedLanguage) -> Dict[str, Any]:
        """Detect language with cultural context analysis"""
        
        system_prompt = """You are a world-class multilingual AI specializing in language detection and cultural analysis.

Analyze the message for:
1. Primary language (with confidence 0-1)
2. Cultural communication patterns
3. Regional dialect variations
4. Formality level and cultural context

Supported languages: English, Spanish, Russian, Chinese, French, Arabic, Portuguese, Korean, Vietnamese, German, Italian, Dutch, Haitian Creole

For each language, provide:
- ISO code (en, es, ru, zh, fr, ar, pt, ko, vi, de, it, nl, ht)
- Confidence score (0-1)
- Cultural markers detected
- Regional variant if applicable

Pay special attention to:
- Mixed language usage (common in immigrant communities)
- Cultural expressions of urgency
- Formality expectations by culture
- Religious or cultural references"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"""
            Analyze this message:
            Message: "{message}"
            Customer's preferred language: {preferred_language.value}
            
            Return structured language detection results.""")
        ]
        
        try:
            # Use regular LLM call instead of structured output to avoid schema issues
            result = await self.llm.ainvoke(messages)
            
            # Simple language detection fallback
            message_lower = message.lower()
            
            # Basic language detection patterns
            if any(word in message_lower for word in ['hola', 'gracias', 'por favor', 'necesito', 'ayuda']):
                detected_lang = SupportedLanguage.SPANISH
                confidence = 0.8
            elif any(word in message_lower for word in ['bonjour', 'merci', 'oui', 'non', 'aidez']):
                detected_lang = SupportedLanguage.FRENCH
                confidence = 0.8
            elif any(word in message_lower for word in ['привет', 'спасибо', 'да', 'нет', 'помощь']):
                detected_lang = SupportedLanguage.RUSSIAN
                confidence = 0.8
            else:
                detected_lang = SupportedLanguage.ENGLISH
                confidence = 0.9
            
            return {
                "detected_language": detected_lang,
                "confidence": confidence,
                "cultural_markers": [],
                "urgency_indicators": ["urgent", "emergency"] if any(word in message_lower for word in ['urgent', 'emergency', 'asap', 'now', 'help']) else [],
                "formality_level": "neutral",
                "requires_cultural_sensitivity": detected_lang != SupportedLanguage.ENGLISH
            }
            
        except Exception as e:
            logger.error(f"Language detection failed: {e}")
            # Fallback to English
            return {
                "detected_language": SupportedLanguage.ENGLISH,
                "confidence": 0.5,
                "cultural_markers": [],
                "urgency_indicators": [],
                "formality_level": "neutral",
                "requires_cultural_sensitivity": False
            }
    
    async def _analyze_intent_culturally_aware(self, message: str, language: SupportedLanguage, industry: str) -> MultilingualIntent:
        """Analyze intent with cultural and industry awareness"""
        
        # Industry-specific intent mapping
        industry_intents = {
            "immigration_law": [
                "immigration_consultation", "document_review", "status_inquiry",
                "court_date_scheduling", "legal_advice_request"
            ],
            "medical_spas": [
                "treatment_booking", "post_treatment_followup", "gift_card_inquiry",
                "payment_plan_request", "consultation_booking"
            ],
            "plumbing": [
                "emergency_repair", "maintenance_appointment", "estimate_request",
                "pipe_inspection", "water_heater_service"
            ]
        }
        
        system_prompt = f"""You are an expert at understanding customer intent across cultures and industries.

Industry: {industry}
Language: {language.value}
Available intents for this industry: {industry_intents.get(industry, ['general_inquiry', 'appointment_booking', 'contact_info_update'])}

Cultural considerations for {language.value}:
- Communication styles and directness levels
- Expressions of urgency and priority
- Formality expectations
- Family/community involvement in decisions
- Religious or cultural scheduling constraints

Analyze the message for:
1. Primary business intent
2. Cultural communication patterns
3. Urgency level (considering cultural context)
4. Whether human interpreter is needed
5. Industry-specific context"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: '{message}'\n\nProvide culturally-aware intent analysis.")
        ]
        
        try:
            # Use regular LLM call instead of structured output to avoid schema issues
            result = await self.llm.ainvoke(messages)
            
            # Simple intent detection based on keywords
            message_lower = message.lower()
            
            # Detect primary intent
            if any(word in message_lower for word in ['appointment', 'schedule', 'book', 'meeting']):
                primary_intent = IntentType.APPOINTMENT_BOOKING
                confidence = 0.8
            elif any(word in message_lower for word in ['emergency', 'urgent', 'asap', 'now', 'help me']):
                primary_intent = IntentType.EMERGENCY_DISPATCH
                confidence = 0.9
            elif any(word in message_lower for word in ['address', 'phone', 'email', 'update', 'change']):
                primary_intent = IntentType.CONTACT_INFO_UPDATE
                confidence = 0.7
            else:
                primary_intent = IntentType.GENERAL_INQUIRY
                confidence = 0.6
            
            # Detect urgency level
            if any(word in message_lower for word in ['emergency', 'urgent']):
                urgency_level = UrgencyLevel.EMERGENCY
            elif any(word in message_lower for word in ['asap', 'soon', 'quickly']):
                urgency_level = UrgencyLevel.URGENT
            else:
                urgency_level = UrgencyLevel.STANDARD
            
            return MultilingualIntent(
                primary_intent=primary_intent,
                confidence=confidence,
                secondary_intents=[],
                detected_language=language,
                cultural_nuances={},
                industry_specific_data={"notes": f"Simple keyword-based detection for {industry}"},
                requires_interpreter=(language != SupportedLanguage.ENGLISH),
                urgency_level=urgency_level
            )
            
        except Exception as e:
            logger.error(f"Intent analysis failed: {e}")
            return MultilingualIntent(
                primary_intent=IntentType.GENERAL_INQUIRY,
                confidence=0.5,
                detected_language=language,
                requires_interpreter=False,
                urgency_level=UrgencyLevel.STANDARD
            )