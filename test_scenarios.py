#!/usr/bin/env python3
"""
Comprehensive test scenarios for home service company AI agents.
Run this to test all major customer interaction patterns.
"""
import asyncio
import logging
from typing import Dict, Any, List
from datetime import datetime
import uuid

# Import our agent system
from src.agents.master_orchestrator import MasterOrchestrator
from src.core.agent_state import create_initial_state, ChannelType

logger = logging.getLogger(__name__)

class HomeServiceTestRunner:
    """Test runner for home service company scenarios"""
    
    def __init__(self, industry: str = "plumbing", client_id: str = "tennessee_standard"):
        self.industry = industry
        self.client_id = client_id
        self.test_contact_id = "MwsTWCWiZbrDfS2QPPBt"  # Your test contact
        
    async def run_all_scenarios(self):
        """Run all test scenarios and report results"""
        
        scenarios = [
            # Business Information
            {"category": "Business Info", "message": "What are your hours?", "channel": "sms"},
            {"category": "Business Info", "message": "Do you service Great Falls VA?", "channel": "sms"},
            {"category": "Business Info", "message": "What services do you offer?", "channel": "voice"},
            
            # Appointment Management  
            {"category": "Appointments", "message": "I need to book an appointment", "channel": "sms"},
            {"category": "Appointments", "message": "When is my next appointment?", "channel": "sms"},
            {"category": "Appointments", "message": "I need to reschedule my Tuesday appointment", "channel": "voice"},
            {"category": "Appointments", "message": "This is an emergency - when can you come?", "channel": "voice"},
            
            # Pricing & Estimates
            {"category": "Pricing", "message": "How much do you charge for drain cleaning?", "channel": "sms"},
            {"category": "Pricing", "message": "Can I get a quote for water heater replacement?", "channel": "voice"},
            {"category": "Pricing", "message": "Do you accept insurance?", "channel": "sms"},
            
            # Customer Information
            {"category": "Contact Updates", "message": "What address do you have on file for me?", "channel": "sms"},
            {"category": "Contact Updates", "message": "I need to update my address to 123 Oak Street, Falls Church VA 22042", "channel": "sms"},
            {"category": "Contact Updates", "message": "My phone number changed to 555-123-4567", "channel": "voice"},
            
            # Industry-Specific (Plumbing)
            {"category": "Service Issues", "message": "My water heater is leaking", "channel": "voice"},
            {"category": "Service Issues", "message": "The kitchen sink drain is completely clogged", "channel": "sms"},
            {"category": "Service Issues", "message": "I have no hot water in my house", "channel": "voice"},
            
            # Post-Service
            {"category": "Follow-up", "message": "I have a question about the work you did last week", "channel": "sms"},
            {"category": "Follow-up", "message": "Is the pipe repair covered under warranty?", "channel": "voice"},
        ]
        
        results = []
        
        print(f"🧪 Running {len(scenarios)} test scenarios for {self.industry} company...")
        print("=" * 60)
        
        for i, scenario in enumerate(scenarios, 1):
            print(f"\n[{i}/{len(scenarios)}] Testing: {scenario['category']}")
            print(f"Message: \"{scenario['message']}\"")
            print(f"Channel: {scenario['channel']}")
            
            try:
                result = await self._run_scenario(scenario)
                results.append({
                    "scenario": scenario,
                    "result": result,
                    "success": result.get("success", False)
                })
                
                # Display result
                if result.get("success"):
                    print(f"✅ SUCCESS")
                    if result.get("response_message"):
                        print(f"Response: {result['response_message'][:100]}...")
                else:
                    print(f"❌ FAILED: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                print(f"❌ EXCEPTION: {str(e)}")
                results.append({
                    "scenario": scenario,
                    "result": {"success": False, "error": str(e)},
                    "success": False
                })
            
            print("-" * 40)
        
        # Summary
        self._print_summary(results)
        return results
    
    async def _run_scenario(self, scenario: Dict[str, Any]) -> Dict[str, Any]:
        """Run a single test scenario"""
        
        # Create initial state
        request_id = str(uuid.uuid4())
        state = create_initial_state(
            request_id=request_id,
            customer_id=self.test_contact_id,
            current_message=scenario["message"],
            channel=ChannelType(scenario["channel"]),
            industry_name=self.industry,
            client_id=self.client_id
        )
        
        # Add mock webhook data
        state["webhook_data"] = {
            "contact_id": self.test_contact_id,
            "first_name": "Test",
            "last_name": "Customer", 
            "phone": "+12025400350",
            "email": "test@example.com"
        }
        
        # Run through Master Orchestrator
        orchestrator = MasterOrchestrator(self.industry, self.client_id)
        
        try:
            final_state = await orchestrator.process(state)
            
            response = final_state.get("response", {})
            success = bool(response and not final_state.get("errors"))
            
            return {
                "success": success,
                "response_message": response.get("message", "") if response else "",
                "agents_involved": final_state.get("agents_involved", []),
                "contact_data_populated": bool(final_state.get("contact_data")),
                "intent_detected": final_state.get("intent"),
                "errors": final_state.get("errors", []),
                "processing_time": final_state.get("processing_time_ms", 0)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "response_message": "",
                "agents_involved": [],
                "contact_data_populated": False
            }
    
    def _print_summary(self, results: List[Dict]):
        """Print test summary"""
        
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(results)
        successful_tests = sum(1 for r in results if r["success"])
        failed_tests = total_tests - successful_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Successful: {successful_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(successful_tests/total_tests)*100:.1f}%")
        
        # Group by category
        categories = {}
        for result in results:
            category = result["scenario"]["category"]
            if category not in categories:
                categories[category] = {"total": 0, "success": 0}
            categories[category]["total"] += 1
            if result["success"]:
                categories[category]["success"] += 1
        
        print("\n📂 BY CATEGORY:")
        for category, stats in categories.items():
            success_rate = (stats["success"]/stats["total"])*100
            print(f"  {category}: {stats['success']}/{stats['total']} ({success_rate:.1f}%)")
        
        # Show failures
        if failed_tests > 0:
            print(f"\n❌ FAILED SCENARIOS:")
            for result in results:
                if not result["success"]:
                    scenario = result["scenario"]
                    error = result["result"].get("error", "Unknown error")
                    print(f"  • {scenario['category']}: \"{scenario['message']}\" - {error}")


async def main():
    """Run comprehensive home service tests"""
    
    # Test different industries
    industries = [
        ("plumbing", "Plumbing Company"),
        # Add more when ready: ("hvac", "HVAC Company"), ("roofing", "Roofing Company")
    ]
    
    for industry_key, industry_name in industries:
        print(f"\n🏠 TESTING {industry_name.upper()}")
        print("=" * 60)
        
        runner = HomeServiceTestRunner(industry=industry_key)
        results = await runner.run_all_scenarios()
        
        # Save results for analysis
        import json
        with open(f"test_results_{industry_key}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", "w") as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"\n💾 Results saved to test_results_{industry_key}_*.json")


if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    asyncio.run(main())