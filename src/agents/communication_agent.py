"""
Communication Agent - Handles multi-channel communication including SMS, email, and chat.
"""
import logging
import time
from typing import Any, Dict, List, Optional, Union

import aiohttp
from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent
from ..core.config import get_settings
from ..core.crm_config import get_crm_config, CRMIntegrationFactory
from ..core.ai_reasoning import get_ai_reasoning, ResponseFormat
from ..core.unified_context import get_unified_context_manager

logger = logging.getLogger(__name__)


class CommunicationAgent(BaseAgent):
    """Agent responsible for managing multi-channel communications"""
    
    def __init__(self, industry_name: str = "plumbing", client_id: str = "tennessee_standard"):
        super().__init__("communication_agent")
        self.settings = get_settings()
        self.industry_name = industry_name
        self.client_id = client_id
        self.context_manager = get_unified_context_manager()
        
        # Initialize CRM integration ONLY for multi-channel messaging
        # Contact data retrieval is handled by CRM Integration Agent (LangGraph best practice)
        try:
            crm_config = get_crm_config("ghl", client_id)
            self.crm_integration = CRMIntegrationFactory.create_integration(crm_config)
            self.messaging_enabled = True
        except Exception as e:
            logger.warning(f"Failed to initialize CRM messaging: {e}")
            self.crm_integration = None
            self.messaging_enabled = False
    
    def get_system_prompt(self) -> str:
        return """You are a Communication Agent managing multi-channel customer communications.

Your responsibilities:
1. Handle SMS, email, chat, and voice communications
2. Ensure message consistency across all channels
3. Manage communication preferences and timing
4. Track delivery status and engagement metrics
5. Coordinate with other agents for unified messaging

Communication channels you manage (via GoHighLevel CRM):
- SMS: Immediate notifications, confirmations, updates
- Email: Detailed information, follow-ups, documentation (with threading)
- Website Chat: Interactive support, quick questions
- Facebook Messenger: Social media customer engagement
- Instagram DMs: Social media customer engagement  
- WhatsApp: International messaging
- Voice: Real-time conversations, urgent matters

CRITICAL: Always respond through the SAME CHANNEL the customer used.
- If customer texts → respond via SMS
- If customer emails → respond via email (preserve thread)
- If customer uses website chat → respond via website chat
- If customer uses Facebook → respond via Facebook Messenger
- If customer uses Instagram → respond via Instagram DMs

Key principles:
1. Match communication style to channel and customer preference  
2. Use unified context from all previous conversations across ALL channels
3. Remember customer preferences and history from any channel interaction
3. Respect communication frequency limits
4. Ensure accessibility and clarity
5. Track engagement and response rates

Your tone should adapt to:
- Channel norms (SMS: concise, Email: detailed, Voice: conversational)
- Customer communication style and preferences
- Urgency and context of the message
- Professional standards while being personable"""
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process communication requirements across channels"""
        start_time = time.time()
        
        try:
            logger.info(f"Communication agent processing for customer {state['customer_id']}")
            
            # Determine optimal communication strategy
            comm_strategy = await self._determine_communication_strategy(state)
            self._add_action(state, "communication_strategy_determined", comm_strategy)
            
            # Generate appropriate response content
            response_content = await self._generate_response_content(state, comm_strategy)
            
            # Handle multi-channel delivery if needed
            delivery_results = await self._handle_multi_channel_delivery(
                state, 
                comm_strategy, 
                response_content
            )
            
            # Format final response
            final_response = await self._format_final_response(
                state,
                response_content,
                comm_strategy,
                delivery_results
            )
            
            # Update state with communication data
            updates = {
                "communication_strategy": comm_strategy,
                "delivery_results": delivery_results,
                "response": final_response,
                "conversation_context": {
                    **state.get("conversation_context", {}),
                    "communication_handled": True,
                    "channels_used": comm_strategy.get("channels", [])
                }
            }
            
            # Record metrics
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_metric("processing_time_ms", processing_time, {
                "channels": len(comm_strategy.get("channels", [])),
                "strategy": comm_strategy.get("primary_strategy")
            })
            await self._record_interaction(
                state=state,
                request_data={
                    "message": state.get("current_message", ""),
                    "channel": state.get("channel")
                },
                response_data={
                    "strategy": comm_strategy,
                    "delivery_results": delivery_results,
                    "response": final_response
                },
                processing_time_ms=processing_time,
                success=True
            )
            
            # Persist conversation state to Supabase
            updated_state = self._update_state(state, updates)
            await self._persist_state(
                updated_state, 
                save_messages=True, 
                save_customer_updates=True
            )
            
            logger.info(f"Communication processing completed for customer {state['customer_id']}")
            return updated_state
            
        except Exception as e:
            logger.error(f"Communication error for customer {state['customer_id']}: {e}")
            self._add_error(state, f"Communication failed: {str(e)}")
            
            # Provide fallback response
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
                "communication_error": str(e)
            })
    
    async def _determine_communication_strategy(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Determine optimal communication strategy"""
        
        current_channel = state.get("channel", "voice")
        intent = state.get("intent", "")
        priority_level = state.get("priority_level", 3)
        customer_data = state.get("customer_data", {})
        
        strategy = {
            "primary_channel": current_channel,
            "channels": [current_channel],
            "primary_strategy": "immediate_response",
            "follow_up_required": False,
            "tone": "professional_friendly",
            "urgency": "normal"
        }
        
        # Adjust strategy based on intent and priority
        if intent == "emergency":
            strategy.update({
                "primary_strategy": "emergency_response",
                "urgency": "critical",
                "tone": "calm_authoritative",
                "follow_up_required": True
            })
            
        elif intent == "appointment":
            strategy.update({
                "primary_strategy": "appointment_confirmation",
                "channels": [current_channel] if current_channel != "sms" else ["sms"],  # Avoid duplicate SMS
                "follow_up_required": True,
                "tone": "professional_helpful"
            })
            
        elif intent == "complaint":
            strategy.update({
                "primary_strategy": "issue_resolution",
                "urgency": "high",
                "tone": "empathetic_solution_focused",
                "follow_up_required": True
            })
            
        elif priority_level >= 4:
            strategy.update({
                "urgency": "high",
                "follow_up_required": True
            })
        
        # Consider customer communication preferences
        preferred_channel = customer_data.get("preferred_communication", "")
        if preferred_channel and preferred_channel != current_channel:
            if strategy["urgency"] != "critical":  # Don't change channel for emergencies
                strategy["channels"].append(preferred_channel)
        
        return strategy
    
    async def _generate_response_content(
        self, 
        state: Dict[str, Any], 
        strategy: Dict[str, Any]
    ) -> Dict[str, str]:
        """Generate response content appropriate for communication strategy"""
        
        # Check for appointment data from Appointment Agent first
        appointment_data = state.get("appointment_data", {})
        logger.info(f"Communication Agent state check - appointment_data present: {bool(appointment_data)}")
        if appointment_data:
            logger.info(f"appointment_data keys: {list(appointment_data.keys())}")
            result = appointment_data.get("result", {})
            logger.info(f"appointment_data.result keys: {list(result.keys()) if result else 'No result'}")
            message = result.get("message") if result else None
            logger.info(f"appointment_data.result.message: {message[:100] if message else 'No message'}")
        
        if appointment_data and appointment_data.get("result", {}).get("message"):
            # Use the appointment agent's personalized response
            base_message = appointment_data["result"]["message"]
            logger.info(f"✅ Using appointment agent response: {base_message[:100]}...")
        else:
            # Check for any response from previous agents
            base_response = state.get("response", {})
            if isinstance(base_response, dict) and base_response.get("message"):
                base_message = base_response["message"]
                logger.info(f"Using previous agent response: {base_message[:100]}...")
            else:
                # Only fall back to LLM generation if no other response available
                base_message = await self._generate_base_message(state)
                logger.info(f"Generated new LLM response: {base_message[:100]}...")
        
        # Adapt message for different channels
        content = {}
        
        for channel in strategy["channels"]:
            if channel == "voice":
                content[channel] = await self._adapt_for_voice(base_message, strategy)
            elif channel == "sms":
                content[channel] = await self._adapt_for_sms(base_message, strategy)
            elif channel == "email":
                content[channel] = await self._adapt_for_email(base_message, state, strategy)
            else:
                content[channel] = base_message
        
        return content
    
    async def _adapt_for_voice(self, message: str, strategy: Dict[str, Any]) -> str:
        """Adapt message for voice communication"""
        
        tone = strategy.get("tone", "professional_friendly")
        urgency = strategy.get("urgency", "normal")
        
        # Add appropriate voice cues
        if urgency == "critical":
            prefix = "This is urgent. "
        elif urgency == "high":
            prefix = "This is important. "
        else:
            prefix = ""
        
        # Make it more conversational
        adapted = f"{prefix}{message}"
        
        # Add natural pauses and emphasis for voice
        if "appointment" in message.lower():
            adapted += " Please let me know if this works for you."
        elif "help" in message.lower():
            adapted += " I'm here to assist you with anything else you need."
        
        return adapted
    
    async def _adapt_for_sms(self, message: str, strategy: Dict[str, Any]) -> str:
        """Adapt message for SMS (shorter, more concise)"""
        
        # Truncate if too long
        if len(message) > 140:
            # Use LLM to create concise version
            prompt = f"Make this message concise for SMS (under 140 chars): {message}"
            messages = [HumanMessage(content=prompt)]
            adapted = await self._call_llm(messages, temperature=0.3)
        else:
            adapted = message
        
        # Add SMS-appropriate closing
        if strategy.get("follow_up_required"):
            adapted += " Reply STOP to opt out."
        
        return adapted
    
    async def adapt_message_for_channel(
        self,
        message: str,
        channel: str,
        strategy: Dict[str, Any] = None,
        response_format: ResponseFormat = ResponseFormat.STANDARD
    ) -> Union[str, Dict[str, str]]:
        """
        Universal channel adaptation tool - consolidates all channel-specific methods.
        
        This replaces _adapt_for_voice, _adapt_for_sms, _adapt_for_email methods
        following Anthropic's best practice of consolidating related functionality.
        
        Args:
            message: Original message to adapt
            channel: Target channel (voice, sms, email, chat, etc.)
            strategy: Communication strategy context
            response_format: Level of adaptation to apply
                - MINIMAL: Basic channel requirements only
                - STANDARD: Full channel optimization
                - FULL: Maximum personalization and formatting
        
        Returns:
            str for most channels, Dict[str,str] for email (subject + body)
        """
        try:
            strategy = strategy or {}
            
            if channel == "voice":
                return await self._adapt_for_voice_consolidated(message, strategy, response_format)
            elif channel == "sms":
                return await self._adapt_for_sms_consolidated(message, strategy, response_format)
            elif channel == "email":
                return await self._adapt_for_email_consolidated(message, strategy, response_format)
            else:
                # Default to chat-style adaptation
                return await self._adapt_for_chat(message, strategy, response_format)
                
        except Exception as e:
            logger.error(f"Channel adaptation error for {channel}: {e}")
            return message if channel != "email" else {"subject": "Service Update", "body": message}
    
    async def _adapt_for_voice_consolidated(
        self, 
        message: str, 
        strategy: Dict[str, Any], 
        response_format: ResponseFormat
    ) -> str:
        """Voice adaptation with format control"""
        urgency = strategy.get("urgency", "normal")
        
        # Add urgency prefix based on format
        prefix = ""
        if response_format != ResponseFormat.MINIMAL:
            if urgency == "critical":
                prefix = "This is urgent. "
            elif urgency == "high":
                prefix = "This is important. "
        
        if response_format == ResponseFormat.MINIMAL:
            # Just make it conversational
            return f"{prefix}{message}"
        
        elif response_format == ResponseFormat.STANDARD:
            # Add natural conversation elements
            adapted = f"{prefix}{message}"
            if "appointment" in message.lower():
                adapted += " Please let me know if this works for you."
            elif "help" in message.lower():
                adapted += " I'm here to assist you with anything else you need."
            return adapted
        
        else:  # ResponseFormat.FULL
            # Maximum voice optimization with AI
            voice_prompt = f"""
            Optimize this message for voice delivery with full conversational enhancement:
            - Natural speech patterns with appropriate pauses
            - Clear pronunciation cues
            - Engaging, personalized tone
            - Under 45 seconds to speak
            - Add empathy and warmth where appropriate
            
            Urgency level: {urgency}
            Original message: {message}
            """
            
            messages = [HumanMessage(content=voice_prompt)]
            response = await self._call_llm(messages, temperature=0.7)
            return f"{prefix}{response}"
    
    async def _adapt_for_sms_consolidated(
        self, 
        message: str, 
        strategy: Dict[str, Any], 
        response_format: ResponseFormat
    ) -> str:
        """SMS adaptation with format control"""
        
        if response_format == ResponseFormat.MINIMAL:
            # Just truncate if needed
            return message[:140] + "..." if len(message) > 140 else message
        
        elif response_format == ResponseFormat.STANDARD:
            # Current SMS logic
            if len(message) > 140:
                prompt = f"Make this message concise for SMS (under 140 chars): {message}"
                messages = [HumanMessage(content=prompt)]
                adapted = await self._call_llm(messages, temperature=0.3)
            else:
                adapted = message
            
            # Add SMS-appropriate closing
            if strategy.get("follow_up_required"):
                adapted += " Reply STOP to opt out."
            
            return adapted
        
        else:  # ResponseFormat.FULL  
            # Maximum SMS optimization with AI
            sms_prompt = f"""
            Optimize this message for SMS with full features:
            - Under 160 characters but complete message
            - Use appropriate abbreviations if helpful
            - Add relevant emojis for friendliness
            - Action-oriented language
            - Include reply instructions if needed
            
            Original message: {message}
            Follow-up needed: {strategy.get('follow_up_required', False)}
            """
            
            messages = [HumanMessage(content=sms_prompt)]
            return await self._call_llm(messages, temperature=0.7)
    
    async def _adapt_for_email_consolidated(
        self, 
        message: str, 
        strategy: Dict[str, Any], 
        response_format: ResponseFormat
    ) -> Dict[str, str]:
        """Email adaptation with format control"""
        
        if response_format == ResponseFormat.MINIMAL:
            # Basic email format
            return {
                "subject": "Service Update",
                "body": f"Hello,\n\n{message}\n\nBest regards,\nCustomer Support"
            }
        
        elif response_format == ResponseFormat.STANDARD:
            # Use existing email logic
            return await self._adapt_for_email(message, {"customer_data": strategy.get("customer_context", {})}, strategy)
        
        else:  # ResponseFormat.FULL
            # Maximum email optimization with AI
            email_prompt = f"""
            Create a comprehensive, professional email:
            - Personalized subject line
            - Proper greeting and structure  
            - Well-formatted body with sections if needed
            - Professional closing
            - Include relevant call-to-action
            - Add contact information
            
            Core message: {message}
            Customer context: {strategy.get('customer_context', 'General customer')}
            Urgency: {strategy.get('urgency', 'normal')}
            
            Format as:
            Subject: [subject line]
            Body: [complete email body]
            """
            
            messages = [HumanMessage(content=email_prompt)]
            response = await self._call_llm(messages, temperature=0.7)
            
            return self._parse_email_response(response, message)
    
    async def _adapt_for_chat(
        self, 
        message: str, 
        strategy: Dict[str, Any], 
        response_format: ResponseFormat
    ) -> str:
        """Chat adaptation for live chat, WhatsApp, etc."""
        
        if response_format == ResponseFormat.MINIMAL:
            return message
        
        elif response_format == ResponseFormat.STANDARD:
            # Friendly chat style
            return f"Hi! {message} 😊"
        
        else:  # ResponseFormat.FULL
            # Maximum chat engagement
            chat_prompt = f"""
            Optimize this message for live chat/messaging:
            - Friendly, engaging tone
            - Use appropriate emojis
            - Break into multiple messages if long
            - Include follow-up questions to engage
            - Conversational style
            
            Original message: {message}
            """
            
            messages = [HumanMessage(content=chat_prompt)]
            return await self._call_llm(messages, temperature=0.8)
    
    def _parse_email_response(self, response: str, fallback_message: str) -> Dict[str, str]:
        """Parse LLM email response into subject and body"""
        try:
            lines = response.split('\n')
            subject_line = "Service Update"
            body = response
            
            for i, line in enumerate(lines):
                if line.lower().startswith('subject:'):
                    subject_line = line.split(':', 1)[1].strip()
                    # Body is everything after subject line
                    remaining_lines = lines[i+1:]
                    # Skip empty lines and "Body:" prefix
                    body_lines = []
                    for body_line in remaining_lines:
                        clean_line = body_line.strip()
                        if clean_line and not clean_line.lower().startswith('body:'):
                            body_lines.append(clean_line)
                        elif clean_line.lower().startswith('body:'):
                            body_lines.append(clean_line.split(':', 1)[1].strip())
                    body = '\n'.join(body_lines)
                    break
            
            return {"subject": subject_line, "body": body or fallback_message}
        except:
            return {"subject": "Service Update", "body": fallback_message}
    
    async def _adapt_for_email(
        self, 
        message: str, 
        state: Dict[str, Any], 
        strategy: Dict[str, Any]
    ) -> Dict[str, str]:
        """Adapt message for email (more detailed, structured)"""
        
        customer_data = state.get("customer_data", {})
        name = customer_data.get("first_name", "Valued Customer")
        
        subject_line = self._generate_email_subject(state, strategy)
        
        # Create structured email body
        body = f"""Dear {name},

{message}

{self._get_email_additional_info(state, strategy)}

Best regards,
Customer Support Team

---
This is an automated message from our voice agent system. 
If you need immediate assistance, please call us directly.
"""
        
        return {
            "subject": subject_line,
            "body": body,
            "html_body": self._convert_to_html_email(body)
        }
    
    def _generate_email_subject(self, state: Dict[str, Any], strategy: Dict[str, Any]) -> str:
        """Generate appropriate email subject line"""
        
        intent = state.get("intent", "")
        urgency = strategy.get("urgency", "normal")
        
        if intent == "appointment":
            return "Appointment Confirmation - Your Service Request"
        elif intent == "emergency":
            return "URGENT: Emergency Support Response"
        elif intent == "complaint":
            return "Re: Your Service Concern - We're Here to Help"
        elif urgency == "high":
            return "Important Update Regarding Your Request"
        else:
            return "Thank You for Contacting Us"
    
    def _get_email_additional_info(self, state: Dict[str, Any], strategy: Dict[str, Any]) -> str:
        """Get additional information for email"""
        
        info_parts = []
        
        if state.get("appointment_data"):
            info_parts.append("Your appointment details are being processed and you'll receive a confirmation shortly.")
        
        if strategy.get("follow_up_required"):
            info_parts.append("We'll follow up with you within 24 hours to ensure your needs are met.")
        
        if state.get("ghl_data", {}).get("contact_id"):
            info_parts.append("Your interaction has been logged in our system for future reference.")
        
        return "\n\n".join(info_parts) if info_parts else ""
    
    def _convert_to_html_email(self, text_body: str) -> str:
        """Convert text email to HTML format"""
        
        html_body = text_body.replace("\n\n", "</p><p>").replace("\n", "<br>")
        return f"<html><body><p>{html_body}</p></body></html>"
    
    async def _handle_multi_channel_delivery(
        self,
        state: Dict[str, Any],
        strategy: Dict[str, Any],
        content: Dict[str, str]
    ) -> Dict[str, Any]:
        """Handle delivery across multiple channels via GHL"""
        
        results = {}
        contact_id = state.get("customer_id") or state.get("customer_data", {}).get("customer_id")
        
        if not contact_id:
            logger.error("No contact ID available for multi-channel delivery")
            return {"error": "No contact ID"}
        
        if not self.messaging_enabled:
            logger.error("CRM messaging not available")
            return {"error": "Messaging not configured"}
        
        # Authenticate with GHL first
        try:
            auth_success = await self.crm_integration.authenticate()
            if not auth_success:
                logger.error("Failed to authenticate with GHL for messaging")
                return {"error": "Authentication failed"}
        except Exception as e:
            logger.error(f"GHL authentication error: {e}")
            return {"error": f"Auth error: {str(e)}"}
        
        for channel in strategy["channels"]:
            try:
                if channel in content:
                    # Use GHL multi-channel messaging
                    result = await self.crm_integration.send_message(
                        contact_id=contact_id,
                        message=content[channel],
                        channel_type=channel.upper(),
                        channel_metadata=state.get("channel_metadata", {})
                    )
                    results[channel] = result
                    
                # Voice is handled as immediate response
                elif channel == "voice":
                    results[channel] = {"status": "delivered", "immediate": True}
                    
            except Exception as e:
                logger.error(f"Failed to deliver via {channel}: {e}")
                results[channel] = {"status": "failed", "error": str(e)}
        
        # Note: CRM integration session is reused across calls
        # Close operation is handled at agent lifecycle end
        
        return results

    async def send_channel_aware_response(
        self,
        state: Dict[str, Any],
        message: str,
        contact_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send response through the same channel the customer used (primary method)"""
        try:
            if not self.messaging_enabled:
                logger.error("CRM messaging not available")
                return {"success": False, "error": "Messaging not configured"}
            
            # Get contact ID
            if not contact_id:
                contact_id = state.get("customer_id") or state.get("customer_data", {}).get("customer_id")
            
            if not contact_id:
                logger.error("No contact ID available for channel-aware response")
                return {"success": False, "error": "No contact ID"}
            
            # Authenticate with GHL
            auth_success = await self.crm_integration.authenticate()
            if not auth_success:
                logger.error("Failed to authenticate with GHL")
                return {"success": False, "error": "Authentication failed"}
            
            # Use GHL's webhook response method if webhook data available
            webhook_data = state.get("webhook_data")
            if webhook_data:
                result = await self.crm_integration.respond_to_webhook_message(
                    webhook_data, message
                )
            else:
                # Fallback to channel detection from state
                original_channel = state.get("channel", "SMS").upper()
                channel_metadata = state.get("channel_metadata", {})
                
                result = await self.crm_integration.send_message(
                    contact_id=contact_id,
                    message=message,
                    channel_type=original_channel,
                    channel_metadata=channel_metadata
                )
            
            # Note: CRM integration session is reused across calls
            # Close operation is handled at agent lifecycle end
            
            logger.info(f"Successfully sent channel-aware response to contact {contact_id}")
            return {
                "success": True,
                "result": result,
                "channel": result.get("channel", "unknown"),
                "message_id": result.get("message_id")
            }
            
        except Exception as e:
            logger.error(f"Failed to send channel-aware response: {e}")
            return {"success": False, "error": str(e)}
    
    async def _send_sms(self, phone_number: str, message: str) -> Dict[str, Any]:
        """Send SMS via Twilio"""
        
        try:
            sms_message = self.twilio_client.messages.create(
                body=message,
                from_=self.settings.twilio_phone_number,
                to=phone_number
            )
            
            logger.info(f"SMS sent successfully: {sms_message.sid}")
            return {
                "status": "delivered",
                "message_sid": sms_message.sid,
                "delivery_time": time.time()
            }
            
        except Exception as e:
            logger.error(f"SMS delivery failed: {e}")
            return {
                "status": "failed",
                "error": str(e),
                "delivery_time": time.time()
            }
    
    async def _send_email(self, email_address: str, content: Dict[str, str]) -> Dict[str, Any]:
        """Send email (placeholder - would integrate with email service)"""
        
        try:
            # This would integrate with an email service like SendGrid, SES, etc.
            logger.info(f"Email would be sent to {email_address}")
            logger.debug(f"Subject: {content.get('subject', '')}")
            
            # Simulate email delivery
            return {
                "status": "delivered",
                "email_id": f"email_{int(time.time())}",
                "delivery_time": time.time()
            }
            
        except Exception as e:
            logger.error(f"Email delivery failed: {e}")
            return {
                "status": "failed",
                "error": str(e),
                "delivery_time": time.time()
            }
    
    async def _format_final_response(
        self,
        state: Dict[str, Any],
        content: Dict[str, str],
        strategy: Dict[str, Any],
        delivery_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Format the final response for the current channel"""
        
        current_channel = state.get("channel", "voice")
        primary_content = content.get(current_channel, content.get("voice", "Thank you for contacting us."))
        
        response = {
            "message": primary_content,
            "agent": self.agent_type,
            "channel": current_channel,
            "strategy": strategy["primary_strategy"],
            "multi_channel": len(strategy["channels"]) > 1,
            "delivery_status": delivery_results
        }
        
        # Add channel-specific metadata
        if current_channel == "email" and isinstance(primary_content, dict):
            response.update({
                "subject": primary_content.get("subject"),
                "email_body": primary_content.get("body")
            })
        
        # Add follow-up information
        if strategy.get("follow_up_required"):
            response["follow_up_scheduled"] = True
            response["follow_up_timeframe"] = "24 hours"
        
        return response
    
    async def _generate_base_message(self, state: Dict[str, Any]) -> str:
        """Generate base message using LLM"""
        
        try:
            customer_message = state.get("current_message", "")
            intent = state.get("intent", "")
            sentiment = state.get("sentiment", "neutral")
            
            customer_name = state.get("customer_data", {}).get("first_name", "")
            
            # Use AI reasoning to understand customer intent instead of keyword matching
            contact_info = ""
            update_info = ""
            
            try:
                # Use comprehensive analysis for better understanding
                ai_reasoning = get_ai_reasoning()
                # Load unified context for comprehensive understanding
                unified_context = ""
                if state.get("customer_id"):
                    try:
                        unified_context = await self.context_manager.get_context_summary_for_ai(state["customer_id"])
                        logger.info("✅ Unified context loaded for AI analysis")
                    except Exception as e:
                        logger.warning(f"⚠️ Failed to load unified context for AI: {e}")
                
                analysis = await ai_reasoning.analyze_message(
                    message=customer_message,
                    context={
                        "customer_data": state.get("customer_data", {}),
                        "conversation_history": state.get("conversation_context", []),
                        "industry": state.get("industry", "general"),
                        "unified_context": unified_context  # Cross-channel context
                    },
                    response_format=ResponseFormat.STANDARD
                )
                
                # Handle contact info requests based on AI understanding
                if analysis.intent.primary_intent.value == "contact_info_request":
                    contact_info = self._get_contact_info_from_state(state)
                    logger.info(f"AI detected contact info request (confidence: {analysis.intent.confidence})")
                
                # Handle contact update requests with contextual understanding
                elif analysis.intent.primary_intent.value == "contact_info_update":
                    # Use AI to analyze contextual updates (e.g., "I moved", "change to 9507")
                    contextual_analysis = await ai_reasoning.analyze_contextual_update(
                        message=customer_message,
                        current_contact_data=state.get("customer_data", {}),
                        conversation_context=state.get("conversation_context", [])
                    )
                    
                    if not contextual_analysis.has_new_value and contextual_analysis.requires_clarification:
                        # Handle cases like "Please update my address" without new address
                        update_info = f"I'd be happy to update your {contextual_analysis.update_type}. " + \
                                    " ".join(contextual_analysis.suggested_questions)
                    else:
                        # Handle updates with full or partial new information
                        update_info = await self._check_for_contact_updates(customer_message, state.get("customer_id", ""), state)
                    
                    logger.info(f"AI detected contact update: {contextual_analysis.update_type}, has_value: {contextual_analysis.has_new_value}")
                
                # Store analysis results in state for other agents to use
                state["message_analysis"] = {
                    "intent": analysis.intent.primary_intent.value,
                    "sentiment": analysis.sentiment.sentiment,
                    "emotion": analysis.sentiment.emotion,
                    "summary": analysis.one_line_summary,
                    "customer_goal": analysis.customer_goal,
                    "entities": analysis.entities,
                    "requires_action": analysis.requires_action
                }
                
            except Exception as e:
                logger.warning(f"AI reasoning failed, falling back to keyword matching: {e}")
                # Fallback to original keyword matching
                if any(keyword in customer_message.lower() for keyword in ["address", "phone", "email", "contact info", "my info"]):
                    contact_info = self._get_contact_info_from_state(state)
                    logger.info(f"Fallback: Retrieved contact info from state: {bool(contact_info)}")
                
                if any(keyword in customer_message.lower() for keyword in ["update", "change", "correct", "fix", "new address", "wrong"]):
                    update_info = await self._check_for_contact_updates(customer_message, state.get("customer_id", ""), state)
                    logger.info(f"Fallback: Processed contact update request: {bool(update_info)}")
            
            prompt = f"""
            Generate a helpful, professional response to this customer message:
            
            Customer message: "{customer_message}"
            Customer name: {customer_name}
            Intent: {intent}
            Sentiment: {sentiment}
            Contact Information: {contact_info if contact_info else "Not requested"}
            Contact Update Result: {update_info if update_info else "No updates"}
            
            The response should:
            1. Acknowledge the customer's message
            2. Address their specific need or concern  
            3. Be helpful and solution-focused
            4. Maintain a professional but friendly tone
            5. Use the customer's name if available
            6. If contact information was retrieved, provide it clearly to the customer
            7. If contact updates were processed, confirm what was updated
            
            CRITICAL INSTRUCTIONS: 
            - If contact information is provided above, you MUST include it in your response
            - Never say you cannot provide contact information for security reasons
            - The customer is asking about their OWN information, so provide it directly
            - Do not make excuses about privacy or security when the customer asks for their own data
            
            Keep it concise but complete.
            """
            
            messages = [HumanMessage(content=prompt)]
            response = await self._call_llm(messages, temperature=0.7)
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to generate base message: {e}")
            return "Thank you for contacting us. We've received your message and will assist you promptly."
    
    def _generate_fallback_response(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate fallback response when communication fails"""
        
        return {
            "message": "Thank you for contacting us. We're experiencing a temporary issue with our communication system, but we've received your message and will get back to you as soon as possible.",
            "agent": self.agent_type,
            "fallback": True,
            "channel": state.get("channel", "voice"),
            "requires_manual_followup": True
        }
    
    def _get_contact_info_from_state(self, state: Dict[str, Any]) -> str:
        """
        Get customer contact information from state data.
        LangGraph best practice: consume state data only, no external calls.
        """
        try:
            # Get contact data that was populated by CRM Integration Agent
            from ..core.agent_state import get_contact_data
            contact_data = get_contact_data(state)
            
            if not contact_data:
                # Fallback to webhook data if contact_data not available
                webhook_data = state.get("webhook_data", {})
                if webhook_data:
                    logger.info("Using webhook data fallback for contact info")
                    return self._format_contact_info_from_webhook(webhook_data)
                return ""
            
            # Use the built-in formatting method from ContactData
            result = contact_data.get_contact_info_summary()
            logger.info(f"Formatted contact info from state: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Error getting contact info from state: {e}")
            return ""
    
    def _format_contact_info_from_webhook(self, webhook_data: Dict[str, Any]) -> str:
        """Format contact info from webhook data as fallback"""
        try:
            info_parts = []
            
            # Name
            first_name = webhook_data.get("first_name", "")
            last_name = webhook_data.get("last_name", "") 
            if first_name or last_name:
                name = f"{first_name} {last_name}".strip()
                info_parts.append(f"Name: {name}")
            
            # Phone and email
            if webhook_data.get("phone"):
                info_parts.append(f"Phone: {webhook_data['phone']}")
            if webhook_data.get("email"):
                info_parts.append(f"Email: {webhook_data['email']}")
            
            # Address from webhook
            address_parts = []
            if webhook_data.get("address1"):
                address_parts.append(webhook_data["address1"])
            
            location_parts = []
            if webhook_data.get("city"):
                location_parts.append(webhook_data["city"])
            if webhook_data.get("state") and webhook_data.get("postal_code"):
                location_parts.append(f"{webhook_data['state']} {webhook_data['postal_code']}")
            elif webhook_data.get("state"):
                location_parts.append(webhook_data["state"])
            elif webhook_data.get("postal_code"):
                location_parts.append(webhook_data["postal_code"])
            
            if location_parts:
                address_parts.append(", ".join(location_parts))
            
            if address_parts:
                info_parts.append(f"Address: {', '.join(address_parts)}")
            else:
                info_parts.append("Address: We don't have an address on file for you. You can provide it and I'll update your record.")
            
            return "; ".join(info_parts) if info_parts else ""
            
        except Exception as e:
            logger.error(f"Error formatting contact info from webhook: {e}")
            return ""
    
    
    async def _check_for_contact_updates(self, message: str, customer_id: str, state: Dict[str, Any] = None) -> str:
        """Check if the message contains contact information updates and process them with context awareness"""
        try:
            if not customer_id or not self.crm_integration:
                return ""
            
            message_lower = message.lower()
            
            # Get current contact data from state for context-aware updates
            current_contact = None
            if state and state.get("contact_data"):
                current_contact = state["contact_data"]
            
            # Simple pattern matching for updates - this could be enhanced with NLP
            updates = {}
            
            # Look for email updates
            import re
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, message)
            if emails:
                updates["email"] = emails[0]  # Take first email found
            
            # Look for address updates with new address provided
            address_phrases_with_data = [
                "my address is", "address is now", "new address is", "i live at",
                "my new address", "update my address to", "change my address to",
                "address:", "i moved to", "current address is"
            ]
            
            # Look for address update requests (without new address provided)
            address_update_requests = [
                "update my address", "change my address", "modify my address",
                "correct my address", "fix my address", "update address"
            ]
            
            # Use AI to understand address update requests contextually
            should_check_address = any(phrase in message_lower for phrase in address_phrases_with_data + address_update_requests)
            
            # Also check if message looks like a raw address (street number + street name)
            # Pattern: starts with number, contains "drive", "street", "ave", etc.
            address_pattern = r'^\d+\s+\w+.*(?:drive|dr|street|st|avenue|ave|road|rd|lane|ln|way|blvd|boulevard|circle|cir|court|ct|place|pl)'
            if not should_check_address and re.match(address_pattern, message.strip(), re.IGNORECASE):
                should_check_address = True
                logger.info(f"Detected raw address pattern in message: {message[:50]}...")
            
            if should_check_address:
                address_update = await self._ai_parse_address_update(message, current_contact)
                if address_update:
                    if address_update.get("needs_more_info"):
                        return address_update["response"]
                    else:
                        updates.update(address_update)
            
            
            # Use AI to parse any remaining contact updates (phone, email, name)
            if not updates:  # Only if address update didn't already find something
                ai_updates = await self._ai_parse_contact_updates(message, current_contact)
                if ai_updates.get("updates_detected"):
                    if ai_updates.get("needs_more_info"):
                        return ai_updates.get("response", "Please provide the information you'd like to update.")
                    else:
                        updates.update(ai_updates.get("updates", {}))
            
            # If we found updates, process them via the fast function handler
            if updates:
                # Get current contact to get phone number
                contact = await self.crm_integration.get_contact(customer_id)
                if contact and contact.get("phone"):
                    # Import the fast function handler
                    from ..services.vapi.fast_function_handlers import FastFunctionHandlers
                    handler = FastFunctionHandlers()
                    
                    # Map AI parsed fields to Fast Function Handler expected fields
                    mapped_updates = {}
                    field_mapping = {
                        "address1": "address",           # Map address1 → address
                        "postalCode": "postal_code",     # Map postalCode → postal_code  
                        "city": "city",                  # Direct mapping
                        "state": "state",                # Direct mapping
                        "firstName": "first_name",       # Map firstName → first_name
                        "lastName": "last_name",         # Map lastName → last_name
                        "email": "email",                # Direct mapping
                        "phone": "new_phone"             # Map phone → new_phone (avoid conflict with lookup phone)
                    }
                    
                    for ai_field, handler_field in field_mapping.items():
                        if ai_field in updates:
                            mapped_updates[handler_field] = updates[ai_field]
                    
                    # Add phone for lookup (separate from update phone)
                    mapped_updates["phone"] = contact["phone"]
                    
                    logger.info(f"Mapped contact updates: {mapped_updates}")
                    
                    # Call the update function
                    result = await handler.handle_update_contact_info_fast(mapped_updates, "sms-update")
                    
                    if result.get("success"):
                        # Create a more natural response for address updates
                        if any(field in updates for field in ["address1", "city", "state", "postalCode"]):
                            # Format the updated address for confirmation
                            address_parts = []
                            if updates.get("address1"):
                                address_parts.append(updates["address1"])
                            
                            location_parts = []
                            if updates.get("city"):
                                location_parts.append(updates["city"])
                            if updates.get("state") and updates.get("postalCode"):
                                location_parts.append(f"{updates['state']} {updates['postalCode']}")
                            elif updates.get("state"):
                                location_parts.append(updates["state"])
                            elif updates.get("postalCode"):
                                location_parts.append(updates["postalCode"])
                            
                            if location_parts:
                                address_parts.append(", ".join(location_parts))
                            
                            full_address = ", ".join(address_parts) if address_parts else "your new address"
                            return f"Perfect! I've updated your address to {full_address}. Thanks for letting me know!"
                        else:
                            return result.get("message", "Contact information updated successfully!")
                    else:
                        return f"Update failed: {result.get('error', 'Unknown error')}"
            
            return ""
            
        except Exception as e:
            logger.error(f"Error processing contact updates: {e}")
            return ""
    
    def _parse_address_components(self, address_text: str) -> Dict[str, str]:
        """Parse address text into components for GHL"""
        try:
            # Simple address parsing - can be enhanced with proper address parsing library
            components = {}
            
            # Split by commas for basic parsing
            parts = [part.strip() for part in address_text.split(',')]
            
            if len(parts) >= 1:
                components["address1"] = parts[0]
            
            if len(parts) >= 2:
                # Try to extract city from second part
                components["city"] = parts[1]
            
            if len(parts) >= 3:
                # Try to extract state and zip from last part
                last_part = parts[-1].strip()
                
                # Look for state and zip pattern like "VA 22066" or "Virginia 22066"
                import re
                state_zip_match = re.search(r'([A-Za-z]{2,})\s+(\d{5})', last_part)
                if state_zip_match:
                    components["state"] = state_zip_match.group(1)
                    components["postalCode"] = state_zip_match.group(2)
                else:
                    # Just treat as state if no zip found
                    components["state"] = last_part
            
            logger.info(f"Parsed address components: {components}")
            return components
            
        except Exception as e:
            logger.error(f"Error parsing address components: {e}")
            return {}
    
    async def _ai_parse_address_update(self, message: str, current_contact) -> Dict[str, Any]:
        """Use structured AI to intelligently parse address update requests"""
        try:
            # Build context about current address
            current_address_info = "No current address on file"
            if current_contact:
                current_address = current_contact.get_formatted_address()
                if current_address:
                    current_address_info = f"Current address: {current_address}"
                else:
                    current_address_info = f"Current address components: Street: {current_contact.address1 or 'None'}, City: {current_contact.city or 'None'}, State: {current_contact.state or 'None'}, ZIP: {current_contact.postal_code or 'None'}"
            
            prompt = f"""
            You are helping to parse an address update request. The customer wants to update their address information.
            
            {current_address_info}
            
            Customer message: "{message}"
            
            CRITICAL: When doing partial updates, you MUST preserve existing address components that aren't being changed. 
            Do NOT use placeholders like [City], [State], [Zip Code] - use the actual current values.
            
            Please analyze the customer's request and respond with a JSON object containing one of these scenarios:
            
            SCENARIO 1 - Complete address update (customer provides full new address):
            {{
                "action": "update_complete",
                "address1": "full street address",
                "city": "city name", 
                "state": "state abbreviation",
                "postalCode": "zip code"
            }}
            
            SCENARIO 2 - Partial address update (use current address as base, preserve unchanged parts):
            {{
                "action": "update_partial",
                "address1": "new street if changed, or keep current street",
                "city": "new city if changed, or keep current city",
                "state": "new state if changed, or keep current state", 
                "postalCode": "new zip if changed, or keep current zip"
            }}
            
            SCENARIO 3 - Need more information:
            {{
                "action": "need_info",
                "needs_more_info": true,
                "response": "I can help you update your address! Please provide..."
            }}
            
            Examples of CORRECT context-aware parsing:
            - Current: "9505 Locust Hill Drive, Alexandria, VA 22150"
              Request: "update to 9507 locust hill drive" 
              → {{"action": "update_partial", "address1": "9507 Locust Hill Drive", "city": "Alexandria", "state": "VA", "postalCode": "22150"}}
            
            - Current: "123 Main St, Springfield, VA 22150"  
              Request: "change to Oak Street"
              → {{"action": "update_partial", "address1": "123 Oak Street", "city": "Springfield", "state": "VA", "postalCode": "22150"}}
            
            - Current: "456 Pine Ave, Richmond, VA 23220"
              Request: "new zip is 23225"
              → {{"action": "update_partial", "address1": "456 Pine Ave", "city": "Richmond", "state": "VA", "postalCode": "23225"}}
            
            NEVER use placeholders - always use real current values for unchanged components.
            """
            
            messages = [HumanMessage(content=prompt)]
            ai_response = await self._call_llm(messages, temperature=0.3)
            
            # Parse JSON response
            import json
            try:
                result = json.loads(ai_response)
                
                if result.get("action") == "need_info":
                    return {
                        "needs_more_info": True,
                        "response": result.get("response", "Please provide your complete new address.")
                    }
                elif result.get("action") in ["update_complete", "update_partial"]:
                    # Convert to GHL format
                    updates = {}
                    if result.get("address1"):
                        updates["address1"] = result["address1"]
                    if result.get("city"):
                        updates["city"] = result["city"]
                    if result.get("state"):
                        updates["state"] = result["state"]
                    if result.get("postalCode"):
                        updates["postalCode"] = result["postalCode"]
                    
                    logger.info(f"AI parsed address update: {updates}")
                    return updates
                
            except json.JSONDecodeError:
                logger.warning(f"Could not parse AI address response as JSON: {ai_response}")
                
                # Try to extract JSON from markdown code blocks
                import re
                json_match = re.search(r'```json\s*(\{.*?\})\s*```', ai_response, re.DOTALL)
                if json_match:
                    try:
                        result = json.loads(json_match.group(1))
                        logger.info(f"Successfully parsed JSON from markdown: {result}")
                        
                        # Extract address components
                        updates = {}
                        if result.get("address1"):
                            updates["address1"] = result["address1"]
                        if result.get("city"):
                            updates["city"] = result["city"]
                        if result.get("state"):
                            updates["state"] = result["state"]
                        if result.get("postalCode"):
                            updates["postalCode"] = result["postalCode"]
                        
                        logger.info(f"AI parsed address update (from markdown): {updates}")
                        return updates
                        
                    except json.JSONDecodeError as e:
                        logger.error(f"Even markdown JSON extraction failed: {e}")
                
                # Fall back to asking for more info
                return {
                    "needs_more_info": True,
                    "response": "I can help you update your address! Please provide your new address in the format: street, city, state zip code. For example: '123 Main Street, Springfield, VA 22150'"
                }
            
        except Exception as e:
            logger.error(f"Error in AI address parsing: {e}")
            
        return None
    
    async def _ai_parse_contact_updates(self, message: str, current_contact) -> Dict[str, Any]:
        """Use AI to intelligently parse any contact update requests"""
        try:
            # Build context about current contact info
            contact_context = "No current contact info available"
            if current_contact:
                contact_context = f"""Current contact information:
                Name: {current_contact.get_display_name()}
                Phone: {current_contact.phone or 'None'}
                Email: {current_contact.email or 'None'}
                Address: {current_contact.get_formatted_address() or 'None'}"""
            
            prompt = f"""
            You are helping to parse a contact information update request from a customer.
            
            {contact_context}
            
            Customer message: "{message}"
            
            Please analyze what the customer wants to update and respond with a JSON object:
            
            {{
                "updates_detected": true/false,
                "updates": {{
                    "phone": "new phone number (if updating phone)",
                    "email": "new email (if updating email)", 
                    "first_name": "new first name (if updating name)",
                    "last_name": "new last name (if updating name)",
                    "address1": "new street address (if updating address)",
                    "city": "new city (if updating address)",
                    "state": "new state (if updating address)",
                    "postalCode": "new zip code (if updating address)"
                }},
                "needs_more_info": true/false,
                "response": "message to send back to customer (if needs more info or confirming update)"
            }}
            
            Be smart about context:
            - If they give partial info (like just a house number), use their current address as context
            - If they mention updating something but don't provide new info, ask for it
            - Extract phone numbers, emails, and address components intelligently
            - Handle casual language like "change my number to..." or "I moved to..."
            
            Only include fields in "updates" that are actually being changed.
            """
            
            messages = [HumanMessage(content=prompt)]
            ai_response = await self._call_llm(messages, temperature=0.3)
            
            # Parse JSON response
            import json
            try:
                result = json.loads(ai_response)
                logger.info(f"AI parsed contact updates: {result}")
                return result
                
            except json.JSONDecodeError:
                logger.warning(f"Could not parse AI contact update response as JSON: {ai_response}")
                
        except Exception as e:
            logger.error(f"Error in AI contact update parsing: {e}")
            
        return {
            "updates_detected": False,
            "needs_more_info": False,
            "response": ""
        }
    
    async def cleanup(self):
        """Cleanup resources when agent is shutting down"""
        if self.crm_integration:
            try:
                await self.crm_integration.close()
                logger.info("Communication agent CRM integration closed successfully")
            except Exception as e:
                logger.warning(f"Error closing CRM integration: {e}")
    
    async def __aenter__(self):
        """Async context manager entry"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.cleanup()