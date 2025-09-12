"""
Agent 5: Response Generation Agent
Generates culturally-aware multilingual responses
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from ...core.multilingual_state import (
    MultilingualAgentState, CustomerProfile, SupportedLanguage, 
    MultilingualResponse, Channel, Industry, IntentType
)

logger = logging.getLogger(__name__)


class ResponseGenerationAgent:
    """
    💬 Agent 5: Response Generation & Cultural Adaptation
    
    Responsibilities:
    1. Generate responses in customer's preferred language
    2. Apply cultural adaptations and communication styles
    3. Handle tone and formality based on culture
    4. Generate follow-up questions when needed
    5. Create appointment confirmations and reminders
    6. Handle escalation messages to human agents
    """
    
    async def __call__(self, state: MultilingualAgentState) -> MultilingualAgentState:
        """Generate culturally-appropriate multilingual responses"""
        try:
            logger.info(f"💬 Response Generation processing for customer {state['customer_id']}")
            
            customer_profile = state.get("customer_profile")
            intent_analysis = state.get("intent_analysis")
            current_message = state["current_message"]
            conversation_history = state.get("conversation_history", [])
            
            # Get preferred language or fall back to detected/English
            preferred_language = (
                customer_profile.preferred_language if customer_profile 
                else current_message.detected_language or SupportedLanguage.ENGLISH
            )
            
            # Generate primary response based on intent and context
            if state.get("requires_human_escalation"):
                response = await self._generate_escalation_response(
                    preferred_language, 
                    customer_profile.industry if customer_profile else Industry.PLUMBING
                )
            elif state.get("requires_clarification"):
                response = await self._generate_clarification_response(
                    state["requires_clarification"],
                    preferred_language,
                    customer_profile.industry if customer_profile else Industry.PLUMBING
                )
            elif state.get("errors"):
                response = await self._generate_error_response(
                    state["errors"], 
                    preferred_language,
                    customer_profile.industry if customer_profile else Industry.PLUMBING
                )
            elif intent_analysis and customer_profile:
                response = await self._generate_intent_response(
                    intent_analysis,
                    customer_profile,
                    conversation_history,
                    current_message.content,
                    state
                )
            else:
                response = await self._generate_fallback_response(
                    preferred_language,
                    current_message.content
                )
            
            # Add response to send queue
            if response:
                state["responses_to_send"].append(response)
            
            # Add analysis summary for call records (especially for voice calls)
            if state.get("channel") == "voice":
                intent_analysis = state.get("intent_analysis")
                primary_intent = intent_analysis.primary_intent if intent_analysis else 'general inquiry'
                call_analysis = f"Customer contacted for {primary_intent}. "
                call_analysis += f"Response generated in {preferred_language.value}. "
                if state.get("appointment_request"):
                    call_analysis += "Appointment-related request processed. "
                if state.get("contact_updates"):
                    call_analysis += "Contact information updates handled. "
                state["analysis_notes"] = call_analysis.strip()
            
            # Route to Integration Orchestrator to send the response
            state["next_agent"] = "integration_orchestrator"
            
            logger.info(f"✅ Response generated in {preferred_language.value}")
            return state
            
        except Exception as e:
            logger.error(f"❌ Response Generation failed: {e}")
            
            # Generate emergency fallback response
            fallback = MultilingualResponse(
                primary_language=SupportedLanguage.ENGLISH,
                content="I apologize, but I'm experiencing technical difficulties. A human agent will contact you shortly.",
                channel=Channel.SMS,
                requires_human_review=True
            )
            
            state["responses_to_send"].append(fallback)
            state["next_agent"] = "integration_orchestrator"
            state["errors"].append(f"Response generation failed: {str(e)}")
            
            return state
    
    async def _generate_intent_response(self,
                                      intent_analysis,
                                      customer_profile: CustomerProfile,
                                      conversation_history: List[Dict[str, Any]],
                                      current_message: str,
                                      state: MultilingualAgentState) -> MultilingualResponse:
        """Generate response based on customer intent"""
        
        from langchain_core.messages import HumanMessage, SystemMessage
        from ...core.llm_factory import get_llm_for_agent
        
        llm = get_llm_for_agent("response_generation", temperature=0.3)
        
        # Industry-specific response guidelines
        industry_guidelines = {
            Industry.IMMIGRATION_LAW: {
                "tone": "professional, empathetic, legally precise",
                "avoid": "legal advice without consultation, guarantees of outcomes",
                "include": "confidentiality assurance, next steps clarity"
            },
            Industry.MEDICAL_SPAS: {
                "tone": "welcoming, beauty-focused, health-conscious",
                "avoid": "medical claims, pressure tactics",
                "include": "consultation offers, treatment explanations"
            },
            Industry.PLUMBING: {
                "tone": "helpful, urgent-aware, solution-focused",
                "avoid": "technical jargon, dismissing concerns",
                "include": "timeline estimates, cost transparency"
            }
        }
        
        # Cultural communication styles
        cultural_styles = {
            SupportedLanguage.SPANISH: "warm, family-oriented, respectful formality",
            SupportedLanguage.RUSSIAN: "direct, formal, detail-oriented", 
            SupportedLanguage.CHINESE: "respectful, face-saving, harmony-focused",
            SupportedLanguage.ARABIC: "respectful, family-considerate, honor-conscious",
            SupportedLanguage.ENGLISH: "friendly, efficient, solution-focused"
        }
        
        guidelines = industry_guidelines.get(customer_profile.industry, industry_guidelines[Industry.PLUMBING])
        cultural_style = cultural_styles.get(customer_profile.preferred_language, cultural_styles[SupportedLanguage.ENGLISH])
        
        # Build context from state
        context_parts = []
        
        # Add appointment context
        if state.get("appointment_request"):
            context_parts.append(f"Appointment context: {state['appointment_request']}")
        
        # Add successful operations
        successful_ops = [op for op in state.get("crm_operations", []) if op.success]
        if successful_ops:
            context_parts.append(f"Completed operations: {len(successful_ops)} successful")
        
        # Add data updates
        if state.get("contact_updates"):
            context_parts.append(f"Data updates: {state['contact_updates']}")
        
        context_summary = " | ".join(context_parts) if context_parts else "General inquiry"
        
        system_prompt = f"""You are a multilingual customer service AI for the {customer_profile.industry.value} industry.

