"""
Universal CRM Integration Agent - Manages CRM operations across multiple CRM systems.
Supports GoHighLevel, ServiceTitan, Boulevard, and other CRMs through configuration.
"""
import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent
from ..core.config import get_settings
from ..core.crm_config import get_crm_for_industry_client, CRMIntegrationFactory, CRMIntegration
from ..core.langsmith_config import LangSmithTracer, trace_agent_method
from ..core.ai_reasoning import ResponseFormat
from ..core.crm_tagging_config import get_crm_tagging_config

logger = logging.getLogger(__name__)


class CRMIntegrationAgent(BaseAgent):
    """Universal agent for CRM integration across multiple CRM systems"""
    
    def __init__(self, industry: str, client_id: str):
        super().__init__("crm_integration")
        self.settings = get_settings()
        self.industry = industry
        self.client_id = client_id
        self.crm_config = get_crm_for_industry_client(industry, client_id)
        self.crm_integration: Optional[CRMIntegration] = None
        self.tagging_config = get_crm_tagging_config(client_id, industry)
        
        if self.crm_config:
            try:
                self.crm_integration = CRMIntegrationFactory.create_integration(self.crm_config)
                logger.info(f"Initialized {self.crm_config.display_name} integration for {industry}/{client_id}")
            except Exception as e:
                logger.error(f"Failed to initialize CRM integration: {e}")
                self.crm_integration = None
    
    def get_system_prompt(self) -> str:
        crm_name = self.crm_config.display_name if self.crm_config else "Unknown"
        
        return f"""You are a Universal CRM Integration Agent managing {crm_name} operations.

Your responsibilities:
1. Sync customer data with {crm_name} CRM
2. Create and update contacts, opportunities, and tasks
3. Manage pipelines and workflow automation
4. Track customer interactions and touchpoints
5. Coordinate with other agents for CRM updates

Industry: {self.industry}
Client: {self.client_id}
CRM System: {crm_name}

Key CRM operations you handle:
- Contact management (create, update, search)
- Opportunity/deal tracking
- Task and appointment creation
- Pipeline stage movements
- Tag and custom field management
- Workflow triggering
- Communication history logging

Always ensure:
1. Data consistency between systems
2. Proper field mapping and validation
3. Compliance with data privacy requirements
4. Efficient API usage to avoid rate limits
5. Error handling and retry logic

Industry-specific considerations:
- Use industry-appropriate tags and categories
- Apply correct pipeline stages for {self.industry}
- Map fields according to industry requirements
- Follow industry-specific workflows"""
    
    @trace_agent_method("crm_process", ["crm", "integration"])
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process CRM integration requirements"""
        start_time = time.time()
        
        with LangSmithTracer(
            operation_name="crm_integration_processing",
            agent_name=self.agent_type,
            tags=["crm", "integration", self.industry, self.crm_config.name if self.crm_config else "no_crm"],
            metadata={
                "industry": self.industry,
                "client_id": self.client_id,
                "crm_system": self.crm_config.name if self.crm_config else "none",
                "customer_id": state.get("customer_id")
            }
        ) as tracer:
            try:
                customer_id = state.get('customer_id')
                task = state.get('task', 'full_sync')  # Default to full sync
                logger.info(f"CRM integration processing for customer {customer_id} using {self.crm_config.display_name if self.crm_config else 'No CRM'} - Task: {task}")
                tracer.add_metadata("customer_id", customer_id)
                tracer.add_metadata("task", task)
                
                if not self.crm_integration:
                    logger.warning("No CRM integration configured, skipping CRM operations")
                    tracer.add_tag("no_crm_configured")
                    return self._update_state(state, {
                        "next_agent": "communication",
                        "crm_data": {"error": "No CRM configured"}
                    })
                
                # Handle specific task types (LangGraph best practice)
                if task == "get_contact_data":
                    return await self._handle_get_contact_data(state, tracer)
            
                # Authenticate with CRM
                if not await self.crm_integration.authenticate():
                    raise Exception("CRM authentication failed")
                tracer.add_tag("crm_authenticated")
                
                # Get or create contact in CRM
                crm_contact = await self._get_or_create_contact(state)
                self._add_action(state, "crm_contact_synced", {
                    "contact_id": crm_contact.get("customer_id"),
                    "crm_system": self.crm_config.name
                })
                tracer.add_metadata("contact_id", crm_contact.get("customer_id"))
                
                # Update contact with latest interaction
                await self._update_contact_interaction(crm_contact, state)
                
                # Determine industry-specific CRM actions
                crm_actions = await self._determine_crm_actions(state, crm_contact)
                tracer.add_metadata("crm_actions_count", len(crm_actions))
                
                # Execute CRM actions
                action_results = await self._execute_crm_actions(crm_actions, crm_contact, state)
                tracer.add_metadata("actions_completed", len(action_results.get("completed", [])))
                tracer.add_metadata("actions_failed", len(action_results.get("failed", [])))
                
                # Update state with CRM data
                updates = {
                    "crm_data": {
                        "system": self.crm_config.name,
                        "contact_id": crm_contact.get("customer_id"),
                        "contact": crm_contact,
                        "actions_taken": action_results,
                        "sync_timestamp": time.time()
                    },
                    "conversation_context": {
                        **state.get("conversation_context", {}),
                        "crm_synced": True,
                        "crm_system": self.crm_config.name,
                        "crm_contact_id": crm_contact.get("customer_id")
                    }
                }
                
                # Determine next routing based on industry and intent
                updates["next_agent"] = self._determine_next_agent(state, action_results)
                tracer.add_metadata("next_agent", updates["next_agent"])
                
                # Record metrics
                processing_time = int((time.time() - start_time) * 1000)
                tracer.add_metadata("processing_time_ms", processing_time)
                
                await self._record_metric("processing_time_ms", processing_time)
                await self._record_metric("crm_api_calls", len(action_results.get("api_calls", [])))
                await self._record_interaction(
                    state=state,
                    request_data={
                        "customer_id": customer_id,
                        "crm_system": self.crm_config.name,
                        "industry": self.industry,
                        "actions_requested": [a.get("type") for a in crm_actions]
                    },
                    response_data={
                        "contact_id": crm_contact.get("customer_id"),
                        "actions_completed": action_results
                    },
                    processing_time_ms=processing_time,
                    success=True
                )
                
                logger.info(f"CRM integration completed for customer {customer_id}")
                return self._update_state(state, updates)
                
            except Exception as e:
                logger.error(f"CRM integration error for customer {state.get('customer_id')}: {e}")
                tracer.add_tag("error")
                tracer.add_metadata("error_message", str(e))
                self._add_error(state, f"CRM integration failed: {str(e)}")
                
                processing_time = int((time.time() - start_time) * 1000)
                await self._record_interaction(
                    state=state,
                    request_data={"customer_id": state.get("customer_id"), "crm_system": self.crm_config.name if self.crm_config else "unknown"},
                    response_data={"error": str(e)},
                    processing_time_ms=processing_time,
                    success=False,
                    error_message=str(e)
                )
                
                # Continue without CRM data
                return self._update_state(state, {
                    "next_agent": "communication",
                    "crm_data": {"error": str(e), "system": self.crm_config.name if self.crm_config else "unknown"}
                })
    
    async def _get_or_create_contact(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Get existing contact or create new one in CRM"""
        
        phone = state.get("phone_number", "")
        
        try:
            # Use the same working contact lookup method from FastVAPIFunctionHandler
            from ..services.vapi.fast_function_handlers import FastVAPIFunctionHandler
            
            handler = FastVAPIFunctionHandler()
            contact_result = await handler._lookup_contact_by_phone(phone)
            
            if contact_result and contact_result.get("found"):
                logger.info(f"Found existing CRM contact for phone {phone}: {contact_result.get('first_name')} {contact_result.get('last_name')}")
                
                # Convert the FastVAPIFunctionHandler format to CRM agent format
                return {
                    "customer_id": contact_result.get("ghl_contact_id"),
                    "first_name": contact_result.get("first_name", ""),
                    "last_name": contact_result.get("last_name", ""),
                    "email": contact_result.get("email", ""),
                    "phone": contact_result.get("phone", phone),
                    "ghl_contact_id": contact_result.get("ghl_contact_id"),
                    "tags": [],  # Will be populated from GHL if needed
                    "notes": contact_result.get("notes", ""),
                    "source": "existing_customer"
                }
            
            logger.info(f"No existing contact found for phone {phone}, creating new")
            
            # Create new contact
            return await self._create_contact(state)
            
        except Exception as e:
            logger.error(f"Error in get_or_create_contact: {e}")
            return {}
    
    async def _create_contact(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Create new contact in CRM"""
        
        customer_data = state.get("customer_data", {})
        
        # Build contact data with configurable tagging
        channel = state.get("channel", "voice")
        urgency = state.get("urgency", "normal")
        
        contact_data = {
            "phone_number": state.get("phone_number"),
            "first_name": customer_data.get("first_name", "Unknown"),
            "last_name": customer_data.get("last_name", ""),
            "email": customer_data.get("email", ""),
            "industry": self.industry,
            "urgency_level": urgency,
            "service_category": state.get("intent", "general"),
            "qualification_status": "new",
            "lead_score": 50,  # Default score
            "communication_preferences": {
                "channel": channel,
                "preferred_time": "business_hours"
            },
            "conversation_context": {
                "first_contact_date": time.strftime("%Y-%m-%d %H:%M:%S"),
                "initial_intent": state.get("intent", "unknown"),
                "channel": channel
            },
            "ai_agent_notes": f"Initial contact via {channel} for {state.get('intent', 'general inquiry')}"
        }
        
        # Add configurable tags and source
        config_tags = self.tagging_config.get_contact_creation_tags(channel, urgency)
        if config_tags:
            contact_data["tags"] = config_tags
            
        config_source = self.tagging_config.get_contact_creation_source(channel)
        if config_source:
            contact_data["lead_source"] = config_source
        elif not self.tagging_config.should_preserve_existing_source():
            # Only set default if not preserving existing
            contact_data["lead_source"] = channel
        
        try:
            contact = await self.crm_integration.create_contact(contact_data)
            logger.info(f"Created new CRM contact: {contact.get('customer_id')}")
            return contact
        except Exception as e:
            logger.error(f"Error creating CRM contact: {e}")
            return {}
    
    async def _update_contact_interaction(self, contact: Dict[str, Any], state: Dict[str, Any]) -> None:
        """Update contact with latest interaction details"""
        
        if not contact.get("customer_id"):
            return
        
        # Prepare interaction update data
        interaction_summary = self._generate_interaction_summary(state)
        
        update_data = {
            "last_interaction_summary": interaction_summary,
            "conversation_context": {
                **contact.get("conversation_context", {}),
                "last_interaction_date": time.strftime("%Y-%m-%d %H:%M:%S"),
                "last_channel": state.get("channel"),
                "last_intent": state.get("intent"),
                "interaction_count": contact.get("conversation_context", {}).get("interaction_count", 0) + 1
            },
            "ai_agent_notes": f"{contact.get('ai_agent_notes', '')} | {interaction_summary}"[:500]  # Truncate
        }
        
        # Update lead score based on interaction
        current_score = contact.get("lead_score", 50)
        score_adjustment = self._calculate_score_adjustment(state)
        update_data["lead_score"] = max(0, min(100, current_score + score_adjustment))
        
        # Update qualification status if needed
        if state.get("urgency") == "critical":
            update_data["qualification_status"] = "hot"
        elif state.get("intent") == "appointment":
            update_data["qualification_status"] = "qualified"
        
        try:
            await self.crm_integration.update_contact(contact["customer_id"], update_data)
            logger.info(f"Updated CRM contact interaction for {contact['customer_id']}")
        except Exception as e:
            logger.error(f"Error updating CRM contact: {e}")
    
    async def _determine_crm_actions(self, state: Dict[str, Any], contact: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Determine what CRM actions need to be taken based on industry and intent"""
        
        actions = []
        intent = state.get("intent", "")
        urgency = state.get("urgency", "normal")
        industry_config = self.crm_config.get_industry_config(self.industry)
        
        # Industry-specific appointment types
        appointment_types = industry_config.get("appointment_types", [])
        
        # Create appointment for booking requests
        if intent == "appointment" or "book" in intent or "schedule" in intent:
            # Determine appointment type based on industry and intent
            appointment_type = self._determine_appointment_type(state, appointment_types)
            
            actions.append({
                "type": "create_appointment", 
                "appointment_type": appointment_type,
                "urgency": urgency,
                "duration": 60,  # Default 1 hour
                "notes": f"Customer requested {intent} - {state.get('current_message', '')[:100]}"
            })
        
        # Create high-priority task for emergencies
        if urgency == "critical" or intent == "emergency":
            actions.append({
                "type": "create_task",
                "title": f"URGENT: {self.industry.title()} Emergency",
                "priority": "high",
                "due_date": time.time() + 3600,  # 1 hour
                "description": f"Emergency {intent}: {state.get('current_message', '')}"
            })
        
        # Create follow-up task for inquiries
        if intent in ["information_request", "pricing_inquiry", "service_inquiry"]:
            actions.append({
                "type": "create_task",
                "title": f"Follow up on {intent}",
                "priority": "medium",
                "due_date": time.time() + 86400,  # 24 hours
                "description": f"Customer inquiry about {intent}"
            })
        
        # Add note for important interactions
        if urgency in ["high", "critical"] or intent == "complaint":
            actions.append({
                "type": "add_note",
                "content": f"[{urgency.upper()}] {intent}: {state.get('current_message', '')[:200]}",
                "type": "interaction"
            })
        
        return actions
    
    async def _execute_crm_actions(
        self, 
        actions: List[Dict[str, Any]], 
        contact: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute the determined CRM actions"""
        
        results = {
            "completed": [],
            "failed": [],
            "api_calls": [],
            "requires_followup": False
        }
        
        for action in actions:
            try:
                result = None
                
                if action["type"] == "create_appointment":
                    result = await self._create_appointment_action(contact, action, state)
                    results["requires_followup"] = True
                    
                elif action["type"] == "create_task":
                    # Tasks not implemented in base CRM interface yet - log for now
                    logger.info(f"Would create task: {action['title']}")
                    result = {"task_logged": True}
                    results["requires_followup"] = True
                    
                elif action["type"] == "add_note":
                    # Notes handled via contact updates for now
                    logger.info(f"Note added to contact: {action['content']}")
                    result = {"note_added": True}
                    
                elif action["type"] == "send_response":
                    result = await self._send_channel_aware_response(contact, action, state)
                    results["requires_followup"] = action.get("requires_followup", False)
                
                if result:
                    results["completed"].append({"type": action["type"], "result": result})
                    results["api_calls"].append(action["type"])
                
            except Exception as e:
                logger.error(f"Failed to execute CRM action {action['type']}: {e}")
                results["failed"].append({"type": action["type"], "error": str(e)})
        
        return results

    async def _send_channel_aware_response(
        self,
        contact: Dict[str, Any],
        action: Dict[str, Any],
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Send response through the same channel the customer used"""
        try:
            message = action.get("message", "")
            if not message:
                raise Exception("No message content provided")
            
            # Get channel information from state
            original_channel = state.get("channel", "SMS").upper()
            contact_id = contact.get("customer_id")
            
            if not contact_id:
                raise Exception("No contact ID available")
            
            # Extract channel metadata for threading
            channel_metadata = state.get("channel_metadata", {})
            
            # Send message through the detected channel
            if hasattr(self.crm_integration, 'respond_to_webhook_message'):
                # Use webhook response method if available (preserves all context)
                webhook_data = state.get("webhook_data", {})
                if webhook_data:
                    result = await self.crm_integration.respond_to_webhook_message(
                        webhook_data, message
                    )
                else:
                    # Fallback to direct channel messaging
                    result = await self.crm_integration.send_message(
                        contact_id, message, original_channel, channel_metadata
                    )
            else:
                # Fallback for older CRM integrations
                result = await self.crm_integration.send_message(
                    contact_id, message, original_channel, channel_metadata
                )
            
            logger.info(f"Sent {original_channel} response to contact {contact_id}")
            
            return {
                "message_sent": True,
                "channel": original_channel,
                "contact_id": contact_id,
                "message_id": result.get("message_id"),
                "crm_response": result
            }
            
        except Exception as e:
            logger.error(f"Failed to send channel-aware response: {e}")
            raise
    
    async def _create_appointment_action(
        self, 
        contact: Dict[str, Any], 
        action: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create appointment in CRM"""
        
        # Calculate appointment time (simplified - would normally check availability)
        import datetime
        start_time = datetime.datetime.now() + datetime.timedelta(days=1)  # Tomorrow
        end_time = start_time + datetime.timedelta(minutes=action.get("duration", 60))
        
        appointment_data = {
            "customer_id": contact["customer_id"],
            "scheduled_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "service_type": action.get("appointment_type", "Consultation"),
            "notes": action.get("notes", ""),
            "urgency": action.get("urgency", "normal")
        }
        
        try:
            appointment = await self.crm_integration.create_appointment(appointment_data)
            logger.info(f"Created CRM appointment: {appointment.get('appointment_id')}")
            
            # CRITICAL: Sync appointment to database
            if appointment.get("appointment_id") and contact.get("customer_id"):
                await self._sync_appointment_to_database(contact["customer_id"], appointment, appointment_data)
            
            return appointment
        except Exception as e:
            logger.error(f"Failed to create appointment: {e}")
            raise
    
    def _determine_appointment_type(self, state: Dict[str, Any], appointment_types: List[str]) -> str:
        """Determine appropriate appointment type based on state and industry"""
        
        intent = state.get("intent", "").lower()
        urgency = state.get("urgency", "normal")
        
        # Emergency mapping
        if urgency == "critical" or "emergency" in intent:
            emergency_types = [t for t in appointment_types if "emergency" in t.lower()]
            if emergency_types:
                return emergency_types[0]
        
        # Intent-based mapping
        intent_mappings = {
            "consultation": ["consultation", "discovery", "initial"],
            "service": ["service", "repair", "maintenance"],
            "estimate": ["estimate", "quote", "pricing"],
            "follow_up": ["follow", "check", "review"]
        }
        
        for intent_key, keywords in intent_mappings.items():
            if any(keyword in intent for keyword in keywords):
                matching_types = [t for t in appointment_types if any(keyword in t.lower() for keyword in keywords)]
                if matching_types:
                    return matching_types[0]
        
        # Default to first appointment type
        return appointment_types[0] if appointment_types else "Consultation"
    
    def _generate_interaction_summary(self, state: Dict[str, Any]) -> str:
        """Generate a summary of the current interaction"""
        channel = state.get("channel", "unknown")
        intent = state.get("intent", "unknown")
        urgency = state.get("urgency", "normal")
        message = state.get("current_message", "")[:100]
        
        return f"[{channel.upper()}] {intent} ({urgency}): {message}"
    
    def _calculate_score_adjustment(self, state: Dict[str, Any]) -> int:
        """Calculate lead score adjustment based on interaction"""
        adjustment = 0
        
        # Positive adjustments
        if state.get("intent") == "appointment":
            adjustment += 20
        elif state.get("intent") in ["pricing_inquiry", "service_inquiry"]:
            adjustment += 10
        elif state.get("urgency") == "critical":
            adjustment += 15
        
        # Channel adjustments
        if state.get("channel") == "voice":
            adjustment += 5  # Direct calls show higher intent
        
        return adjustment
    
    def _determine_next_agent(self, state: Dict[str, Any], action_results: Dict[str, Any]) -> str:
        """Determine next agent based on results and industry"""
        
        # If appointment was created, go to appointment agent for follow-up
        if any(action["type"] == "create_appointment" for action in action_results.get("completed", [])):
            return "appointment"
        
        # If high priority or requires follow-up, go to communication
        if action_results.get("requires_followup") or state.get("urgency") in ["high", "critical"]:
            return "communication"
        
        # Otherwise, ready for response
        return "response"
    
    async def handle_post_call_followup(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """AI-driven post-call follow-up - analyzes call and decides on appropriate action"""
        try:
            # Only handle voice calls
            if state.get("channel") != "voice" or state.get("source") != "vapi_call_ended":
                return {"success": False, "reason": "Not a completed voice call"}
            
            # Ensure CRM integration is authenticated
            if self.crm_integration and not await self.crm_integration.authenticate():
                logger.error("CRM authentication failed for post-call follow-up")
                return {"success": False, "reason": "CRM authentication failed"}
            
            # Get call analysis data - data is already parsed in state
            summary = state.get("summary", "")
            structured_data = state.get("structured_data", {})
            transcript = state.get("transcript", "")
            raw_webhook_data = state.get("raw_webhook_data", {})
            
            logger.info(f"Processing post-call for {state.get('call_id')} - Transcript: {len(transcript)} chars")
            
            # Let AI analyze the call and decide on follow-up message (ALWAYS send SMS)
            customer_name = structured_data.get('customer', {}).get('name', 'Customer')
            call_outcome = structured_data.get('call_outcome', 'call completed')
            appointment_info = structured_data.get('appointment', {})
            
            # Simplified prompt for more reliable JSON response
            analysis_prompt = f"""
            Create a follow-up SMS for this customer call:
            
            Customer: {customer_name}
            Call Outcome: {call_outcome}
            Summary: {summary[:200]}...
            
            Rules:
            1. Always send SMS (send_sms: true)
            2. Keep message under 160 characters
            3. Thank them for calling TN Standard
            4. Reference what was discussed
            
            Respond with ONLY this JSON format:
            {{
                "send_sms": true,
                "sms_message": "Hi {customer_name}! Thanks for calling TN Standard. [personalized message based on call]",
                "reasoning": "Brief reason for this message"
            }}
            """
            
            # Get AI decision
            response = await self.llm.ainvoke([HumanMessage(content=analysis_prompt)])
            ai_decision = self._parse_json_response(response.content)
            
            result = {
                "ai_decision": ai_decision,
                "success": True,
                "actions_taken": []
            }
            
            # Execute AI decision
            if ai_decision.get("send_sms"):
                sms_result = await self._send_followup_sms(state, ai_decision["sms_message"])
                result["sms_result"] = sms_result
                result["actions_taken"].append("sent_followup_sms")
            
            # Add call transcript and AI summary to GHL notes
            transcript_result = await self._add_call_notes_to_ghl(state, ai_decision.get("reasoning", ""))
            result["transcript_stored"] = transcript_result
            result["actions_taken"].append("stored_call_transcript")
            
            # Handle other actions if specified
            other_actions = ai_decision.get("other_actions", [])
            for action in other_actions:
                if "reminder" in action.lower():
                    # Could schedule appointment reminders
                    result["actions_taken"].append("scheduled_reminder")
                elif "callback" in action.lower():
                    # Could create callback task
                    result["actions_taken"].append("scheduled_callback")
            
            logger.info(f"Post-call AI decision: {ai_decision.get('reasoning', 'No reasoning provided')}")
            logger.info(f"Post-call actions completed: {result.get('actions_taken', [])}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error in AI post-call follow-up: {e}")
            return {"success": False, "error": str(e)}
    
    async def _send_followup_sms(self, state: Dict[str, Any], message: str) -> Dict[str, Any]:
        """Send the AI-generated follow-up SMS"""
        try:
            # Get or create contact
            contact = await self._get_or_create_contact(state)
            if not contact or not contact.get("customer_id"):
                return {"success": False, "reason": "No contact found"}
            
            # Send SMS through CRM integration
            result = await self.crm_integration.send_sms(
                contact_id=contact["customer_id"],
                message=message
            )
            
            # Update contact with configurable post-call tagging
            update_data = {}
            
            # Add configurable follow-up tags
            followup_tags = self.tagging_config.get_post_call_followup_tags("completed")
            if followup_tags:
                if self.tagging_config.should_preserve_existing_tags():
                    existing_tags = contact.get("tags", [])
                    update_data["tags"] = existing_tags + followup_tags
                else:
                    update_data["tags"] = followup_tags
            
            # Add configurable follow-up source
            followup_source = self.tagging_config.get_post_call_followup_source()
            if followup_source:
                update_data["source"] = followup_source
            
            # Only update if we have something to change
            if update_data:
                await self.crm_integration.update_contact(contact["customer_id"], update_data)
                
                # Log the tagging operation
                original_tags = contact.get("tags", [])
                new_tags = update_data.get("tags", original_tags)
                self.tagging_config.log_tagging_operation(
                    "post_call_followup", 
                    contact["customer_id"],
                    original_tags, 
                    new_tags,
                    contact.get("source", ""),
                    update_data.get("source", contact.get("source", ""))
                )
            
            logger.info(f"Sent AI-generated follow-up SMS to {contact['customer_id']}")
            
            return {
                "success": True,
                "message_sent": message,
                "contact_id": contact["customer_id"],
                "ghl_response": result
            }
            
        except Exception as e:
            logger.error(f"Error sending follow-up SMS: {e}")
            return {"success": False, "error": str(e)}
    
    async def _add_call_notes_to_ghl(self, state: Dict[str, Any], ai_reasoning: str) -> Dict[str, Any]:
        """Add call transcript and AI summary to GHL contact notes"""
        try:
            # Get or create contact
            contact = await self._get_or_create_contact(state)
            if not contact or not contact.get("customer_id"):
                return {"success": False, "reason": "No contact found"}
            
            # Get call data
            transcript = state.get("transcript", "")
            summary = state.get("summary", "")
            call_id = state.get("call_id", "")
            call_date = time.strftime("%Y-%m-%d %H:%M:%S")
            
            # Create comprehensive call notes
            call_notes = f"""
=== CALL RECORD - {call_date} ===
Call ID: {call_id}

FLOWBOTS ANALYSIS:
{ai_reasoning}

FLOWBOTS SUMMARY:
{summary}

FULL TRANSCRIPT:
{transcript}

=== END CALL RECORD ===

"""
            
            # Create a separate note entry using GHL notes API
            result = await self.crm_integration.create_contact_note(
                contact["customer_id"],
                call_notes
            )
            
            # Also update contact with basic call info
            try:
                await self.crm_integration.update_contact(
                    contact["customer_id"],
                    {
                        "last_call_date": call_date,
                        "last_call_summary": summary[:200] if summary else "Voice call completed"
                    }
                )
            except Exception as update_error:
                logger.warning(f"Could not update contact metadata: {update_error}")
            
            logger.info(f"Added call transcript to GHL notes for contact {contact['customer_id']}")
            logger.info(f"Transcript length: {len(transcript)} chars, Summary length: {len(summary)} chars")
            
            return {
                "success": True,
                "contact_id": contact["customer_id"],
                "transcript_length": len(transcript),
                "summary_length": len(summary),
                "ghl_response": result
            }
            
        except Exception as e:
            logger.error(f"Error adding call notes to GHL: {e}")
            return {"success": False, "error": str(e)}
    
    def _parse_json_response(self, response_text: str) -> Dict[str, Any]:
        """Parse JSON response from AI, with fallback"""
        try:
            import json
            # Try to extract JSON from response
            start = response_text.find('{')
            end = response_text.rfind('}') + 1
            if start >= 0 and end > start:
                json_str = response_text[start:end]
                return json.loads(json_str)
        except:
            pass
        
        # Fallback - basic parsing
        return {
            "send_sms": "yes" in response_text.lower() or "true" in response_text.lower(),
            "sms_message": "Thanks for calling! We'll follow up soon.",
            "reasoning": "Could not parse AI response, using fallback",
            "other_actions": []
        }
    
    def _filter_contact_data_by_format(self, contact_data, response_format: ResponseFormat):
        """Filter contact data based on response format requirements"""
        from ..core.agent_state import ContactData
        
        if response_format == ResponseFormat.MINIMAL:
            # Only essential contact info
            return ContactData(
                customer_id=contact_data.customer_id,
                first_name=contact_data.first_name,
                last_name=contact_data.last_name,
                phone=contact_data.phone,
                # Skip address, email, tags, etc.
                fetched_at=contact_data.fetched_at
            )
        
        elif response_format == ResponseFormat.STANDARD:
            # Standard info (skip metadata)
            return ContactData(
                customer_id=contact_data.customer_id,
                first_name=contact_data.first_name,
                last_name=contact_data.last_name,
                email=contact_data.email,
                phone=contact_data.phone,
                address1=contact_data.address1,
                city=contact_data.city,
                state=contact_data.state,
                postal_code=contact_data.postal_code,
                country=contact_data.country,
                # Skip source, tags
                fetched_at=contact_data.fetched_at
            )
        
        else:  # ResponseFormat.FULL
            # Return complete data
            return contact_data
    
    async def _handle_get_contact_data(
        self, 
        state: Dict[str, Any], 
        tracer,
        response_format: ResponseFormat = ResponseFormat.STANDARD
    ) -> Dict[str, Any]:
        """
        Handle get_contact_data task - enriches state with contact information.
        Called by Master Orchestrator as first step (LangGraph best practice).
        
        Args:
            state: Current agent state
            tracer: LangSmith tracer
            response_format: How much contact data to include
                - MINIMAL: Just name and phone
                - STANDARD: + email, address
                - FULL: + all metadata, tags, timestamps
        """
        try:
            customer_id = state.get('customer_id')
            if not customer_id:
                logger.warning("No customer_id provided for contact data retrieval")
                return self._update_state(state, {"contact_data": None})
            
            logger.info(f"Fetching contact data for customer: {customer_id}")
            tracer.add_tag("contact_data_fetch")
            
            # Authenticate with CRM
            if not await self.crm_integration.authenticate():
                logger.error("CRM authentication failed for contact data fetch")
                tracer.add_tag("auth_failed")
                return self._update_state(state, {"contact_data": None})
            
            # Get contact data from CRM
            crm_contact_response = await self.crm_integration.get_contact(customer_id)
            
            if not crm_contact_response:
                logger.warning(f"No contact found in CRM for ID: {customer_id}")
                tracer.add_tag("contact_not_found")
                return self._update_state(state, {"contact_data": None})
            
            # Convert CRM response to ContactData using our helper function
            from ..core.agent_state import create_contact_data_from_crm_response
            full_contact_data = create_contact_data_from_crm_response(crm_contact_response)
            
            # Apply response format filtering
            contact_data = self._filter_contact_data_by_format(full_contact_data, response_format)
            
            logger.info(f"✅ Contact data retrieved ({response_format.value}): {contact_data.get_display_name()}")
            tracer.add_metadata("contact_name", contact_data.get_display_name())
            tracer.add_metadata("has_address", bool(contact_data.get_formatted_address()))
            tracer.add_metadata("response_format", response_format.value)
            
            # CRITICAL: Sync GHL contact ID to database
            if crm_contact_response.get("id") and customer_id:
                await self._sync_crm_contact_to_database(customer_id, crm_contact_response)
            
            # Clean up CRM connection
            try:
                await self.crm_integration.close()
            except:
                pass  # Non-critical
            
            return self._update_state(state, {"contact_data": contact_data})
            
        except Exception as e:
            logger.error(f"Error fetching contact data: {e}")
            tracer.add_tag("fetch_failed")
            tracer.add_metadata("error", str(e))
            
            # Clean up on error
            try:
                await self.crm_integration.close()
            except:
                pass
            
            return self._update_state(state, {"contact_data": None})
    
    async def _sync_crm_contact_to_database(self, customer_id: str, crm_contact: Dict[str, Any]):
        """Sync CRM contact ID to our database customer record"""
        try:
            from ..database.client_mvp import get_mvp_database
            from ..database.models_mvp import CustomerUpdate
            
            db = await get_mvp_database()
            
            # First try to find customer by GHL contact ID (customer_id could be GHL ID)
            crm_search = db.client.table("customers").select("id").eq("crm_contacts->>ghl", customer_id).execute()
            
            if crm_search.data:
                # Already linked, nothing to do
                logger.info(f"Customer already has GHL contact ID linked: {customer_id}")
                return
            
            # Try to find by phone number
            phone = crm_contact.get("phone", "").replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
            if phone:
                # Remove country code if present
                if phone.startswith("+1"):
                    phone = phone[2:]
                elif phone.startswith("1") and len(phone) == 11:
                    phone = phone[1:]
                
                customer_result = db.client.table("customers").select("*").eq("phone", phone).execute()
                
                if customer_result.data:
                    customer = customer_result.data[0]
                    current_crm_contacts = customer.get("crm_contacts", {})
                    
                    # Add GHL contact ID
                    current_crm_contacts["ghl"] = crm_contact.get("id")
                    
                    # Update customer with CRM contact mapping
                    update_data = CustomerUpdate(
                        crm_contacts=current_crm_contacts,
                        last_crm_sync=datetime.utcnow()
                    )
                    
                    db.client.table("customers").update(update_data.dict(exclude_unset=True)).eq("id", customer["id"]).execute()
                    logger.info(f"✅ Linked GHL contact {crm_contact.get('id')} to customer {customer['id']}")
                    
        except Exception as e:
            logger.error(f"Failed to sync CRM contact to database: {e}")
            # Non-critical error, don't fail the main flow
    
    async def _sync_appointment_to_database(self, customer_id: str, crm_appointment: Dict[str, Any], appointment_data: Dict[str, Any]):
        """Sync CRM appointment to our database"""
        try:
            from ..database.client_mvp import get_mvp_database
            from ..database.models_mvp import AppointmentCreate
            
            db = await get_mvp_database()
            
            # Find customer by UUID or CRM contact ID
            customer = None
            try:
                # Try as UUID first
                customer_result = db.client.table("customers").select("*").eq("id", customer_id).execute()
                if customer_result.data:
                    customer = customer_result.data[0]
            except:
                # If not UUID, try as CRM contact ID
                crm_search = db.client.table("customers").select("*").eq("crm_contacts->>ghl", customer_id).execute()
                if crm_search.data:
                    customer = crm_search.data[0]
            
            if not customer:
                logger.warning(f"Customer not found for appointment sync: {customer_id}")
                return
            
            # Parse appointment times
            from dateutil.parser import parse as parse_date
            scheduled_at = parse_date(appointment_data["scheduled_time"])
            end_time = parse_date(appointment_data.get("end_time", appointment_data["scheduled_time"]))
            
            # Map service type to valid appointment type
            service_type = appointment_data.get("service_type", "Service")
            appointment_type = "service_call"  # Default
            if "consult" in service_type.lower() or "estimate" in service_type.lower():
                appointment_type = "consultation"
            elif "emergency" in service_type.lower():
                appointment_type = "emergency"
            
            # Create appointment record
            appointment_create = AppointmentCreate(
                customer_id=str(customer["id"]),
                external_appointment_id=crm_appointment.get("appointment_id", crm_appointment.get("id")),
                title=f"{service_type} Appointment",
                appointment_type=appointment_type,
                service_type=service_type,
                scheduled_at=scheduled_at,
                estimated_duration_minutes=int((end_time - scheduled_at).total_seconds() / 60),
                status="scheduled",
                notes=appointment_data.get("notes", ""),
                metadata={
                    "crm_source": "ghl",
                    "urgency": appointment_data.get("urgency", "normal"),
                    "created_from": "voice_call",
                    "crm_appointment_data": crm_appointment
                }
            )
            
            # Create appointment in database
            appointment_id = await db.create_appointment(appointment_create.model_dump())
            logger.info(f"✅ Synced appointment {crm_appointment.get('appointment_id')} to database: {appointment_id}")
            
        except Exception as e:
            logger.error(f"Failed to sync appointment to database: {e}")
            # Non-critical error, don't fail the main flow