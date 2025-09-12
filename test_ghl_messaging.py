#!/usr/bin/env python3
"""
Test GHL messaging functionality locally
Run this to test if messages are being sent properly through GoHighLevel
"""
import asyncio
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_ghl_message_sending():
    """Test GHL message sending with your contact info"""
    try:
        # Import the Integration Orchestrator
        from src.agents.optimal.integration_orchestrator_agent import IntegrationOrchestratorAgent
        from src.core.multilingual_state import (
            MultilingualAgentState, MultilingualResponse, Channel, 
            SupportedLanguage, MultilingualMessage, MessageDirection
        )
        
        print("🧪 Testing GHL Message Sending...")
        
        # Create test state with your contact info
        test_customer_id = input("Enter your GHL contact ID (or phone number): ").strip()
        test_message_content = input("Enter test message to send (or press Enter for default): ").strip()
        
        if not test_message_content:
            test_message_content = "🧪 Test message from optimal agents - GHL integration working!"
        
        # Create test message
        test_message = MultilingualMessage(
            content="Test customer message",
            detected_language=SupportedLanguage.ENGLISH,
            confidence=1.0,
            direction=MessageDirection.INBOUND,
            channel=Channel.SMS
        )
        
        # Create response to send
        test_response = MultilingualResponse(
            primary_language=SupportedLanguage.ENGLISH,
            content=test_message_content,
            channel=Channel.SMS,
            culturally_adapted=False
        )
        
        # Create test state
        state = MultilingualAgentState(
            customer_id=test_customer_id,
            current_message=test_message,
            channel=Channel.SMS,
            customer_profile=None,
            conversation_history=[],
            industry_catalog=None,
            intent_analysis=None,
            language_detection={"detected_language": "en", "confidence": 1.0},
            appointment_request=None,
            contact_updates=None,
            payment_operations=None,
            crm_operations=[],
            outbound_campaigns=[],
            responses_to_send=[test_response],
            next_agent="integration_orchestrator",
            completed=False,
            requires_human_escalation=False,
            errors=[]
        )
        
        print(f"📱 Attempting to send message to contact: {test_customer_id}")
        print(f"📄 Message content: {test_message_content}")
        
        # Create and run Integration Orchestrator
        orchestrator = IntegrationOrchestratorAgent()
        result_state = await orchestrator(state)
        
        # Check results
        if result_state["completed"] and not result_state["errors"]:
            print("✅ SUCCESS: Message sent successfully!")
            print("📱 Check your phone/GHL conversation to confirm receipt")
        else:
            print("❌ FAILED: Message sending failed")
            if result_state["errors"]:
                print("Errors:")
                for error in result_state["errors"]:
                    print(f"  - {error}")
        
        return result_state
        
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_ghl_integration_directly():
    """Test GHL integration directly"""
    try:
        from src.integrations.ghl_integration import GHLIntegration
        from src.core.crm_config import get_crm_config
        
        print("\n🔧 Testing GHL Integration Directly...")
        
        # Get your contact info
        contact_id = input("Enter your GHL contact ID: ").strip()
        test_message = input("Enter test message (or press Enter for default): ").strip()
        
        if not test_message:
            test_message = "🔧 Direct GHL test - integration working!"
        
        # Get GHL configuration
        ghl_config = get_crm_config("ghl", "tennessee_standard")
        ghl = GHLIntegration(ghl_config)
        await ghl.authenticate()
        
        print(f"📱 Sending direct message to contact: {contact_id}")
        
        # Send message
        result = await ghl.send_message(
            contact_id=contact_id,
            message=test_message,
            channel_type="SMS"
        )
        
        if result and result.get("success"):
            print("✅ SUCCESS: Direct GHL message sent!")
            print("📱 Check your phone to confirm receipt")
        else:
            print("❌ FAILED: Direct GHL message failed")
            print(f"Result: {result}")
        
        return result
        
    except Exception as e:
        print(f"❌ Direct test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("🧪 GHL Messaging Test Suite")
    print("=" * 50)
    
    choice = input("Choose test:\n1. Test full optimal agent flow\n2. Test GHL integration directly\nEnter choice (1 or 2): ").strip()
    
    if choice == "1":
        asyncio.run(test_ghl_message_sending())
    elif choice == "2":
        asyncio.run(test_ghl_integration_directly())
    else:
        print("Testing both...")
        asyncio.run(test_ghl_message_sending())
        print("\n" + "="*50 + "\n")
        asyncio.run(test_ghl_integration_directly())