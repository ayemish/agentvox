"""
Pytest test suite for home service company AI agent scenarios.
Tests the LangGraph architecture with realistic customer interactions.
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, Mock
from typing import Dict, Any

from src.agents.master_orchestrator import MasterOrchestrator
from src.agents.communication_agent import CommunicationAgent
from src.agents.crm_integration_agent import CRMIntegrationAgent
from src.core.agent_state import create_initial_state, ChannelType, ContactData


@pytest.fixture
def mock_contact_data():
    """Mock contact data for testing"""
    return ContactData(
        customer_id="test_contact_123",
        first_name="John",
        last_name="Smith", 
        email="john@example.com",
        phone="+15551234567",
        address1="123 Main Street",
        city="Anytown",
        state="VA",
        postal_code="12345"
    )


@pytest.fixture
def sample_state():
    """Sample state for testing"""
    return create_initial_state(
        request_id="test_123",
        customer_id="test_contact_123",
        current_message="Test message",
        channel=ChannelType.SMS,
        industry_name="plumbing"
    )


class TestBusinessInformationScenarios:
    """Test business information inquiries"""
    
    @pytest.mark.asyncio
    async def test_hours_inquiry(self, sample_state):
        """Test: What are your hours?"""
        sample_state["current_message"] = "What are your hours?"
        
        orchestrator = MasterOrchestrator("plumbing", "tennessee_standard")
        
        # Mock CRM integration to avoid external calls
        orchestrator._execute_agent = AsyncMock()
        orchestrator._execute_agent.side_effect = [
            {"contact_data": None},  # CRM Integration Agent response
            {"response": {"message": "Our hours are Monday-Friday 8AM-6PM, weekends 9AM-5PM"}}  # Communication Agent
        ]
        
        result = await orchestrator.process(sample_state)
        
        assert result is not None
        assert "hours" in result.get("response", {}).get("message", "").lower()
        
    @pytest.mark.asyncio 
    async def test_service_area_inquiry(self, sample_state):
        """Test: Do you service [area]?"""
        sample_state["current_message"] = "Do you service Great Falls VA?"
        
        orchestrator = MasterOrchestrator("plumbing", "tennessee_standard")
        orchestrator._execute_agent = AsyncMock()
        orchestrator._execute_agent.side_effect = [
            {"contact_data": None},
            {"response": {"message": "Yes, we service Great Falls VA and surrounding areas"}}
        ]
        
        result = await orchestrator.process(sample_state)
        
        assert result is not None
        response_msg = result.get("response", {}).get("message", "").lower()
        assert "great falls" in response_msg or "service" in response_msg


class TestAppointmentManagementScenarios:
    """Test appointment-related interactions"""
    
    @pytest.mark.asyncio
    async def test_appointment_booking_request(self, sample_state):
        """Test: I need to book an appointment"""
        sample_state["current_message"] = "I need to schedule a service call"
        
        orchestrator = MasterOrchestrator("plumbing", "tennessee_standard") 
        orchestrator._execute_agent = AsyncMock()
        orchestrator._execute_agent.side_effect = [
            {"contact_data": None},  # CRM enrichment
            {"response": {"message": "I can help you schedule an appointment. What type of service do you need?"}}  # Should route to appointment agent
        ]
        
        result = await orchestrator.process(sample_state)
        
        assert result is not None
        response_msg = result.get("response", {}).get("message", "").lower()
        assert any(word in response_msg for word in ["appointment", "schedule", "service"])
    
    @pytest.mark.asyncio
    async def test_appointment_inquiry(self, sample_state, mock_contact_data):
        """Test: When is my next appointment?"""
        sample_state["current_message"] = "When is my next appointment?"
        sample_state["contact_data"] = mock_contact_data
        
        orchestrator = MasterOrchestrator("plumbing", "tennessee_standard")
        orchestrator._execute_agent = AsyncMock()
        orchestrator._execute_agent.side_effect = [
            {"contact_data": mock_contact_data},
            {"response": {"message": "You have an appointment scheduled for Thursday at 2:00 PM"}}
        ]
        
        result = await orchestrator.process(sample_state)
        
        assert result is not None
        # Should route to appointment agent
        assert result.get("response") is not None


class TestContactInformationScenarios:
    """Test customer information management"""
    
    @pytest.mark.asyncio
    async def test_address_inquiry_with_contact_data(self, sample_state, mock_contact_data):
        """Test: What address do you have on file? (with contact data)"""
        sample_state["current_message"] = "What address do you have on file for me?"
        
        # Create Communication Agent and test state-based contact info
        comm_agent = CommunicationAgent("plumbing", "tennessee_standard")
        
        # Add contact data to state
        sample_state["contact_data"] = mock_contact_data
        
        # Test the new state-based method
        contact_info = comm_agent._get_contact_info_from_state(sample_state)
        
        assert contact_info != ""
        assert "123 Main Street" in contact_info
        assert "Anytown, VA 12345" in contact_info
        assert "John Smith" in contact_info
    
    @pytest.mark.asyncio
    async def test_address_inquiry_without_contact_data(self, sample_state):
        """Test: What address do you have on file? (without contact data)"""
        sample_state["current_message"] = "What address do you have on file for me?"
        sample_state["webhook_data"] = {
            "first_name": "Jane",
            "last_name": "Doe",
            "phone": "+15559876543",
            "address1": "456 Oak Ave",
            "city": "Springfield", 
            "state": "VA",
            "postal_code": "54321"
        }
        
        comm_agent = CommunicationAgent("plumbing", "tennessee_standard")
        
        # Should fall back to webhook data
        contact_info = comm_agent._get_contact_info_from_state(sample_state)
        
        assert contact_info != ""
        assert "456 Oak Ave" in contact_info
        assert "Jane Doe" in contact_info


class TestIndustrySpecificScenarios:
    """Test industry-specific scenarios (plumbing)"""
    
    @pytest.mark.asyncio
    async def test_emergency_plumbing_request(self, sample_state):
        """Test: My water heater is leaking - emergency!"""
        sample_state["current_message"] = "This is an emergency! My water heater is leaking all over the basement"
        
        orchestrator = MasterOrchestrator("plumbing", "tennessee_standard")
        orchestrator._execute_agent = AsyncMock()
        orchestrator._execute_agent.side_effect = [
            {"contact_data": None},
            {"response": {"message": "This sounds like an emergency. We can have someone out within 2 hours."}}
        ]
        
        result = await orchestrator.process(sample_state)
        
        # Should detect emergency intent and high priority
        assert result.get("priority_level", 0) >= 4 or result.get("is_emergency", False)
    
    @pytest.mark.asyncio
    async def test_routine_service_request(self, sample_state):
        """Test: Need drain cleaning"""
        sample_state["current_message"] = "My kitchen sink drains slowly, can someone take a look?"
        
        orchestrator = MasterOrchestrator("plumbing", "tennessee_standard")
        orchestrator._execute_agent = AsyncMock()
        orchestrator._execute_agent.side_effect = [
            {"contact_data": None},
            {"response": {"message": "I can help you schedule a drain cleaning service."}}
        ]
        
        result = await orchestrator.process(sample_state)
        
        assert result is not None
        # Should not be emergency priority
        assert result.get("priority_level", 0) < 4


class TestAgentOrchestration:
    """Test the LangGraph agent orchestration"""
    
    @pytest.mark.asyncio
    async def test_crm_agent_called_first(self, sample_state):
        """Test that CRM Integration Agent is called first for contact data"""
        orchestrator = MasterOrchestrator("plumbing", "tennessee_standard")
        
        # Track agent execution order
        agent_calls = []
        
        async def mock_execute_agent(agent_name, state, updates):
            agent_calls.append(agent_name)
            if agent_name == "crm_integration":
                return {"contact_data": ContactData(customer_id="test", first_name="Test")}
            return {"response": {"message": "Test response"}}
        
        orchestrator._execute_agent = mock_execute_agent
        
        await orchestrator.process(sample_state)
        
        # CRM Integration Agent should be called first
        assert len(agent_calls) >= 2
        assert agent_calls[0] == "crm_integration"
    
    @pytest.mark.asyncio 
    async def test_contact_data_enrichment(self, sample_state):
        """Test that contact data is properly enriched in state"""
        crm_agent = CRMIntegrationAgent("plumbing", "tennessee_standard")
        
        # Mock the CRM integration
        crm_agent.crm_integration = AsyncMock()
        crm_agent.crm_integration.authenticate.return_value = True
        crm_agent.crm_integration.get_contact.return_value = {
            "contact": {
                "id": "test_123",
                "firstName": "John",
                "lastName": "Smith",
                "phone": "+15551234567",
                "email": "john@example.com",
                "address1": "123 Main St",
                "city": "Anytown",
                "state": "VA", 
                "postalCode": "12345"
            }
        }
        crm_agent.crm_integration.close = AsyncMock()
        
        # Test the get_contact_data task
        sample_state["task"] = "get_contact_data"
        result = await crm_agent.process(sample_state)
        
        # Should return contact data
        contact_data = result.get("contact_data")
        assert contact_data is not None
        assert contact_data.first_name == "John"
        assert contact_data.get_formatted_address() == "123 Main St, Anytown, VA 12345"


@pytest.mark.asyncio
async def test_full_scenario_integration(mock_contact_data):
    """Integration test: Full customer interaction flow"""
    
    # Simulate: "What address do you have on file for me?"
    state = create_initial_state(
        request_id="integration_test",
        customer_id="test_contact_123", 
        current_message="What address do you have on file for me?",
        channel=ChannelType.SMS,
        industry_name="plumbing"
    )
    
    # Mock the full orchestration
    orchestrator = MasterOrchestrator("plumbing", "tennessee_standard")
    
    call_count = 0
    async def mock_execute_agent(agent_name, state_arg, updates):
        nonlocal call_count
        call_count += 1
        
        if agent_name == "crm_integration" and call_count == 1:
            # First call should be CRM enrichment
            return {"contact_data": mock_contact_data}
        elif agent_name == "communication" and call_count == 2:
            # Second call should be Communication Agent with enriched state
            contact_info = mock_contact_data.get_contact_info_summary()
            return {"response": {"message": f"Here's your contact information: {contact_info}"}}
        
        return {}
    
    orchestrator._execute_agent = mock_execute_agent
    
    result = await orchestrator.process(state)
    
    # Verify full flow
    assert call_count == 2  # CRM first, then Communication
    assert result.get("contact_data") is not None
    assert "123 Main Street" in result.get("response", {}).get("message", "")


# Performance test
@pytest.mark.asyncio 
@pytest.mark.slow
async def test_concurrent_requests():
    """Test system under concurrent load"""
    
    async def single_request():
        state = create_initial_state(
            request_id=f"load_test_{asyncio.current_task().get_name()}",
            customer_id="test_contact",
            current_message="What are your hours?", 
            channel=ChannelType.SMS,
            industry_name="plumbing"
        )
        
        orchestrator = MasterOrchestrator("plumbing", "tennessee_standard")
        orchestrator._execute_agent = AsyncMock(return_value={"response": {"message": "Test response"}})
        
        return await orchestrator.process(state)
    
    # Run 10 concurrent requests
    tasks = [single_request() for _ in range(10)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # All should succeed
    successful = [r for r in results if not isinstance(r, Exception)]
    assert len(successful) == 10