Customer Profile:
- Name: {customer_profile.get_display_name()}
- Preferred Language: {customer_profile.preferred_language.value}
- Industry: {customer_profile.industry.value}
- Phone: {customer_profile.phone}
- Email: {customer_profile.email if customer_profile.email else 'Not provided'}
- Address: {f"{customer_profile.address1}, {customer_profile.city} {customer_profile.state} {customer_profile.postal_code}" if customer_profile.address1 else 'Not provided'}
- History: {len(conversation_history)} previous messages

Intent Analysis:
- Primary Intent: {intent_analysis.primary_intent.value}
- Confidence: {intent_analysis.confidence:.2f}
- Cultural Context: {intent_analysis.cultural_nuances}

Industry Guidelines:
- Tone: {guidelines['tone']}
- Avoid: {guidelines['avoid']}
- Include: {guidelines['include']}

Cultural Communication Style ({customer_profile.preferred_language.value}):
{cultural_style}

Current Context: {context_summary}

Generate a response that:
1. Addresses the customer's specific intent
2. Uses appropriate cultural communication style
3. Follows industry guidelines
4. References completed actions when applicable
5. Provides clear next steps
6. Is written in {customer_profile.preferred_language.value}"""
        
        # Add conversation history for context
        history_context = ""
        if conversation_history:
            recent_messages = conversation_history[-3:]  # Last 3 messages
            history_context = "Recent conversation:\n"
            for msg in recent_messages:
                direction = "Customer" if msg.get("direction") == "inbound" else "Agent"
                history_context += f"{direction}: {msg.get('content', '')[:100]}...\n"
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"""{history_context}

Current customer message: "{current_message}"

