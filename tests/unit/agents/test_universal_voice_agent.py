"""
Unit tests for UniversalVoiceAgent.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import uuid

from src.agents.universal_voice_agent import UniversalVoiceAgent
from src.core.industry_config import IndustryConfig


@pytest.mark.unit
@pytest.mark.agent
class TestUniversalVoiceAgent:
    """Test UniversalVoiceAgent functionality."""
    
    @pytest.fixture
    def mock_industry_config(self):
        """Mock industry configuration."""
        config = MagicMock(spec=IndustryConfig)
        config.name = "plumbing"
        config.display_name = "Plumbing & Water Services"
        config.urgency_keywords = ["emergency", "urgent", "burst", "flooding", "gas leak"]
        config.service_types = []
        config.qualification_questions = [
            "What type of plumbing issue are you experiencing?",
            "Is water currently running or leaking anywhere?"
        ]
        return config
    
    @patch('src.agents.universal_voice_agent.get_industry_config')
    def test_agent_initialization(self, mock_get_config, mock_industry_config):
        """Test agent initializes correctly."""
        mock_get_config.return_value = mock_industry_config
        
        agent = UniversalVoiceAgent("plumbing", "test_client")
        
        assert agent.industry_name == "plumbing"
        assert agent.client_id == "test_client"
        assert agent.industry_config == mock_industry_config
        mock_get_config.assert_called_once_with("plumbing", "test_client")
    
    @patch('src.agents.universal_voice_agent.get_industry_config')
    async def test_emergency_detection(self, mock_get_config, mock_industry_config):
        """Test emergency scenario detection."""
        mock_get_config.return_value = mock_industry_config
        agent = UniversalVoiceAgent("plumbing", "test_client")
        
        # Mock database operations
        with patch.object(agent, '_record_interaction', new_callable=AsyncMock):
            with patch.object(agent, '_record_metric', new_callable=AsyncMock):
                
                state = {
                    "customer_id": str(uuid.uuid4()),
                    "phone_number": "+15551234567",
                    "channel": "voice",
                    "current_message": "I have a burst pipe flooding my basement!",
                    "conversation_context": {}
                }
                
                result = await agent.process(state)
                
                # Should detect emergency
                assert result["industry_context"]["urgency"] == "critical"
                assert result["industry_context"]["intent"] == "emergency"
                assert "emergency" in result["response"]["message"].lower()
    
    @patch('src.agents.universal_voice_agent.get_industry_config')  
    async def test_routine_service_request(self, mock_get_config, mock_industry_config):
        """Test routine service request handling."""
        mock_get_config.return_value = mock_industry_config
        agent = UniversalVoiceAgent("plumbing", "test_client")
        
        with patch.object(agent, '_record_interaction', new_callable=AsyncMock):
            with patch.object(agent, '_record_metric', new_callable=AsyncMock):
                
                state = {
                    "customer_id": str(uuid.uuid4()),
                    "phone_number": "+15551234567", 
                    "channel": "voice",
                    "current_message": "My kitchen sink is draining slowly",
                    "conversation_context": {}
                }
                
                result = await agent.process(state)
                
                # Should be normal priority
                assert result["industry_context"]["urgency"] in ["normal", "low"]
                assert "service" in result["industry_context"]["intent"] or \
                       result["industry_context"]["intent"] == "general_inquiry"
    
    @patch('src.agents.universal_voice_agent.get_industry_config')
    async def test_booking_intent(self, mock_get_config, mock_industry_config):
        """Test appointment booking intent detection."""
        mock_get_config.return_value = mock_industry_config
        agent = UniversalVoiceAgent("plumbing", "test_client")
        
        with patch.object(agent, '_record_interaction', new_callable=AsyncMock):
            with patch.object(agent, '_record_metric', new_callable=AsyncMock):
                
                state = {
                    "customer_id": str(uuid.uuid4()),
                    "phone_number": "+15551234567",
                    "channel": "voice", 
                    "current_message": "I need to schedule an appointment for drain cleaning",
                    "conversation_context": {}
                }
                
                result = await agent.process(state)
                
                # Should detect booking intent
                assert "booking" in result["industry_context"]["intent"] or \
                       "appointment" in result["industry_context"]["intent"]
    
    @patch('src.agents.universal_voice_agent.get_industry_config')
    async def test_industry_adaptation(self, mock_get_config):
        """Test agent adapts to different industries."""
        # Test plumbing config
        plumbing_config = MagicMock(spec=IndustryConfig)
        plumbing_config.name = "plumbing"
        plumbing_config.display_name = "Plumbing Services"
        plumbing_config.urgency_keywords = ["burst", "flooding", "gas leak"]
        plumbing_config.service_types = []
        plumbing_config.qualification_questions = ["What plumbing issue?"]
        
        # Test real estate config  
        real_estate_config = MagicMock(spec=IndustryConfig)
        real_estate_config.name = "real_estate"
        real_estate_config.display_name = "Real Estate Services"
        real_estate_config.urgency_keywords = ["urgent", "closing tomorrow"]
        real_estate_config.service_types = []
        real_estate_config.qualification_questions = ["Buying or selling?"]
        
        mock_get_config.side_effect = [plumbing_config, real_estate_config]
        
        # Create agents for different industries
        plumbing_agent = UniversalVoiceAgent("plumbing", "test_client")
        real_estate_agent = UniversalVoiceAgent("real_estate", "test_client")
        
        assert plumbing_agent.industry_config.name == "plumbing"
        assert real_estate_agent.industry_config.name == "real_estate"
        assert plumbing_agent.industry_config != real_estate_agent.industry_config
    
    @patch('src.agents.universal_voice_agent.get_industry_config')
    async def test_error_handling(self, mock_get_config, mock_industry_config):
        """Test agent handles errors gracefully."""
        mock_get_config.return_value = mock_industry_config
        agent = UniversalVoiceAgent("plumbing", "test_client")
        
        # Test with invalid state
        invalid_state = {
            "customer_id": "invalid-uuid",  # Invalid UUID format
            "phone_number": "",  # Empty phone
            "channel": "unknown",  # Unknown channel
            "current_message": "",  # Empty message
            "conversation_context": {}
        }
        
        with patch.object(agent, '_record_interaction', new_callable=AsyncMock):
            with patch.object(agent, '_record_metric', new_callable=AsyncMock):
                
                # Should not raise exception
                result = await agent.process(invalid_state)
                
                # Should have some response even with invalid input
                assert "response" in result
                assert "industry_context" in result
    
    @patch('src.agents.universal_voice_agent.get_industry_config')
    async def test_context_persistence(self, mock_get_config, mock_industry_config):
        """Test conversation context is maintained."""
        mock_get_config.return_value = mock_industry_config
        agent = UniversalVoiceAgent("plumbing", "test_client")
        
        initial_context = {"previous_interaction": "greeting"}
        
        with patch.object(agent, '_record_interaction', new_callable=AsyncMock):
            with patch.object(agent, '_record_metric', new_callable=AsyncMock):
                
                state = {
                    "customer_id": str(uuid.uuid4()),
                    "phone_number": "+15551234567",
                    "channel": "voice",
                    "current_message": "Hello, I need help",
                    "conversation_context": initial_context
                }
                
                result = await agent.process(state)
                
                # Context should be preserved and enhanced
                final_context = result["conversation_context"] 
                assert "industry_processed" in final_context
                assert final_context["industry_name"] == "plumbing"