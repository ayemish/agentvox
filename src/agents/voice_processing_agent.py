"""
Voice Processing Agent - Handles voice transcription, analysis and processing.
"""
import asyncio
import logging
import time
from typing import Any, Dict, Optional

from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent
from ..database.models_mvp import VoiceTranscriptBase
from ..database.client_mvp import get_mvp_database

logger = logging.getLogger(__name__)


class VoiceProcessingAgent(BaseAgent):
    """Agent responsible for processing voice inputs"""
    
    def __init__(self, industry_name: str = "general", client_id: str = "default"):
        super().__init__("voice_processing")
        self.industry_name = industry_name
        self.client_id = client_id
        
    def get_system_prompt(self) -> str:
        return """You are a Voice Processing Agent specializing in voice communication analysis.

Your responsibilities:
1. Process voice transcriptions for accuracy and clarity
2. Extract key information from spoken language
3. Identify speaker intent, emotion, and urgency
4. Handle voice-specific nuances (filler words, speech patterns)
5. Provide structured data for downstream agents

Key considerations:
- Spoken language is different from written text (more casual, includes filler words)
- Extract actionable information while preserving meaning
- Identify emotional cues and urgency levels
- Handle unclear or incomplete transcriptions gracefully
- Maintain context for follow-up questions

Always prioritize:
1. Accuracy of information extraction
2. Preserving customer intent
3. Identifying urgency and emotional state
4. Providing clear, structured output for other agents"""
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process voice input and extract structured information"""
        start_time = time.time()
        
        try:
            logger.info(f"Voice processing agent processing for customer {state['customer_id']}")
            
            # Get voice data or transcription
            voice_data = state.get("voice_data", {})
            transcription = state.get("transcription", state.get("current_message", ""))
            
            # If we have raw voice data, process it
            if "audio_data" in voice_data:
                transcription = await self._transcribe_audio(voice_data["audio_data"])
                self._add_action(state, "transcribe_audio", {"length": len(transcription)})
            
            # Process the transcription
            processed_data = await self._process_transcription(transcription, state)
            
            # Store voice transcript if we have interaction data
            if transcription and state.get("customer_id"):
                await self._store_voice_transcript(state, transcription, processed_data)
            
            # Update state with processed voice data
            updates = {
                "transcription": transcription,
                "intent": processed_data["intent"],
                "entities": processed_data["entities"],
                "sentiment": processed_data["sentiment"],
                "voice_data": {
                    **voice_data,
                    "processed": True,
                    "confidence": processed_data.get("confidence", 0.8),
                    "language": processed_data.get("language", "en"),
                    "speaker_characteristics": processed_data.get("speaker_characteristics", {})
                },
                "conversation_context": {
                    **state.get("conversation_context", {}),
                    "voice_processing": processed_data
                }
            }
            
            # Determine next processing step
            if processed_data["intent"] == "emergency":
                updates["is_emergency"] = True
                updates["next_agent"] = "emergency"
            elif processed_data["intent"] == "appointment":
                updates["next_agent"] = "appointment"
            elif not state.get("customer_data"):
                updates["next_agent"] = "data"
            else:
                updates["next_agent"] = "customer_journey"
            
            self._add_action(state, "voice_processed", {
                "intent": processed_data["intent"],
                "sentiment": processed_data["sentiment"],
                "entities_count": len(processed_data["entities"])
            })
            
            # Record metrics and interaction
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_metric("processing_time_ms", processing_time)
            await self._record_metric("transcription_length", len(transcription))
            await self._record_interaction(
                state=state,
                request_data={"transcription": transcription},
                response_data=processed_data,
                processing_time_ms=processing_time,
                success=True
            )
            
            logger.info(f"Voice processing completed for customer {state['customer_id']}")
            return self._update_state(state, updates)
            
        except Exception as e:
            logger.error(f"Voice processing error for customer {state['customer_id']}: {e}")
            self._add_error(state, str(e))
            
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_interaction(
                state=state,
                request_data={"transcription": state.get("transcription", "")},
                response_data={"error": str(e)},
                processing_time_ms=processing_time,
                success=False,
                error_message=str(e)
            )
            
            # Continue processing with available data
            return self._update_state(state, {
                "next_agent": "communication",
                "intent": "error_recovery"
            })
    
    async def _transcribe_audio(self, audio_data: bytes) -> str:
        """Transcribe audio data to text (placeholder - integrate with VAPI or similar)"""
        # This would integrate with VAPI or OpenAI Whisper
        # For now, returning placeholder
        logger.info("Transcribing audio data")
        
        try:
            # Placeholder for actual transcription service
            # In production, this would call VAPI or OpenAI Whisper API
            await asyncio.sleep(0.1)  # Simulate processing time
            
            return "This is a placeholder transcription. In production, this would be the actual voice transcription."
            
        except Exception as e:
            logger.error(f"Audio transcription failed: {e}")
            return ""
    
    async def _process_transcription(self, transcription: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process transcription to extract structured information"""
        
        if not transcription.strip():
            return {
                "intent": "unclear",
                "entities": {},
                "sentiment": "neutral",
                "confidence": 0.0,
                "language": "en",
                "speaker_characteristics": {}
            }
        
        # Basic processing
        intent = self._classify_intent(transcription)
        entities = self._extract_entities(transcription)
        sentiment = self._analyze_sentiment(transcription)
        
        # Voice-specific analysis
        voice_characteristics = self._analyze_voice_characteristics(transcription)
        
        # Enhanced analysis with LLM
        llm_analysis = await self._llm_analyze_voice(transcription, state)
        
        return {
            "intent": intent,
            "entities": entities,
            "sentiment": sentiment,
            "confidence": 0.85,  # Would come from actual transcription service
            "language": "en",  # Would be detected by transcription service
            "speaker_characteristics": voice_characteristics,
            "llm_analysis": llm_analysis,
            "processed_transcription": self._clean_transcription(transcription)
        }
    
    def _analyze_voice_characteristics(self, transcription: str) -> Dict[str, Any]:
        """Analyze voice-specific characteristics from transcription"""
        
        characteristics = {
            "urgency_level": "medium",
            "emotional_intensity": "medium",
            "clarity": "high",
            "hesitation_indicators": [],
            "emphasis_words": []
        }
        
        text_lower = transcription.lower()
        
        # Check for urgency indicators
        urgency_words = ["urgent", "immediately", "right now", "asap", "emergency"]
        if any(word in text_lower for word in urgency_words):
            characteristics["urgency_level"] = "high"
        
        # Check for hesitation
        hesitation_indicators = ["um", "uh", "er", "you know", "like", "i mean"]
        found_hesitation = [word for word in hesitation_indicators if word in text_lower]
        if found_hesitation:
            characteristics["hesitation_indicators"] = found_hesitation
            if len(found_hesitation) > 3:
                characteristics["clarity"] = "low"
        
        # Check for emotional intensity
        intensity_words = ["really", "very", "extremely", "absolutely", "definitely"]
        if any(word in text_lower for word in intensity_words):
            characteristics["emotional_intensity"] = "high"
        
        # Check for emphasis (repeated words or caps would be here in real implementation)
        words = transcription.split()
        word_counts = {}
        for word in words:
            word_lower = word.lower()
            word_counts[word_lower] = word_counts.get(word_lower, 0) + 1
        
        emphasis_words = [word for word, count in word_counts.items() if count > 1 and len(word) > 3]
        characteristics["emphasis_words"] = emphasis_words
        
        return characteristics
    
    def _clean_transcription(self, transcription: str) -> str:
        """Clean transcription for better processing"""
        
        # Remove excessive filler words
        filler_words = ["um", "uh", "er", "ah"]
        words = transcription.split()
        cleaned_words = []
        
        i = 0
        while i < len(words):
            word = words[i].lower().strip(".,!?")
            
            # Skip excessive filler words (keep first occurrence)
            if word in filler_words:
                # Check if we just had a filler word
                if cleaned_words and cleaned_words[-1].lower().strip(".,!?") not in filler_words:
                    cleaned_words.append(words[i])
            else:
                cleaned_words.append(words[i])
            i += 1
        
        return " ".join(cleaned_words)
    
    async def _llm_analyze_voice(self, transcription: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """Use LLM for advanced voice analysis"""
        try:
            analysis_prompt = f"""
            Analyze this voice transcription for a customer service context:
            
            Transcription: "{transcription}"
            Channel: voice
            
            Please identify:
            1. Primary intent and any secondary intents
            2. Emotional state and urgency level
            3. Key information the customer is trying to convey
            4. Any specific requests or questions
            5. Suggested next steps for handling this call
            
            Consider that this is spoken language, so account for:
            - Natural speech patterns and filler words
            - Potential unclear or incomplete thoughts
            - Emotional undertones in speech
            
            Provide structured analysis.
            """
            
            messages = [HumanMessage(content=analysis_prompt)]
            response = await self._call_llm(messages, temperature=0.2)
            
            return {
                "llm_analysis": response,
                "analysis_confidence": "high",
                "analysis_timestamp": time.time()
            }
            
        except Exception as e:
            logger.warning(f"LLM voice analysis failed: {e}")
            return {
                "error": str(e),
                "analysis_confidence": "low",
                "analysis_timestamp": time.time()
            }
    
    async def _store_voice_transcript(
        self, 
        state: Dict[str, Any], 
        transcription: str, 
        processed_data: Dict[str, Any]
    ) -> None:
        """Store voice transcript in database"""
        try:
            db = await get_mvp_database()
            
            # Create a placeholder interaction ID if not available
            interaction_id = state.get("interaction_id")
            if not interaction_id:
                # Would normally create interaction record first, using placeholder for now
                interaction_id = "00000000-0000-0000-0000-000000000000"
            
            transcript_data = VoiceTranscriptBase(
                customer_id=state["customer_id"],
                interaction_id=interaction_id,
                transcript=transcription,
                language=processed_data.get("language", "en"),
                confidence_score=processed_data.get("confidence", 0.8),
                duration_seconds=None,  # Would come from audio metadata
                audio_url=None  # Would be stored separately
            )
            
            await db.create_voice_transcript(transcript_data)
            logger.info(f"Voice transcript stored for customer {state['customer_id']}")
            
        except Exception as e:
            logger.error(f"Failed to store voice transcript: {e}")
            # Don't fail the whole process for storage issues