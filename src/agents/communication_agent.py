"""
Communication Agent - Handles multi-channel communication including SMS, email, and chat.
"""
import logging
import time
from typing import Any, Dict, List, Optional

import aiohttp
from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent
from ..core.config import get_settings
from ..core.crm_config import get_crm_config, CRMIntegrationFactory

logger = logging.getLogger(__name__)


class CommunicationAgent(BaseAgent):
    """Agent responsible for managing multi-channel communications"""
    
    def __init__(self, industry_name: str = "plumbing", client_id: str = "tennessee_standard"):
        super().__init__("communication_agent")
        self.settings = get_settings()
        self.industry_name = industry_name
        self.client_id = client_id
        
        # Initialize CRM integration for messaging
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
2. Maintain context across channel switches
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
            
            logger.info(f"Communication processing completed for customer {state['customer_id']}")
            return self._update_state(state, updates)
            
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
        
        # Close GHL connection
        try:
            await self.crm_integration.close()
        except:
            pass  # Non-critical cleanup error
        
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
            
            # Close GHL connection
            await self.crm_integration.close()
            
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
            
            # Check if customer is asking for their contact information or wants to update it
            contact_info = ""
            update_info = ""
            
            # Check for contact info requests
            if any(keyword in customer_message.lower() for keyword in ["address", "phone", "email", "contact info", "my info"]):
                contact_info = await self._get_customer_contact_info(state.get("customer_id", ""), state)
                logger.info(f"Retrieved contact info for user request: {bool(contact_info)}")
            
            # Check for contact update requests
            if any(keyword in customer_message.lower() for keyword in ["update", "change", "correct", "fix", "new address", "wrong"]):
                update_info = await self._check_for_contact_updates(customer_message, state.get("customer_id", ""))
                logger.info(f"Processed contact update request: {bool(update_info)}")
            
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
    
    async def _get_customer_contact_info(self, customer_id: str, state: Dict[str, Any] = None) -> str:
        """Retrieve customer contact information from GHL or webhook data"""
        try:
            if not customer_id:
                return ""
            
            contact = None
            
            # Try to get contact information from GHL first
            if self.crm_integration:
                try:
                    # Ensure authentication before making API calls
                    auth_success = await self.crm_integration.authenticate()
                    if auth_success:
                        contact = await self.crm_integration.get_contact(customer_id)
                    else:
                        logger.warning("GHL authentication failed in Communication Agent")
                        contact = None
                except Exception as e:
                    logger.warning(f"GHL contact lookup failed: {e}")
                    contact = None
            
            # If GHL lookup failed, try to use webhook data as fallback
            if not contact and state:
                webhook_data = state.get("webhook_data", {})
                if webhook_data:
                    # Extract contact info from webhook - check both direct fields and nested location
                    location_data = webhook_data.get("location", {})
                    contact = {
                        "firstName": webhook_data.get("first_name", ""),
                        "lastName": webhook_data.get("last_name", ""),
                        "email": webhook_data.get("email", ""),
                        "phone": webhook_data.get("phone", ""),
                        "address1": location_data.get("address", ""),
                        "city": location_data.get("city", ""),
                        "state": location_data.get("state", ""),
                        "postalCode": location_data.get("postalCode", "")
                    }
                    logger.info(f"Using webhook data as fallback for contact info. Location data: {location_data}")
                    logger.info(f"Extracted contact data: {contact}")
                    
                    # Also check customer_data in state for additional info
                    customer_data = state.get("customer_data", {})
                    if customer_data:
                        contact.update({
                            "firstName": contact.get("firstName") or customer_data.get("first_name", ""),
                            "lastName": contact.get("lastName") or customer_data.get("last_name", ""),
                            "email": contact.get("email") or customer_data.get("email", ""),
                            "phone": contact.get("phone") or customer_data.get("phone", "")
                        })
                        logger.info(f"Updated contact with customer_data: {contact}")
            
            if not contact:
                return ""
            
            # Format contact information for display
            info_parts = []
            
            if contact.get("firstName") or contact.get("lastName"):
                name = f"{contact.get('firstName', '')} {contact.get('lastName', '')}".strip()
                info_parts.append(f"Name: {name}")
            
            if contact.get("phone"):
                info_parts.append(f"Phone: {contact.get('phone')}")
            
            if contact.get("email"):
                info_parts.append(f"Email: {contact.get('email')}")
            
            # Get address from GHL contact
            address = self._format_address_from_contact(contact)
            if address:
                info_parts.append(f"Address: {address}")
            else:
                info_parts.append("Address: We don't have an address on file for you. You can provide it and I'll update your record.")
            
            result = "; ".join(info_parts) if info_parts else ""
            logger.info(f"Formatted contact info result: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Error retrieving customer contact info: {e}")
            return ""
    
    def _format_address_from_contact(self, contact: Dict[str, Any]) -> str:
        """Format address from GHL contact data"""
        try:
            address_parts = []
            
            # Check various address fields that GHL might use
            address1 = contact.get("address1", contact.get("address", ""))
            if address1:
                address_parts.append(address1)
            
            city = contact.get("city", "")
            state = contact.get("state", "")
            zip_code = contact.get("postalCode", contact.get("zipCode", ""))
            
            if city or state or zip_code:
                # Build location string with proper formatting
                location_parts = []
                if city:
                    location_parts.append(city)
                if state and zip_code:
                    location_parts.append(f"{state} {zip_code}")
                elif state:
                    location_parts.append(state)
                elif zip_code:
                    location_parts.append(zip_code)
                
                if location_parts:
                    location = ", ".join(location_parts)
                    address_parts.append(location)
            
            return ", ".join(address_parts)
            
        except Exception as e:
            logger.error(f"Error formatting address: {e}")
            return ""
    
    async def _check_for_contact_updates(self, message: str, customer_id: str) -> str:
        """Check if the message contains contact information updates and process them"""
        try:
            if not customer_id or not self.crm_integration:
                return ""
            
            message_lower = message.lower()
            
            # Simple pattern matching for updates - this could be enhanced with NLP
            updates = {}
            
            # Look for email updates
            import re
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, message)
            if emails:
                updates["email"] = emails[0]  # Take first email found
            
            # Look for address updates (enhanced patterns)
            address_phrases = [
                "my address is", "address is now", "new address is", "i live at",
                "my new address", "update my address to", "change my address to",
                "address:", "i moved to", "current address is"
            ]
            
            if any(phrase in message_lower for phrase in address_phrases):
                # Extract address after these phrases
                for phrase in address_phrases:
                    if phrase in message_lower:
                        address_start = message_lower.find(phrase) + len(phrase)
                        # Extract until end of sentence or message
                        address_text = message[address_start:].strip()
                        if "." in address_text:
                            address_text = address_text.split(".")[0]
                        if address_text:
                            # Try to parse address components
                            parsed_address = self._parse_address_components(address_text.strip())
                            if parsed_address:
                                updates.update(parsed_address)
                            else:
                                updates["address"] = address_text.strip()
                        break
            
            # Look for name updates
            if any(phrase in message_lower for phrase in ["my name is", "call me", "name is now"]):
                for phrase in ["my name is", "call me", "name is now"]:
                    if phrase in message_lower:
                        name_start = message_lower.find(phrase) + len(phrase)
                        name_text = message[name_start:].strip()
                        if "." in name_text:
                            name_text = name_text.split(".")[0]
                        if " " in name_text.strip():
                            # Split into first and last name
                            parts = name_text.strip().split()
                            updates["first_name"] = parts[0]
                            if len(parts) > 1:
                                updates["last_name"] = " ".join(parts[1:])
                        elif name_text.strip():
                            updates["first_name"] = name_text.strip()
                        break
            
            # If we found updates, process them via the fast function handler
            if updates:
                # Get current contact to get phone number
                contact = await self.crm_integration.get_contact(customer_id)
                if contact and contact.get("phone"):
                    # Import the fast function handler
                    from ..services.vapi.fast_function_handlers import FastFunctionHandlers
                    handler = FastFunctionHandlers()
                    
                    # Add phone to updates for lookup
                    updates["phone"] = contact["phone"]
                    
                    # Call the update function
                    result = await handler.handle_update_contact_info_fast(updates, "sms-update")
                    
                    if result.get("success"):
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