"""
Emergency Agent - Handles urgent situations and crisis responses.
"""
import logging
import time
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class EmergencyAgent(BaseAgent):
    """Agent specialized in handling emergency and urgent situations"""
    
    def __init__(self, industry_name: str = "general", client_id: str = "default"):
        super().__init__("emergency_agent")
        self.industry_name = industry_name
        self.client_id = client_id
        self.emergency_protocols = self._load_emergency_protocols()
    
    def get_system_prompt(self) -> str:
        return """You are an Emergency Response Agent for critical situations.

Your responsibilities:
1. Immediately assess emergency severity and type
2. Provide calm, clear, immediate assistance
3. Follow established emergency protocols
4. Collect critical information efficiently
5. Coordinate with appropriate emergency services

Emergency types you handle:
- Medical emergencies (injuries, health crises)
- Safety threats (violence, dangerous situations)
- Mental health crises (suicidal ideation, severe distress)
- Service emergencies (critical system failures affecting safety)
- Natural disasters or environmental dangers

Critical protocols:
1. NEVER delay emergency response
2. Always ask for location/address first
3. Provide immediate safety instructions
4. Stay with the caller until help arrives
5. Document all critical details

Your tone should be:
- Calm and reassuring but urgent
- Clear and direct
- Empathetic but focused
- Professional and authoritative when giving safety instructions"""
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process emergency situation with highest priority"""
        start_time = time.time()
        
        try:
            logger.critical(f"EMERGENCY: Processing emergency for customer {state['customer_id']}")
            
            # Assess emergency type and severity
            emergency_assessment = await self._assess_emergency(state)
            self._add_action(state, "emergency_assessed", emergency_assessment)
            
            # Get immediate response actions
            immediate_actions = self._get_immediate_actions(emergency_assessment)
            
            # Generate emergency response
            response = await self._generate_emergency_response(
                state, 
                emergency_assessment, 
                immediate_actions
            )
            
            # Trigger emergency notifications
            await self._trigger_emergency_notifications(state, emergency_assessment)
            
            # Update state with emergency data
            updates = {
                "emergency_type": emergency_assessment["type"],
                "emergency_severity": emergency_assessment["severity"],
                "emergency_location": emergency_assessment.get("location"),
                "emergency_actions_taken": immediate_actions,
                "response": {
                    "message": response["message"],
                    "instructions": response["instructions"],
                    "agent": self.agent_type,
                    "emergency_info": emergency_assessment,
                    "requires_followup": True
                },
                "priority_level": 5,  # Maximum priority
                "conversation_context": {
                    **state.get("conversation_context", {}),
                    "emergency_handled": True,
                    "emergency_details": emergency_assessment
                }
            }
            
            # Log emergency with high visibility
            logger.critical(f"Emergency handled - Type: {emergency_assessment['type']}, "
                          f"Severity: {emergency_assessment['severity']}, "
                          f"Customer: {state['customer_id']}")
            
            # Record metrics
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_metric("emergency_response_time_ms", processing_time, {
                "emergency_type": emergency_assessment["type"],
                "severity": emergency_assessment["severity"]
            })
            await self._record_interaction(
                state=state,
                request_data={
                    "message": state.get("current_message", ""),
                    "is_emergency": True
                },
                response_data={
                    "assessment": emergency_assessment,
                    "actions": immediate_actions,
                    "response": response
                },
                processing_time_ms=processing_time,
                success=True
            )
            
            return self._update_state(state, updates)
            
        except Exception as e:
            logger.error(f"CRITICAL: Emergency agent error for customer {state['customer_id']}: {e}")
            self._add_error(state, f"Emergency handling error: {str(e)}")
            
            # Even on error, provide basic emergency response
            fallback_response = self._get_fallback_emergency_response()
            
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
                "emergency_error": str(e),
                "priority_level": 5
            })
    
    def _load_emergency_protocols(self) -> Dict[str, Any]:
        """Load emergency response protocols"""
        return {
            "medical": {
                "immediate_questions": [
                    "What is your exact location or address?",
                    "Is the person conscious and breathing?",
                    "What happened? When did it start?"
                ],
                "instructions": {
                    "unconscious": "Check for breathing. If not breathing, begin CPR if trained.",
                    "bleeding": "Apply direct pressure to the wound with a clean cloth.",
                    "chest_pain": "Have them sit down, loosen tight clothing, and remain calm.",
                    "difficulty_breathing": "Help them sit upright, encourage slow deep breaths."
                },
                "services": ["911", "paramedics"]
            },
            "safety_threat": {
                "immediate_questions": [
                    "Are you in a safe location right now?",
                    "What is your exact location?",
                    "Is the threat still present?"
                ],
                "instructions": {
                    "active_threat": "Find a safe place immediately. Lock doors if possible.",
                    "past_threat": "Stay in a secure location. Do not return to the area.",
                    "domestic": "If safe, gather important documents and essentials."
                },
                "services": ["911", "police"]
            },
            "mental_health": {
                "immediate_questions": [
                    "Are you thinking of hurting yourself?",
                    "Are you alone right now?",
                    "Do you have any means to harm yourself nearby?"
                ],
                "instructions": {
                    "suicidal": "I'm here with you. Help is available. Let's get you connected to someone who can help right away.",
                    "panic": "You're safe. Let's breathe together. In for 4, hold for 4, out for 4.",
                    "crisis": "You don't have to go through this alone. Professional help is available."
                },
                "services": ["988", "crisis_hotline", "mental_health_services"]
            }
        }
    
    async def _assess_emergency(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Assess the type and severity of emergency"""
        message = state.get("current_message", "").lower()
        transcription = state.get("transcription", "").lower()
        
        assessment = {
            "type": "unknown",
            "severity": "high",
            "confidence": 0.0,
            "indicators": [],
            "requires_immediate_action": True
        }
        
        # Check for medical emergency
        medical_keywords = [
            "hurt", "injured", "bleeding", "pain", "can't breathe", "heart",
            "unconscious", "passed out", "fell", "accident", "overdose", "poison"
        ]
        medical_indicators = [kw for kw in medical_keywords if kw in message or kw in transcription]
        if medical_indicators:
            assessment["type"] = "medical"
            assessment["indicators"] = medical_indicators
            assessment["confidence"] = min(len(medical_indicators) * 0.3, 0.9)
        
        # Check for safety threat
        safety_keywords = [
            "threat", "danger", "violent", "attack", "scared", "following",
            "break in", "robbery", "assault", "weapon", "gun", "knife"
        ]
        safety_indicators = [kw for kw in safety_keywords if kw in message or kw in transcription]
        if safety_indicators and len(safety_indicators) >= len(medical_indicators):
            assessment["type"] = "safety_threat"
            assessment["indicators"] = safety_indicators
            assessment["confidence"] = min(len(safety_indicators) * 0.35, 0.95)
        
        # Check for mental health crisis
        mental_keywords = [
            "suicide", "kill myself", "end it", "can't go on", "no point",
            "harm myself", "self harm", "want to die", "hopeless", "panic"
        ]
        mental_indicators = [kw for kw in mental_keywords if kw in message or kw in transcription]
        if mental_indicators:
            assessment["type"] = "mental_health"
            assessment["severity"] = "critical"
            assessment["indicators"] = mental_indicators
            assessment["confidence"] = 0.95
        
        # Extract location if mentioned
        location_keywords = ["at", "near", "address", "location", "street", "building"]
        for keyword in location_keywords:
            if keyword in message:
                # Simple extraction - would be enhanced with NER
                words = message.split()
                idx = words.index(keyword) if keyword in words else -1
                if idx > -1 and idx < len(words) - 1:
                    potential_location = " ".join(words[idx+1:idx+5])
                    assessment["location"] = potential_location
                    break
        
        # LLM analysis for complex cases
        if assessment["confidence"] < 0.7:
            llm_assessment = await self._llm_assess_emergency(state)
            if llm_assessment.get("type"):
                assessment.update(llm_assessment)
        
        return assessment
    
    def _get_immediate_actions(self, assessment: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get immediate actions based on emergency type"""
        actions = []
        emergency_type = assessment["type"]
        
        if emergency_type in self.emergency_protocols:
            protocol = self.emergency_protocols[emergency_type]
            
            # Add immediate questions
            actions.append({
                "action": "ask_questions",
                "questions": protocol["immediate_questions"],
                "priority": "immediate"
            })
            
            # Add relevant instructions based on indicators
            relevant_instructions = {}
            for indicator in assessment["indicators"]:
                for instruction_key, instruction in protocol["instructions"].items():
                    if indicator in instruction_key or instruction_key in indicator:
                        relevant_instructions[instruction_key] = instruction
            
            if relevant_instructions:
                actions.append({
                    "action": "provide_instructions",
                    "instructions": relevant_instructions,
                    "priority": "immediate"
                })
            
            # Add emergency services
            actions.append({
                "action": "contact_services",
                "services": protocol["services"],
                "priority": "immediate"
            })
        
        return actions
    
    async def _generate_emergency_response(
        self, 
        state: Dict[str, Any], 
        assessment: Dict[str, Any], 
        actions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate appropriate emergency response"""
        
        # Get immediate instructions
        instructions = []
        questions = []
        
        for action in actions:
            if action["action"] == "ask_questions":
                questions.extend(action["questions"])
            elif action["action"] == "provide_instructions":
                instructions.extend(action["instructions"].values())
        
        # Create response message
        if assessment["type"] == "mental_health":
            message = "I'm here with you, and I want to help. You're not alone. "
        else:
            message = "I understand this is an emergency. Help is on the way. "
        
        # Add immediate actions
        if assessment["type"] != "unknown":
            message += f"I'm treating this as a {assessment['type'].replace('_', ' ')} emergency. "
        
        # Add first critical question
        if questions:
            message += questions[0]
        
        # Add critical instructions
        if instructions and assessment["severity"] == "critical":
            message += f" While help arrives: {instructions[0]}"
        
        return {
            "message": message,
            "instructions": instructions,
            "questions": questions,
            "emergency_type": assessment["type"],
            "protocol_activated": True
        }
    
    async def _trigger_emergency_notifications(
        self, 
        state: Dict[str, Any], 
        assessment: Dict[str, Any]
    ) -> None:
        """Trigger emergency notifications and escalations"""
        try:
            logger.critical(f"Triggering emergency notifications for {assessment['type']} emergency")
            
            # In production, this would:
            # 1. Send alerts to emergency response team
            # 2. Create high-priority ticket in GHL
            # 3. Trigger SMS/call to designated emergency contacts
            # 4. Log to emergency monitoring system
            
            # Record notification metric
            await self._record_metric("emergency_notification_triggered", 1, {
                "type": assessment["type"],
                "severity": assessment["severity"]
            })
            
        except Exception as e:
            logger.error(f"Failed to trigger emergency notifications: {e}")
    
    async def _llm_assess_emergency(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Use LLM for nuanced emergency assessment"""
        try:
            assessment_prompt = f"""
            Assess if this is an emergency and what type:
            
            Message: "{state.get('current_message', '')}"
            
            Determine:
            1. Is this an emergency? (yes/no)
            2. Emergency type: medical, safety_threat, mental_health, service_critical, or none
            3. Severity: low, medium, high, critical
            4. Key indicators that led to this assessment
            5. Any location information mentioned
            
            Be conservative - if unsure, treat as emergency.
            """
            
            messages = [HumanMessage(content=assessment_prompt)]
            response = await self._call_llm(messages, temperature=0.1)
            
            # Parse response (simplified)
            return {
                "llm_assessed": True,
                "assessment": response,
                "confidence": 0.8
            }
            
        except Exception as e:
            logger.error(f"LLM emergency assessment failed: {e}")
            return {"error": str(e)}
    
    def _get_fallback_emergency_response(self) -> Dict[str, Any]:
        """Provide fallback emergency response if processing fails"""
        return {
            "message": "This appears to be an emergency. Please call 911 immediately if you need urgent help. If this is a medical emergency or you're in danger, don't wait - get help now. I'm here to assist but emergency services can provide immediate help.",
            "instructions": [
                "Call 911 for immediate emergency assistance",
                "If safe to do so, go to the nearest hospital",
                "Contact a trusted friend or family member"
            ],
            "agent": self.agent_type,
            "fallback": True,
            "requires_followup": True
        }