"""
Customer Journey Agent - Manages customer lifecycle stages and routes to specialized sub-agents.
"""
import logging
import time
from typing import Any, Dict, Optional

from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class CustomerJourneyAgent(BaseAgent):
    """Agent managing customer lifecycle journey and stage-specific interactions"""
    
    def __init__(self):
        super().__init__("customer_journey")
        self.journey_stages = {
            "lead": LeadQualificationSubAgent(),
            "qualified": SalesConversionSubAgent(),
            "customer": CustomerSuccessSubAgent(),
            "at_risk": RetentionSubAgent()
        }
    
    def get_system_prompt(self) -> str:
        return """You are a Customer Journey Agent managing customer lifecycle stages.

Your responsibilities:
1. Identify current customer journey stage
2. Route to appropriate specialized sub-agents
3. Track customer progression through stages
4. Optimize customer experience based on their stage
5. Identify opportunities for stage advancement

Customer Journey Stages:
- Lead: New contacts, initial interest
- Qualified: Engaged prospects ready for sales
- Customer: Active customers using services
- At Risk: Customers showing churn signals

For each stage, focus on:
- Lead: Qualification, interest assessment, education
- Qualified: Sales conversion, objection handling, closing
- Customer: Success, upselling, satisfaction
- At Risk: Retention, problem resolution, win-back

Always prioritize:
1. Customer satisfaction and value delivery
2. Natural progression through journey stages
3. Personalized experiences based on history
4. Proactive engagement to prevent churn"""
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process customer interaction based on journey stage"""
        start_time = time.time()
        
        try:
            logger.info(f"Customer journey agent processing for customer {state['customer_id']}")
            
            # Determine customer journey stage
            journey_stage = await self._determine_journey_stage(state)
            self._add_action(state, "journey_stage_identified", {"stage": journey_stage})
            
            # Get appropriate sub-agent
            sub_agent = self.journey_stages.get(journey_stage)
            if not sub_agent:
                logger.warning(f"No sub-agent for journey stage: {journey_stage}")
                sub_agent = self.journey_stages["lead"]  # Default to lead
            
            # Process with stage-specific sub-agent
            stage_result = await sub_agent.process(state, journey_stage)
            
            # Check for stage transition opportunities
            transition_opportunity = await self._check_stage_transition(
                state, 
                journey_stage, 
                stage_result
            )
            
            # Generate journey-aware response
            response = await self._generate_journey_response(
                state,
                journey_stage,
                stage_result,
                transition_opportunity
            )
            
            # Update state with journey data
            updates = {
                "journey_stage": journey_stage,
                "stage_result": stage_result,
                "transition_opportunity": transition_opportunity,
                "response": response,
                "conversation_context": {
                    **state.get("conversation_context", {}),
                    "journey_stage": journey_stage,
                    "stage_insights": stage_result.get("insights", {})
                }
            }
            
            # Determine next agent
            if stage_result.get("requires_appointment"):
                updates["next_agent"] = "appointment"
            elif stage_result.get("requires_communication"):
                updates["next_agent"] = "communication"
            else:
                updates["next_agent"] = "response"
            
            # Record metrics
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_metric("processing_time_ms", processing_time, {
                "journey_stage": journey_stage
            })
            await self._record_interaction(
                state=state,
                request_data={
                    "message": state.get("current_message", ""),
                    "journey_stage": journey_stage
                },
                response_data={
                    "stage_result": stage_result,
                    "response": response
                },
                processing_time_ms=processing_time,
                success=True
            )
            
            logger.info(f"Customer journey processing completed for stage: {journey_stage}")
            return self._update_state(state, updates)
            
        except Exception as e:
            logger.error(f"Customer journey error for customer {state['customer_id']}: {e}")
            self._add_error(state, str(e))
            
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_interaction(
                state=state,
                request_data={"message": state.get("current_message", "")},
                response_data={"error": str(e)},
                processing_time_ms=processing_time,
                success=False,
                error_message=str(e)
            )
            
            return self._update_state(state, {
                "next_agent": "communication",
                "journey_stage": "unknown"
            })
    
    async def _determine_journey_stage(self, state: Dict[str, Any]) -> str:
        """Determine current customer journey stage"""
        
        # Check if stage already in customer data
        customer_data = state.get("customer_data", {})
        if customer_data.get("lifecycle_stage"):
            return customer_data["lifecycle_stage"]
        
        # Analyze interaction history
        interactions = customer_data.get("interaction_history", [])
        
        # Simple stage determination logic
        if not interactions or len(interactions) < 2:
            return "lead"
        
        # Check for customer signals
        has_appointment = any(i.get("type") == "appointment" for i in interactions)
        has_purchase = any(i.get("type") == "purchase" for i in interactions)
        recent_complaint = any(
            i.get("type") == "complaint" and 
            self._is_recent(i.get("timestamp"))
            for i in interactions
        )
        
        if recent_complaint:
            return "at_risk"
        elif has_purchase:
            return "customer"
        elif has_appointment:
            return "qualified"
        else:
            return "lead"
    
    def _is_recent(self, timestamp: Optional[float], days: int = 30) -> bool:
        """Check if timestamp is within recent days"""
        if not timestamp:
            return False
        
        current_time = time.time()
        seconds_in_day = 86400
        return (current_time - timestamp) < (days * seconds_in_day)
    
    async def _check_stage_transition(
        self, 
        state: Dict[str, Any], 
        current_stage: str,
        stage_result: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Check for opportunities to transition journey stage"""
        
        transition = None
        
        # Lead to Qualified
        if current_stage == "lead" and stage_result.get("qualification_score", 0) > 0.7:
            transition = {
                "from": "lead",
                "to": "qualified",
                "reason": "High qualification score",
                "confidence": stage_result.get("qualification_score")
            }
        
        # Qualified to Customer
        elif current_stage == "qualified" and stage_result.get("conversion_ready"):
            transition = {
                "from": "qualified",
                "to": "customer",
                "reason": "Ready for conversion",
                "confidence": 0.8
            }
        
        # Customer to At Risk
        elif current_stage == "customer" and stage_result.get("churn_risk_score", 0) > 0.6:
            transition = {
                "from": "customer",
                "to": "at_risk",
                "reason": "High churn risk detected",
                "confidence": stage_result.get("churn_risk_score")
            }
        
        # At Risk back to Customer
        elif current_stage == "at_risk" and stage_result.get("issue_resolved"):
            transition = {
                "from": "at_risk",
                "to": "customer",
                "reason": "Issue successfully resolved",
                "confidence": 0.7
            }
        
        if transition:
            self._add_action(state, "stage_transition_identified", transition)
        
        return transition
    
    async def _generate_journey_response(
        self,
        state: Dict[str, Any],
        journey_stage: str,
        stage_result: Dict[str, Any],
        transition_opportunity: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate response appropriate for journey stage"""
        
        # Get stage-specific response
        base_response = stage_result.get("response", {})
        
        # Enhance with journey context
        if transition_opportunity:
            base_response["transition_opportunity"] = transition_opportunity
            base_response["recommended_action"] = f"Consider moving to {transition_opportunity['to']} stage"
        
        base_response["agent"] = self.agent_type
        base_response["journey_stage"] = journey_stage
        base_response["personalization_applied"] = True
        
        return base_response


class LeadQualificationSubAgent:
    """Sub-agent for lead qualification stage"""
    
    async def process(self, state: Dict[str, Any], stage: str) -> Dict[str, Any]:
        """Process lead qualification"""
        
        logger.info(f"Lead qualification processing for customer {state['customer_id']}")
        
        # Analyze lead quality indicators
        message = state.get("current_message", "").lower()
        intent = state.get("intent", "")
        
        qualification_score = 0.0
        insights = {}
        
        # Check for buying signals
        buying_signals = ["interested", "pricing", "how much", "cost", "buy", "purchase", "demo"]
        found_signals = [signal for signal in buying_signals if signal in message]
        if found_signals:
            qualification_score += len(found_signals) * 0.2
            insights["buying_signals"] = found_signals
        
        # Check for specific needs
        need_indicators = ["need", "looking for", "help with", "solution", "problem"]
        found_needs = [need for need in need_indicators if need in message]
        if found_needs:
            qualification_score += len(found_needs) * 0.15
            insights["identified_needs"] = found_needs
        
        # Intent-based scoring
        if intent == "appointment":
            qualification_score += 0.3
        elif intent == "information_request":
            qualification_score += 0.1
        
        qualification_score = min(qualification_score, 1.0)
        
        # Generate lead-focused response
        if qualification_score > 0.7:
            response_message = "I can see you're interested in our services. I'd be happy to schedule a consultation to discuss your specific needs and how we can help."
            requires_appointment = True
        elif qualification_score > 0.4:
            response_message = "Thank you for your interest! Could you tell me more about what specific challenges you're facing or what you're looking to achieve?"
            requires_appointment = False
        else:
            response_message = "I'd be happy to help you learn more about our services. What would you like to know?"
            requires_appointment = False
        
        return {
            "qualification_score": qualification_score,
            "insights": insights,
            "requires_appointment": requires_appointment,
            "response": {
                "message": response_message,
                "stage": "lead_qualification"
            }
        }


class SalesConversionSubAgent:
    """Sub-agent for sales conversion stage"""
    
    async def process(self, state: Dict[str, Any], stage: str) -> Dict[str, Any]:
        """Process sales conversion"""
        
        logger.info(f"Sales conversion processing for customer {state['customer_id']}")
        
        message = state.get("current_message", "").lower()
        intent = state.get("intent", "")
        
        # Check for objections
        objections = {
            "price": ["expensive", "cost too much", "cheaper", "budget"],
            "timing": ["not now", "later", "busy", "think about"],
            "trust": ["not sure", "reviews", "references", "guarantee"],
            "feature": ["does it", "can it", "what about", "missing"]
        }
        
        found_objections = {}
        for obj_type, keywords in objections.items():
            if any(keyword in message for keyword in keywords):
                found_objections[obj_type] = True
        
        # Handle objections or move to close
        if found_objections:
            response_message = self._handle_objection(found_objections, message)
            conversion_ready = False
        else:
            response_message = "Great! Based on our discussion, I think our solution would be perfect for you. Would you like to move forward with getting started?"
            conversion_ready = True
        
        return {
            "objections": found_objections,
            "conversion_ready": conversion_ready,
            "response": {
                "message": response_message,
                "stage": "sales_conversion"
            },
            "requires_appointment": intent == "appointment"
        }
    
    def _handle_objection(self, objections: Dict[str, bool], message: str) -> str:
        """Handle specific objections"""
        
        if objections.get("price"):
            return "I understand budget is important. Let me share our flexible pricing options and the ROI our customers typically see..."
        elif objections.get("timing"):
            return "I appreciate you letting me know about your timeline. Can we schedule a follow-up when it's more convenient for you?"
        elif objections.get("trust"):
            return "I completely understand wanting to be sure. Let me share some success stories from similar businesses and our satisfaction guarantee..."
        else:
            return "I hear your concern. Let me address that specifically for you..."


class CustomerSuccessSubAgent:
    """Sub-agent for customer success stage"""
    
    async def process(self, state: Dict[str, Any], stage: str) -> Dict[str, Any]:
        """Process customer success interactions"""
        
        logger.info(f"Customer success processing for customer {state['customer_id']}")
        
        message = state.get("current_message", "").lower()
        sentiment = state.get("sentiment", "neutral")
        
        # Check for success indicators
        success_indicators = ["thank", "great", "love", "perfect", "helped"]
        issues_indicators = ["problem", "issue", "not working", "help", "confused"]
        
        has_success = any(indicator in message for indicator in success_indicators)
        has_issues = any(indicator in message for indicator in issues_indicators)
        
        churn_risk_score = 0.0
        if sentiment == "negative":
            churn_risk_score += 0.3
        if has_issues:
            churn_risk_score += 0.4
        
        if has_issues:
            response_message = "I apologize for any inconvenience. Let me help resolve this for you right away. Can you tell me more about what's happening?"
            requires_communication = True
        elif has_success:
            response_message = "That's wonderful to hear! We're so glad you're having a great experience. Is there anything else I can help you with today?"
            requires_communication = False
        else:
            response_message = "Thank you for reaching out! How can I help you get the most from our services today?"
            requires_communication = False
        
        return {
            "churn_risk_score": churn_risk_score,
            "has_issues": has_issues,
            "has_success": has_success,
            "response": {
                "message": response_message,
                "stage": "customer_success"
            },
            "requires_communication": requires_communication
        }


class RetentionSubAgent:
    """Sub-agent for retention stage"""
    
    async def process(self, state: Dict[str, Any], stage: str) -> Dict[str, Any]:
        """Process retention interactions for at-risk customers"""
        
        logger.info(f"Retention processing for at-risk customer {state['customer_id']}")
        
        message = state.get("current_message", "").lower()
        
        # Check for cancellation intent
        cancellation_keywords = ["cancel", "stop", "quit", "leave", "terminate"]
        has_cancellation_intent = any(keyword in message for keyword in cancellation_keywords)
        
        if has_cancellation_intent:
            response_message = "I understand you're considering cancelling. Your satisfaction is extremely important to us. Could you share what's not working for you? I'd like to personally ensure we make this right."
            issue_resolved = False
        else:
            response_message = "I see you've been having some challenges. As a valued customer, I'd like to personally help resolve any issues. What can I do to improve your experience?"
            issue_resolved = False
        
        return {
            "has_cancellation_intent": has_cancellation_intent,
            "issue_resolved": issue_resolved,
            "requires_escalation": has_cancellation_intent,
            "response": {
                "message": response_message,
                "stage": "retention",
                "priority": "high"
            },
            "requires_communication": True
        }