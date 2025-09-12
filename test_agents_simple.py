#!/usr/bin/env python3
"""
Simple test script for optimal agents
"""
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

async def test_language_intelligence():
    """Test language intelligence agent in isolation"""
    try:
        # Import required classes
        from src.agents.optimal.language_intelligence_agent import LanguageIntelligenceAgent
        from src.core.multilingual_state import MultilingualAgentState
        
        print("🧪 Testing Language Intelligence Agent")
        print("-" * 50)
        
        # Create minimal valid state with all required fields
        state = MultilingualAgentState({
            # Required fields
            'customer_id': 'test_customer_123',
            'current_message': {
                'content': '¡Necesito ayuda urgente con mi tubería que está goteando!',
                'direction': 'inbound',
                'timestamp': '2025-01-01T12:00:00Z',
                'channel': 'sms',
                'language': 'unknown',
                'metadata': {}
            },
            'channel': 'sms',
            
            # Optional fields with defaults
            'customer_profile': None,
            'conversation_history': [],
            'industry_catalog': None,
            'intent_analysis': None,
            'language_detection': None,
            'appointment_request': None,
            'contact_updates': None,
            'payment_operations': None,
            'crm_operations': [],
            'outbound_campaigns': [],
            'responses_to_send': [],
            'next_agent': 'customer_intelligence',
            'completed': False,
            'requires_human_escalation': False,
            'errors': []
        })
        
        print("✅ Created test state with Spanish message")
        print(f"   Message: '{state['current_message']['content']}'")
        
        # Initialize and test the agent
        agent = LanguageIntelligenceAgent()
        result_state = await agent(state)
        
        print("\n📊 Results:")
        print(f"   Language detected: {result_state.get('language_detection', {})}")
        print(f"   Intent analysis: {result_state.get('intent_analysis', {})}")
        print(f"   Next agent: {result_state.get('next_agent')}")
        print(f"   Errors: {result_state.get('errors', [])}")
        
        if result_state.get('errors'):
            print("❌ Test completed with errors")
            for error in result_state['errors']:
                print(f"     - {error}")
        else:
            print("✅ Test completed successfully")
            
        return result_state
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_imports_only():
    """Test if we can import all the agents"""
    print("🔍 Testing Imports Only")
    print("-" * 50)
    
    agents_to_test = [
        ('Language Intelligence', 'src.agents.optimal.language_intelligence_agent', 'LanguageIntelligenceAgent'),
        ('Customer Intelligence', 'src.agents.optimal.customer_intelligence_agent', 'CustomerIntelligenceAgent'),
        ('Appointment Intelligence', 'src.agents.optimal.appointment_intelligence_agent', 'AppointmentIntelligenceAgent'),
        ('Data Operations', 'src.agents.optimal.data_operations_agent', 'DataOperationsAgent'),
        ('Response Generation', 'src.agents.optimal.response_generation_agent', 'ResponseGenerationAgent'),
        ('Integration Orchestrator', 'src.agents.optimal.integration_orchestrator_agent', 'IntegrationOrchestratorAgent'),
    ]
    
    for name, module_path, class_name in agents_to_test:
        try:
            module = __import__(module_path, fromlist=[class_name])
            agent_class = getattr(module, class_name)
            agent = agent_class()
            print(f"✅ {name}: Import and instantiation successful")
        except Exception as e:
            print(f"❌ {name}: Failed - {e}")


async def test_basic_flow():
    """Test the basic optimal flow imports"""
    print("\n🔧 Testing Basic Flow Components")
    print("-" * 50)
    
    try:
        from src.core.optimal_langraph_flow import get_optimal_langraph_flow
        print("✅ Optimal LangGraph flow import successful")
        
        flow = get_optimal_langraph_flow()
        print("✅ Flow initialization successful")
        print(f"   Flow type: {type(flow).__name__}")
        
    except Exception as e:
        print(f"❌ Flow test failed: {e}")
        import traceback
        traceback.print_exc()


async def main():
    """Run all tests"""
    print("🚀 OPTIMAL AGENTS TESTING SUITE")
    print("=" * 60)
    
    # Test 1: Import tests
    await test_imports_only()
    
    # Test 2: Basic flow
    await test_basic_flow()
    
    # Test 3: Language Intelligence Agent
    result = await test_language_intelligence()
    
    print("\n" + "=" * 60)
    if result and not result.get('errors'):
        print("✅ All tests completed successfully!")
        print("🎯 The optimal system appears to be working correctly.")
    else:
        print("⚠️  Some tests had issues - review the errors above")
        print("🔧 The system may need adjustments before full deployment.")


if __name__ == "__main__":
    asyncio.run(main())