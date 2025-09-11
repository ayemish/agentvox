"""
Testing utilities with LangSmith integration for observability and debugging.
"""
import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import os

from langsmith import Client
from langsmith.run_trees import RunTree

from .langsmith_config import get_langsmith_client

logger = logging.getLogger(__name__)


class AgentTestTracer:
    """LangSmith-integrated tracer for agent testing"""
    
    def __init__(self, test_suite_name: str = "home_service_agent_tests"):
        self.test_suite_name = test_suite_name
        self.langsmith_client = get_langsmith_client()
        self.test_runs: List[RunTree] = []
        
    async def trace_scenario_test(
        self,
        scenario_name: str,
        scenario_data: Dict[str, Any],
        test_function,
        *args,
        **kwargs
    ) -> Dict[str, Any]:
        """Trace a single scenario test with LangSmith"""
        
        # Create run tree for this test
        run_tree = RunTree(
            name=f"scenario_test_{scenario_name}",
            run_type="test",
            inputs={
                "scenario_name": scenario_name,
                "test_data": scenario_data,
                "industry": kwargs.get("industry", "plumbing"),
                "channel": scenario_data.get("channel", "sms")
            },
            project_name=f"voice_agent_testing_{datetime.now().strftime('%Y_%m_%d')}"
        )
        
        try:
            # Execute the test function
            start_time = datetime.now()
            result = await test_function(*args, **kwargs)
            end_time = datetime.now()
            
            # Capture results
            processing_time = (end_time - start_time).total_seconds() * 1000
            
            run_tree.end(
                outputs={
                    "success": result.get("success", False),
                    "response_message": result.get("response_message", ""),
                    "agents_involved": result.get("agents_involved", []),
                    "intent_detected": result.get("intent_detected"),
                    "contact_data_populated": result.get("contact_data_populated", False),
                    "processing_time_ms": processing_time,
                    "errors": result.get("errors", [])
                }
            )
            
            # Add to our tracking
            self.test_runs.append(run_tree)
            
            # Post to LangSmith
            if self.langsmith_client:
                try:
                    run_tree.post()
                    logger.info(f"✅ Traced scenario '{scenario_name}' to LangSmith")
                except Exception as e:
                    logger.warning(f"Failed to post to LangSmith: {e}")
            
            return result
            
        except Exception as e:
            # Capture errors
            run_tree.end(
                error=str(e),
                outputs={
                    "success": False,
                    "error": str(e),
                    "scenario_name": scenario_name
                }
            )
            
            if self.langsmith_client:
                try:
                    run_tree.post()
                except:
                    pass
            
            raise e
    
    def generate_test_report(self) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        
        total_tests = len(self.test_runs)
        if total_tests == 0:
            return {"error": "No tests executed"}
        
        successful_tests = sum(1 for run in self.test_runs 
                             if run.outputs and run.outputs.get("success", False))
        
        failed_tests = total_tests - successful_tests
        
        # Calculate average processing time
        processing_times = [
            run.outputs.get("processing_time_ms", 0) 
            for run in self.test_runs 
            if run.outputs and run.outputs.get("processing_time_ms")
        ]
        avg_processing_time = sum(processing_times) / len(processing_times) if processing_times else 0
        
        # Group by categories
        categories = {}
        for run in self.test_runs:
            if not run.inputs:
                continue
            scenario_name = run.inputs.get("scenario_name", "unknown")
            category = scenario_name.split("_")[0] if "_" in scenario_name else "other"
            
            if category not in categories:
                categories[category] = {"total": 0, "success": 0, "avg_time": 0}
            
            categories[category]["total"] += 1
            if run.outputs and run.outputs.get("success"):
                categories[category]["success"] += 1
        
        # Calculate category success rates
        for category in categories:
            if categories[category]["total"] > 0:
                categories[category]["success_rate"] = (
                    categories[category]["success"] / categories[category]["total"]
                ) * 100
        
        report = {
            "test_suite": self.test_suite_name,
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_tests": total_tests,
                "successful_tests": successful_tests,
                "failed_tests": failed_tests,
                "success_rate": (successful_tests / total_tests) * 100,
                "average_processing_time_ms": avg_processing_time
            },
            "categories": categories,
            "langsmith_project": f"voice_agent_testing_{datetime.now().strftime('%Y_%m_%d')}",
            "detailed_results": [
                {
                    "scenario": run.inputs.get("scenario_name") if run.inputs else "unknown",
                    "success": run.outputs.get("success") if run.outputs else False,
                    "processing_time_ms": run.outputs.get("processing_time_ms") if run.outputs else 0,
                    "agents_involved": run.outputs.get("agents_involved") if run.outputs else [],
                    "error": run.error if hasattr(run, 'error') and run.error else None
                }
                for run in self.test_runs
            ]
        }
        
        return report
    
    def save_report(self, filename: Optional[str] = None) -> str:
        """Save test report to JSON file"""
        
        report = self.generate_test_report()
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"agent_test_report_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        logger.info(f"📊 Test report saved to {filename}")
        return filename