Generate an appropriate response.""")
        ]
        
        try:
            result = await llm.ainvoke(messages)
            response_text = result.content
            
            return MultilingualResponse(
                primary_language=customer_profile.preferred_language,
                content=response_text,
                channel=Channel.SMS,  # Default channel
                culturally_adapted=True,
                cultural_notes=f"Applied {cultural_style} communication style"
            )
            
        except Exception as e:
            logger.error(f"Intent response generation failed: {e}")
            return await self._generate_fallback_response(
                customer_profile.preferred_language,
                current_message
            )
    
    async def _generate_clarification_response(self,
                                              clarification_info: Dict[str, Any],
                                              language: SupportedLanguage,
                                              industry: Industry) -> MultilingualResponse:
        """Generate response asking for missing information"""
        
        missing_info = clarification_info.get("missing_info", "required information")
        intent_type = clarification_info.get("type", "update")
        
        # Language-specific clarification templates
        clarification_templates = {
            SupportedLanguage.ENGLISH: {
                "contact_info_update": f"I'd be happy to update your information. Could you please provide your {missing_info}?",
                "appointment_change": f"I can help you reschedule your appointment. What {missing_info} would work best for you?",
                "default": f"I understand you'd like to make an update. Could you please provide the {missing_info}?"
            },
            SupportedLanguage.SPANISH: {
                "contact_info_update": f"Con gusto actualizaré su información. ¿Podría proporcionarme su {missing_info}?",
                "appointment_change": f"Puedo ayudarle a reprogramar su cita. ¿Qué {missing_info} le funcionaría mejor?",
                "default": f"Entiendo que desea hacer una actualización. ¿Podría proporcionar {missing_info}?"
            },
            SupportedLanguage.RUSSIAN: {
                "contact_info_update": f"Я с удовольствием обновлю вашу информацию. Не могли бы вы предоставить {missing_info}?",
                "appointment_change": f"Я могу помочь вам перенести встречу. Какие {missing_info} вам подойдут?",
                "default": f"Я понимаю, что вы хотите внести изменения. Не могли бы вы предоставить {missing_info}?"
            }
        }
        
        # Get language-specific templates or fall back to English
        lang_templates = clarification_templates.get(language, clarification_templates[SupportedLanguage.ENGLISH])
        
        # Get intent-specific template or use default
        template = lang_templates.get(intent_type, lang_templates.get("default", ""))
        
        # Add industry-specific politeness
        if industry in [Industry.MEDICAL_SPAS, Industry.LAW_FIRMS]:
            template = "Thank you for contacting us. " + template
        
        return MultilingualResponse(
            primary_language=language,
            content=template,
            channel=Channel.SMS,
            culturally_adapted=True,
            cultural_notes=f"Clarification request for {missing_info}"
        )
    
    async def _generate_escalation_response(self,
                                          language: SupportedLanguage,
                                          industry: Industry) -> MultilingualResponse:
        """Generate human escalation response"""
        
        escalation_templates = {
            SupportedLanguage.ENGLISH: "I'll connect you with one of our specialists who can better assist you. Please expect a call within 30 minutes.",
            SupportedLanguage.SPANISH: "Te conectaré con uno de nuestros especialistas que puede ayudarte mejor. Espera una llamada en los próximos 30 minutos.",
            SupportedLanguage.RUSSIAN: "Я соединю вас с одним из наших специалистов, который сможет лучше помочь. Ожидайте звонка в течение 30 минут.",
            SupportedLanguage.CHINESE: "我将为您联系我们的专家，他们能更好地为您提供帮助。请在30分钟内等待电话。",
            SupportedLanguage.FRENCH: "Je vais vous mettre en contact avec l'un de nos spécialistes qui pourra mieux vous aider. Attendez un appel dans les 30 minutes.",
        }
        
        template = escalation_templates.get(language, escalation_templates[SupportedLanguage.ENGLISH])
        
        return MultilingualResponse(
            primary_language=language,
            content=template,
            channel=Channel.SMS,
            requires_human_review=True,
            culturally_adapted=True
        )
    
    async def _generate_error_response(self,
                                     errors: List[str],
                                     language: SupportedLanguage,
                                     industry: Industry) -> MultilingualResponse:
        """Generate error handling response"""
        
        error_templates = {
            SupportedLanguage.ENGLISH: "I encountered a technical issue while processing your request. Our team has been notified and will contact you shortly.",
            SupportedLanguage.SPANISH: "Encontré un problema técnico al procesar tu solicitud. Nuestro equipo ha sido notificado y te contactará pronto.",
            SupportedLanguage.RUSSIAN: "При обработке вашего запроса возникла техническая проблема. Наша команда уведомлена и свяжется с вами в ближайшее время.",
            SupportedLanguage.CHINESE: "处理您的请求时遇到了技术问题。我们的团队已收到通知，将很快与您联系。",
            SupportedLanguage.FRENCH: "J'ai rencontré un problème technique lors du traitement de votre demande. Notre équipe a été notifiée et vous contactera bientôt.",
        }
        
        template = error_templates.get(language, error_templates[SupportedLanguage.ENGLISH])
        
        return MultilingualResponse(
            primary_language=language,
            content=template,
            channel=Channel.SMS,
            requires_human_review=True,
            cultural_notes=f"Error recovery message for {len(errors)} errors"
        )
    
    async def _generate_fallback_response(self,
                                        language: SupportedLanguage,
                                        original_message: str) -> MultilingualResponse:
        """Generate fallback response when context is insufficient"""
        
        fallback_templates = {
            SupportedLanguage.ENGLISH: "Thank you for your message. I want to make sure I understand you correctly. Could you please provide a bit more detail about what you need help with?",
            SupportedLanguage.SPANISH: "Gracias por tu mensaje. Quiero asegurarme de entenderte correctamente. ¿Podrías proporcionar más detalles sobre en qué necesitas ayuda?",
            SupportedLanguage.RUSSIAN: "Спасибо за ваше сообщение. Я хочу убедиться, что правильно вас понимаю. Не могли бы вы предоставить больше деталей о том, с чем вам нужна помощь?",
            SupportedLanguage.CHINESE: "谢谢您的留言。我想确保正确理解您的意思。您能否提供更多关于您需要帮助的详细信息？",
            SupportedLanguage.FRENCH: "Merci pour votre message. Je veux m'assurer de bien vous comprendre. Pourriez-vous fournir plus de détails sur ce dont vous avez besoin?",
        }
        
        template = fallback_templates.get(language, fallback_templates[SupportedLanguage.ENGLISH])
        
        return MultilingualResponse(
            primary_language=language,
            content=template,
            channel=Channel.SMS,
            culturally_adapted=True,
            cultural_notes="Clarification request - insufficient context"
        )