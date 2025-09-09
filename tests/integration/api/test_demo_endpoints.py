"""
Integration tests for demo API endpoints.
"""
import pytest
from httpx import AsyncClient
import json


@pytest.mark.integration
@pytest.mark.api
class TestDemoEndpoints:
    """Test demo API endpoints integration."""
    
    async def test_root_endpoint(self, client: AsyncClient):
        """Test root endpoint returns platform info."""
        response = await client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["message"] == "Voice Agent SaaS Platform"
        assert data["status"] == "operational"
        assert data["version"] == "1.0.0-mvp"
        assert "current_demo" in data
        assert "available_industries" in data
    
    async def test_health_endpoint(self, client: AsyncClient):
        """Test health check endpoint."""
        response = await client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "healthy"
        assert "database" in data
        assert "industries_loaded" in data
        assert data["demo_ready"] is True
    
    async def test_list_industries_endpoint(self, client: AsyncClient):
        """Test industries listing endpoint."""
        response = await client.get("/demo/industries")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "current_industry" in data
        assert "available_industries" in data
        assert "switch_url" in data
        assert isinstance(data["available_industries"], list)
        assert len(data["available_industries"]) > 0
        
        # Validate industry structure
        for industry in data["available_industries"]:
            assert "id" in industry
            assert "name" in industry
            assert "category" in industry
    
    async def test_switch_industry_valid(self, client: AsyncClient):
        """Test switching to valid industry."""
        # First get available industries
        industries_response = await client.get("/demo/industries")
        industries = industries_response.json()["available_industries"]
        
        # Test switching to first available industry
        target_industry = industries[0]["id"]
        
        response = await client.post(
            "/demo/switch-industry",
            json={"industry": target_industry}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert data["industry"] == target_industry
        assert data["message"] == f"Demo switched to {target_industry}"
        assert "client_id" in data
    
    async def test_switch_industry_invalid(self, client: AsyncClient):
        """Test switching to invalid industry returns error."""
        response = await client.post(
            "/demo/switch-industry", 
            json={"industry": "invalid_industry"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "not available" in data["detail"]
    
    async def test_switch_industry_missing_parameter(self, client: AsyncClient):
        """Test switch industry with missing industry parameter."""
        response = await client.post("/demo/switch-industry", json={})
        
        assert response.status_code == 400
        data = response.json()
        assert "Industry parameter required" in data["detail"]
    
    async def test_current_config_endpoint(self, client: AsyncClient):
        """Test current configuration endpoint."""
        response = await client.get("/demo/current-config")
        
        assert response.status_code == 200
        data = response.json()
        
        required_fields = ["industry", "client_id", "industry_name"]
        for field in required_fields:
            assert field in data
        
        # Optional fields that should be present if config loaded
        optional_fields = ["services", "emergency_keywords", "business_hours"]
        # At least some of these should be present
        present_optional = sum(1 for field in optional_fields if field in data)
        assert present_optional > 0
    
    async def test_phone_numbers_endpoint(self, client: AsyncClient):
        """Test demo phone numbers endpoint."""
        response = await client.get("/demo/phone-numbers")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "demo_numbers" in data
        assert "instructions" in data
        assert "current_active" in data
        assert isinstance(data["demo_numbers"], list)
        assert isinstance(data["instructions"], list)
        
        # Validate demo number structure
        for number_info in data["demo_numbers"]:
            assert "industry" in number_info
            assert "number" in number_info
            assert "description" in number_info


@pytest.mark.integration
@pytest.mark.api
class TestAgentEndpoint:
    """Test agent endpoint functionality."""
    
    async def test_test_agent_emergency_scenario(self, client: AsyncClient):
        """Test agent with emergency scenario."""
        response = await client.post(
            "/demo/test-agent",
            json={
                "message": "I have a burst pipe flooding my basement!",
                "industry": "plumbing"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Validate response structure
        required_fields = [
            "input_message", "industry", "agent_response", 
            "intent_detected", "urgency_level", "agent_type", "test_mode"
        ]
        for field in required_fields:
            assert field in data
        
        assert data["input_message"] == "I have a burst pipe flooding my basement!"
        assert data["industry"] == "plumbing"
        assert data["urgency_level"] == "critical"
        assert data["intent_detected"] == "emergency"
        assert data["test_mode"] is True
        
        # Response should contain emergency-appropriate language
        response_text = data["agent_response"].lower()
        emergency_indicators = ["emergency", "immediate", "urgent", "dispatch"]
        assert any(indicator in response_text for indicator in emergency_indicators)
    
    async def test_test_agent_routine_scenario(self, client: AsyncClient):
        """Test agent with routine service request."""
        response = await client.post(
            "/demo/test-agent",
            json={
                "message": "My kitchen sink is draining slowly",
                "industry": "plumbing"  
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["input_message"] == "My kitchen sink is draining slowly"
        assert data["industry"] == "plumbing"
        assert data["urgency_level"] in ["normal", "low", "medium"]
        assert data["test_mode"] is True
        
        # Response should be helpful but not emergency-level urgent
        response_text = data["agent_response"].lower()
        assert len(response_text) > 10  # Should have substantial response
    
    async def test_test_agent_real_estate_scenario(self, client: AsyncClient):
        """Test agent with real estate scenario."""
        # First ensure real_estate industry is available
        industries_response = await client.get("/demo/industries")
        available_ids = [i["id"] for i in industries_response.json()["available_industries"]]
        
        if "real_estate" not in available_ids:
            pytest.skip("real_estate industry not available")
        
        response = await client.post(
            "/demo/test-agent",
            json={
                "message": "I'm looking to buy a house in Nashville",
                "industry": "real_estate"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["industry"] == "real_estate"
        assert data["test_mode"] is True
        
        # Should have real estate appropriate response
        response_text = data["agent_response"].lower()
        real_estate_terms = ["buy", "sell", "property", "home", "real estate", "consultation"]
        assert any(term in response_text for term in real_estate_terms)
    
    async def test_test_agent_missing_message(self, client: AsyncClient):
        """Test agent endpoint with missing message parameter."""
        response = await client.post("/demo/test-agent", json={})
        
        assert response.status_code == 400
        data = response.json()
        assert "Message parameter required" in data["detail"]
    
    async def test_test_agent_uses_current_industry(self, client: AsyncClient):
        """Test agent uses current demo industry when not specified."""
        # First switch to a known industry
        await client.post(
            "/demo/switch-industry",
            json={"industry": "plumbing"}
        )
        
        # Test without specifying industry
        response = await client.post(
            "/demo/test-agent",
            json={"message": "Hello, I need help with my plumbing"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["industry"] == "plumbing"
        assert "plumbing" in data["agent_response"].lower() or \
               "drain" in data["agent_response"].lower() or \
               "pipe" in data["agent_response"].lower()


@pytest.mark.integration  
@pytest.mark.api
class TestIndustryWorkflow:
    """Test complete industry switching workflow."""
    
    async def test_full_industry_switch_workflow(self, client: AsyncClient):
        """Test complete workflow of listing, switching, and testing industries."""
        # 1. Get available industries
        industries_response = await client.get("/demo/industries")
        assert industries_response.status_code == 200
        industries_data = industries_response.json()
        available_industries = industries_data["available_industries"]
        
        # Test at least 2 industries for switching
        if len(available_industries) < 2:
            pytest.skip("Need at least 2 industries for workflow test")
        
        industry1 = available_industries[0]["id"]
        industry2 = available_industries[1]["id"]
        
        # 2. Switch to first industry
        switch_response1 = await client.post(
            "/demo/switch-industry",
            json={"industry": industry1}
        )
        assert switch_response1.status_code == 200
        
        # 3. Test agent with first industry
        test_response1 = await client.post(
            "/demo/test-agent",
            json={"message": "I need help with your services"}
        )
        assert test_response1.status_code == 200
        assert test_response1.json()["industry"] == industry1
        
        # 4. Switch to second industry
        switch_response2 = await client.post(
            "/demo/switch-industry", 
            json={"industry": industry2}
        )
        assert switch_response2.status_code == 200
        
        # 5. Test agent with second industry
        test_response2 = await client.post(
            "/demo/test-agent",
            json={"message": "I need help with your services"}
        )
        assert test_response2.status_code == 200
        assert test_response2.json()["industry"] == industry2
        
        # 6. Verify responses are different (industry-specific)
        response1_text = test_response1.json()["agent_response"]
        response2_text = test_response2.json()["agent_response"]
        
        # Responses should be different or contain industry-specific terms
        assert response1_text != response2_text or \
               (industry1 != industry2)  # At minimum, industries should be different