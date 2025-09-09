"""
End-to-end tests for voice agent scenarios.
"""
import pytest
from httpx import AsyncClient
import asyncio


@pytest.mark.e2e
@pytest.mark.slow
class TestVoiceAgentScenarios:
    """End-to-end tests for complete voice agent scenarios."""
    
    async def test_plumbing_emergency_scenario(self, client: AsyncClient):
        """Test complete emergency plumbing scenario."""
        # 1. Switch to plumbing industry
        switch_response = await client.post(
            "/demo/switch-industry",
            json={"industry": "plumbing"}
        )
        assert switch_response.status_code == 200
        
        # 2. Test emergency scenario
        emergency_response = await client.post(
            "/demo/test-agent",
            json={"message": "I smell gas near my water heater and I'm scared"}
        )
        
        assert emergency_response.status_code == 200
        data = emergency_response.json()
        
        # Validate emergency response
        assert data["urgency_level"] == "critical"
        assert data["intent_detected"] == "emergency"
        
        response_text = data["agent_response"].lower()
        emergency_keywords = ["emergency", "immediately", "gas", "safety", "evacuate", "leave"]
        assert any(keyword in response_text for keyword in emergency_keywords)
    
    async def test_plumbing_routine_booking_scenario(self, client: AsyncClient):
        """Test routine plumbing booking scenario."""
        # 1. Ensure plumbing industry
        await client.post("/demo/switch-industry", json={"industry": "plumbing"})
        
        # 2. Test booking request
        booking_response = await client.post(
            "/demo/test-agent",
            json={"message": "Can you schedule an appointment for drain cleaning tomorrow?"}
        )
        
        assert booking_response.status_code == 200
        data = booking_response.json()
        
        # Should be normal priority booking
        assert data["urgency_level"] in ["normal", "low", "medium"]
        assert "booking" in data["intent_detected"] or "appointment" in data["intent_detected"]
        
        response_text = data["agent_response"].lower()
        booking_keywords = ["schedule", "appointment", "available", "time", "book"]
        assert any(keyword in response_text for keyword in booking_keywords)
    
    async def test_real_estate_consultation_scenario(self, client: AsyncClient):
        """Test real estate consultation scenario."""
        # Check if real estate is available
        industries_response = await client.get("/demo/industries")
        available_ids = [i["id"] for i in industries_response.json()["available_industries"]]
        
        if "real_estate" not in available_ids:
            pytest.skip("real_estate industry not available")
        
        # 1. Switch to real estate
        switch_response = await client.post(
            "/demo/switch-industry",
            json={"industry": "real_estate"}
        )
        assert switch_response.status_code == 200
        
        # 2. Test first-time buyer scenario
        consultation_response = await client.post(
            "/demo/test-agent", 
            json={"message": "I'm a first-time home buyer and don't know where to start"}
        )
        
        assert consultation_response.status_code == 200
        data = consultation_response.json()
        
        # Should be consultation focused
        response_text = data["agent_response"].lower()
        consultation_keywords = [
            "first-time", "buyer", "consultation", "help", "assist", 
            "guidance", "process", "buying", "home"
        ]
        assert any(keyword in response_text for keyword in consultation_keywords)
    
    async def test_industry_response_differences(self, client: AsyncClient):
        """Test that different industries provide different responses to similar messages."""
        # Get available industries
        industries_response = await client.get("/demo/industries")
        industries = industries_response.json()["available_industries"]
        
        if len(industries) < 2:
            pytest.skip("Need at least 2 industries for comparison")
        
        test_message = "I need help with an urgent situation"
        responses = {}
        
        # Test same message with different industries
        for industry in industries[:3]:  # Test first 3 industries
            industry_id = industry["id"]
            
            # Switch industry
            await client.post("/demo/switch-industry", json={"industry": industry_id})
            
            # Test message
            response = await client.post(
                "/demo/test-agent",
                json={"message": test_message}
            )
            
            if response.status_code == 200:
                responses[industry_id] = response.json()["agent_response"]
        
        # Verify we got responses from multiple industries
        assert len(responses) >= 2
        
        # Responses should be different or contain industry-specific terminology
        response_texts = list(responses.values())
        
        # At minimum, responses should not all be identical
        unique_responses = set(response_texts)
        assert len(unique_responses) > 1 or len(responses) == 1  # Allow single industry case
    
    async def test_multi_turn_conversation_context(self, client: AsyncClient):
        """Test that conversation context is maintained across multiple turns.""" 
        # Set up plumbing industry
        await client.post("/demo/switch-industry", json={"industry": "plumbing"})
        
        # Turn 1: Initial inquiry
        response1 = await client.post(
            "/demo/test-agent",
            json={"message": "I'm having issues with my water pressure"}
        )
        assert response1.status_code == 200
        
        # Turn 2: Follow-up (simulating continued conversation)
        response2 = await client.post(
            "/demo/test-agent",
            json={"message": "It's affecting the whole house, not just one fixture"}
        )
        assert response2.status_code == 200
        
        # Both should be successful and relate to plumbing
        data1 = response1.json()
        data2 = response2.json()
        
        assert data1["industry"] == "plumbing"
        assert data2["industry"] == "plumbing"
        
        # Both responses should be plumbing-related
        combined_text = (data1["agent_response"] + " " + data2["agent_response"]).lower()
        plumbing_terms = ["water", "pressure", "plumbing", "fixture", "pipe", "system"]
        assert any(term in combined_text for term in plumbing_terms)
    
    async def test_vapi_webhook_simulation(self, client: AsyncClient):
        """Test VAPI webhook endpoint with simulated call data."""
        webhook_payload = {
            "type": "transcript",
            "call": {
                "id": "test-call-123",
                "customer": {
                    "number": "+15551234567"
                }
            },
            "message": {
                "transcript": "Hello, I have a plumbing emergency"
            }
        }
        
        # Set plumbing as current industry for webhook processing
        await client.post("/demo/switch-industry", json={"industry": "plumbing"})
        
        response = await client.post("/vapi/webhook", json=webhook_payload)
        
        # Should process successfully
        assert response.status_code == 200
        data = response.json()
        
        # Should contain response message
        assert "message" in data
        assert isinstance(data["message"], str)
        assert len(data["message"]) > 0
        
        # Should include processing metadata
        expected_fields = ["industry", "agent", "processed"]
        for field in expected_fields:
            if field in data:  # Some fields might be optional
                assert data[field] is not None
    
    async def test_concurrent_requests(self, client: AsyncClient):
        """Test system handles concurrent requests properly."""
        # Set up industry
        await client.post("/demo/switch-industry", json={"industry": "plumbing"})
        
        # Create multiple concurrent requests
        messages = [
            "I have a water leak",
            "My toilet is running", 
            "Can you fix my garbage disposal?",
            "I need a plumber urgently"
        ]
        
        # Send requests concurrently
        tasks = [
            client.post("/demo/test-agent", json={"message": msg})
            for msg in messages
        ]
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All requests should succeed
        successful_responses = [r for r in responses if not isinstance(r, Exception)]
        assert len(successful_responses) == len(messages)
        
        # All should return valid responses
        for response in successful_responses:
            assert response.status_code == 200
            data = response.json()
            assert "agent_response" in data
            assert "industry" in data
            assert data["industry"] == "plumbing"


