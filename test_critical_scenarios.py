#!/usr/bin/env python3
"""
Test critical scenarios for the multi-agent system
Tests the fixes we implemented for common edge cases
"""
import asyncio
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_scenario(scenario_name: str, message: str, contact_id: str = "test_contact_123"):
    """Test a specific scenario"""
    print(f"\n{'='*60}")
    print(f"🧪 Testing: {scenario_name}")
    print(f"📝 Message: '{message}'")
    print(f"👤 Contact: {contact_id}")
    print('='*60)
    
    try:
        from src.core.optimal_langraph_flow import OptimalLangGraphFlow
        
        # Create webhook data
        webhook_data = {
            "contact_id": contact_id,
            "message": {"body": message},
            "channel": "sms",
            "webhook_type": "InboundMessage"
        }
        
        # Process through the optimal flow
        flow = OptimalLangGraphFlow()
        result = await flow.process_webhook(webhook_data)
        
        print(f"\n✅ Result:")
        print(f"   Success: {result.get('success')}")
        print(f"   Responses sent: {result.get('responses_sent')}")
        print(f"   CRM operations: {result.get('crm_operations')}")
        if result.get('errors'):
            print(f"   ❌ Errors: {result.get('errors')}")
        
        return result
        
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}

async def run_all_tests():
    """Run all critical scenario tests"""
    print("🧪 MULTI-AGENT SYSTEM CRITICAL SCENARIO TESTS")
    print("=" * 80)
    
    test_scenarios = [
        # 1. Partial contact update (should ask for clarification)
        ("Partial Contact Update - No Data", "Please update my address"),
        ("Partial Contact Update - Phone", "I need to update my phone number"),
        ("Partial Contact Update - Email", "Can you change my email?"),
        
        # 2. Full contact update (should process and confirm)
        ("Full Contact Update", "My new address is 123 Main Street, Nashville TN 37201"),
        ("Phone Update with Data", "Please update my phone to 615-555-1234"),
        
        # 3. Empty message handling
        ("Empty Message", ""),
        ("Whitespace Only", "   "),
        
        # 4. Appointment scenarios
        ("Appointment Booking", "I need to schedule an appointment for next Tuesday"),
        ("Appointment Reschedule - No Time", "Can we reschedule my appointment?"),
        ("Appointment Reschedule - With Time", "Move my appointment to Friday at 3pm"),
        
        # 5. Emergency scenarios
        ("Plumbing Emergency", "Help! Water is flooding my basement!"),
        ("HVAC Emergency", "No AC and it's 95 degrees with elderly parent"),
        
        # 6. Multi-language
        ("Spanish Message", "Necesito una cita para mañana"),
        ("Mixed Language", "Hola, I need to update mi dirección"),
        
        # 7. General inquiries
        ("Service Inquiry", "What services do you offer?"),
        ("Pricing Question", "How much does a drain cleaning cost?"),
        
        # 8. Edge cases
        ("Multiple Intents", "Cancel my appointment and also update my phone number"),
        ("Context Switch", "Actually forget that, I need something else"),
        ("Very Long Message", "I have a complex situation " + "with multiple issues " * 20)
    ]
    
    results = []
    for scenario_name, message in test_scenarios:
        result = await test_scenario(scenario_name, message)
        results.append({
            "scenario": scenario_name,
            "success": result.get("success", False),
            "responses": result.get("responses_sent", 0),
            "errors": result.get("errors", [])
        })
        
        # Small delay between tests
        await asyncio.sleep(1)
    
    # Summary
    print("\n" + "="*80)
    print("📊 TEST SUMMARY")
    print("="*80)
    
    total_tests = len(results)
    successful = sum(1 for r in results if r["success"])
    failed = total_tests - successful
    
    print(f"\nTotal Tests: {total_tests}")
    print(f"✅ Passed: {successful}")
    print(f"❌ Failed: {failed}")
    print(f"Success Rate: {(successful/total_tests)*100:.1f}%")
    
    if failed > 0:
        print("\n❌ Failed Tests:")
        for result in results:
            if not result["success"]:
                print(f"   - {result['scenario']}: {result['errors']}")
    
    # Check specific fixes
    print("\n🔍 Critical Fix Verification:")
    
    # Check clarification flow
    clarification_tests = [r for r in results if "Partial" in r["scenario"] and "No Data" in r["scenario"]]
    if clarification_tests and clarification_tests[0]["responses"] > 0:
        print("✅ Clarification flow working (asks for missing info)")
    else:
        print("❌ Clarification flow NOT working")
    
    # Check empty message handling
    empty_tests = [r for r in results if "Empty" in r["scenario"] or "Whitespace" in r["scenario"]]
    if all(t["success"] for t in empty_tests):
        print("✅ Empty message handling working (no crashes)")
    else:
        print("❌ Empty message handling has issues")
    
    # Check response generation
    response_count = sum(r["responses"] for r in results)
    print(f"\n📨 Total responses generated: {response_count}")
    if response_count > 0:
        print("✅ Response generation is working")
    else:
        print("❌ Response generation issues detected")

if __name__ == "__main__":
    asyncio.run(run_all_tests())