class ScenarioDatasets:
    """Predefined datasets for different testing scenarios"""
    
    BUSINESS_INFO_SCENARIOS = [
        {
            "name": "hours_inquiry",
            "message": "What are your hours?",
            "channel": "sms",
            "expected_intent": "business_info",
            "expected_keywords": ["hours", "open", "monday", "friday"]
        },
        {
            "name": "service_area_inquiry", 
            "message": "Do you service Great Falls VA?",
            "channel": "sms",
            "expected_intent": "business_info",
            "expected_keywords": ["service", "area", "great falls"]
        },
        {
            "name": "services_offered",
            "message": "What services do you offer?",
            "channel": "voice",
            "expected_intent": "business_info", 
            "expected_keywords": ["services", "offer", "plumbing"]
        },
        {
            "name": "emergency_availability",
            "message": "Do you do emergency calls?",
            "channel": "voice",
            "expected_intent": "business_info",
            "expected_keywords": ["emergency", "24", "hour"]
        }
    ]
    
    APPOINTMENT_SCENARIOS = [
        {
            "name": "appointment_booking",
            "message": "I need to schedule a service call",
            "channel": "sms",
            "expected_intent": "appointment",
            "expected_keywords": ["schedule", "appointment", "book"]
        },
        {
            "name": "appointment_inquiry",
            "message": "When is my next appointment?",
            "channel": "sms", 
            "expected_intent": "appointment",
            "expected_keywords": ["appointment", "next", "when"]
        },
        {
            "name": "appointment_reschedule",
            "message": "I need to reschedule my Tuesday appointment",
            "channel": "voice",
            "expected_intent": "appointment",
            "expected_keywords": ["reschedule", "move", "change"]
        },
        {
            "name": "emergency_appointment",
            "message": "This is an emergency - when can you come?",
            "channel": "voice",
            "expected_intent": "emergency",
            "priority_level": 5,
            "expected_keywords": ["emergency", "urgent", "asap"]
        }
    ]
    
    CONTACT_INFO_SCENARIOS = [
        {
            "name": "address_inquiry",
            "message": "What address do you have on file for me?",
            "channel": "sms",
            "expected_intent": "contact_info",
            "expected_keywords": ["address", "file", "record"]
        },
        {
            "name": "address_update",
            "message": "I need to update my address to 123 Oak Street, Falls Church VA 22042",
            "channel": "sms",
            "expected_intent": "contact_update",
            "expected_keywords": ["update", "address", "123 oak"]
        },
        {
            "name": "phone_update",
            "message": "My phone number changed to 555-123-4567",
            "channel": "voice",
            "expected_intent": "contact_update",
            "expected_keywords": ["phone", "changed", "555"]
        }
    ]
    
    PLUMBING_SERVICE_SCENARIOS = [
        {
            "name": "water_heater_emergency",
            "message": "My water heater is leaking all over the basement!",
            "channel": "voice",
            "expected_intent": "emergency",
            "priority_level": 5,
            "expected_keywords": ["water heater", "leak", "emergency"]
        },
        {
            "name": "drain_cleaning_routine",
            "message": "My kitchen sink drains slowly, can someone take a look?",
            "channel": "sms",
            "expected_intent": "service_request",
            "priority_level": 2,
            "expected_keywords": ["drain", "slow", "kitchen"]
        },
        {
            "name": "no_hot_water",
            "message": "I have no hot water in my house",
            "channel": "voice",
            "expected_intent": "service_request", 
            "priority_level": 3,
            "expected_keywords": ["no hot water", "water heater"]
        }
    ]
    
    PRICING_SCENARIOS = [
        {
            "name": "drain_cleaning_cost",
            "message": "How much do you charge for drain cleaning?",
            "channel": "sms",
            "expected_intent": "pricing",
            "expected_keywords": ["cost", "charge", "price", "drain"]
        },
        {
            "name": "quote_request",
            "message": "Can I get a quote for water heater replacement?",
            "channel": "voice",
            "expected_intent": "quote",
            "expected_keywords": ["quote", "estimate", "water heater"]
        },
        {
            "name": "insurance_question",
            "message": "Do you accept insurance?",
            "channel": "sms",
            "expected_intent": "pricing",
            "expected_keywords": ["insurance", "accept", "coverage"]
        }
    ]
    
    @classmethod
    def get_all_scenarios(cls) -> List[Dict[str, Any]]:
        """Get all predefined scenarios"""
        return (
            cls.BUSINESS_INFO_SCENARIOS +
            cls.APPOINTMENT_SCENARIOS + 
            cls.CONTACT_INFO_SCENARIOS +
            cls.PLUMBING_SERVICE_SCENARIOS +
            cls.PRICING_SCENARIOS
        )
    
    @classmethod
    def get_scenarios_by_category(cls, category: str) -> List[Dict[str, Any]]:
        """Get scenarios for a specific category"""
        category_map = {
            "business_info": cls.BUSINESS_INFO_SCENARIOS,
            "appointments": cls.APPOINTMENT_SCENARIOS,
            "contact_info": cls.CONTACT_INFO_SCENARIOS,
            "plumbing_service": cls.PLUMBING_SERVICE_SCENARIOS,
            "pricing": cls.PRICING_SCENARIOS
        }
        
        return category_map.get(category, [])