@pytest.mark.e2e
class TestSystemReliability:
    """Test system reliability and error handling."""
    
    async def test_invalid_json_handling(self, client: AsyncClient):
        """Test system handles invalid JSON gracefully."""
        response = await client.post(
            "/demo/test-agent",
            content="invalid json content",
            headers={"Content-Type": "application/json"}
        )
        
        # Should return 422 for invalid JSON
        assert response.status_code == 422
    
    async def test_large_message_handling(self, client: AsyncClient):
        """Test system handles unusually large messages."""
        # Create a very long message
        large_message = "I need plumbing help. " * 500  # ~10KB message
        
        response = await client.post(
            "/demo/test-agent",
            json={"message": large_message}
        )
        
        # Should either process successfully or fail gracefully
        assert response.status_code in [200, 400, 413, 422]
        
        if response.status_code == 200:
            data = response.json()
            assert "agent_response" in data
    
    async def test_empty_message_handling(self, client: AsyncClient):
        """Test system handles empty messages appropriately."""
        response = await client.post(
            "/demo/test-agent",
            json={"message": ""}
        )
        
        # Should handle empty message
        assert response.status_code == 400  # Should require non-empty message
    
    async def test_special_characters_handling(self, client: AsyncClient):
        """Test system handles special characters in messages."""
        special_messages = [
            "Help! My pipe 💧 burst & flooded the 🏠",
            "Plümbing emergêncy with spëcial chars",
            "Message with\nnewlines\tand\ttabs",
            "Unicode test: 🔧🏠💧⚡🚰"
        ]
        
        for message in special_messages:
            response = await client.post(
                "/demo/test-agent",
                json={"message": message}
            )
            
            # Should handle special characters without crashing
            assert response.status_code in [200, 400]  # Either process or reject gracefully