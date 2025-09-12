#!/usr/bin/env python3
"""
Comprehensive test runner for home service company AI agents.

Combines manual testing, pytest, and LangSmith observability for complete testing coverage.

Usage:
    python run_tests.py --mode manual          # Run interactive scenario tests
    python run_tests.py --mode pytest         # Run pytest suite  
    python run_tests.py --mode langsmith      # Run with LangSmith tracing
    python run_tests.py --mode all           # Run everything
    python run_tests.py --load-test          # Run concurrent load testing
"""
import asyncio
import argparse
import logging
import sys
import subprocess
from typing import List, Dict, Any
from datetime import datetime
import json

# Import our test modules
from test_scenarios import HomeServiceTestRunner
from src.core.testing_utils import AgentTestTracer, ScenarioDatasets


def setup_logging(level: str = "INFO"):
    """Setup logging for test runs"""
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(f'test_run_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
        ]
    )


async def run_manual_tests(industry: str = "plumbing", client_id: str = "tennessee_standard"):
    """Run manual/exploratory scenario tests"""
    print("🧪 RUNNING MANUAL SCENARIO TESTS")
    print("=" * 60)
    
    runner = HomeServiceTestRunner(industry, client_id)
    results = await runner.run_all_scenarios()
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"manual_test_results_{industry}_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"📄 Manual test results saved to: {filename}")
    return results


def run_pytest_tests(verbose: bool = True, coverage: bool = True):
    """Run pytest test suite"""
    print("🔬 RUNNING PYTEST TEST SUITE")
    print("=" * 60)
    
    cmd = ["python", "-m", "pytest", "tests/test_agent_scenarios.py"]
    
    if verbose:
        cmd.append("-v")
    
    if coverage:
        cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term"])
    
    # Add markers for different test types
    cmd.extend(["-m", "not slow"])  # Skip slow tests by default
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        return result.returncode == 0
        
    except Exception as e:
        print(f"❌ Failed to run pytest: {e}")
        return False


async def run_langsmith_traced_tests(industry: str = "plumbing", client_id: str = "tennessee_standard"):
    """Run tests with LangSmith tracing for observability"""
    print("📊 RUNNING LANGSMITH-TRACED TESTS")
    print("=" * 60)
    
    tracer = AgentTestTracer(f"home_service_tests_{industry}")
    runner = HomeServiceTestRunner(industry, client_id)
    
    # Get all predefined scenarios
    scenarios = ScenarioDatasets.get_all_scenarios()
    
    results = []
    
    for scenario in scenarios:
        print(f"\n🔍 Tracing scenario: {scenario['name']}")
        
        try:
            # Convert to runner format
            runner_scenario = {
                "category": scenario['name'].split('_')[0].title(),
                "message": scenario["message"],
                "channel": scenario["channel"]
            }
            
            # Trace the test execution
            result = await tracer.trace_scenario_test(
                scenario_name=scenario["name"],
                scenario_data=scenario,
                test_function=runner._run_scenario,
                scenario=runner_scenario
            )
            
            results.append({
                "scenario": scenario,
                "result": result
            })
            
        except Exception as e:
            print(f"❌ Failed to trace scenario {scenario['name']}: {e}")
            results.append({
                "scenario": scenario,
                "result": {"success": False, "error": str(e)}
            })
    
    # Generate and save report
    report_filename = tracer.save_report()
    
    print(f"📊 LangSmith test report saved to: {report_filename}")
    print(f"🔗 View traces in LangSmith: https://smith.langchain.com/")
    
    return results


async def run_load_tests(concurrent_requests: int = 10, industry: str = "plumbing"):
    """Run concurrent load testing"""
    print(f"⚡ RUNNING LOAD TESTS ({concurrent_requests} concurrent requests)")
    print("=" * 60)
    
    runner = HomeServiceTestRunner(industry)
    
    # Simple scenario for load testing
    test_scenario = {
        "category": "Load Test",
        "message": "What are your hours?",
        "channel": "sms"
    }
    
    async def single_request():
        try:
            start_time = datetime.now()
            result = await runner._run_scenario(test_scenario)
            end_time = datetime.now()
            
            processing_time = (end_time - start_time).total_seconds() * 1000
            
            return {
                "success": result.get("success", False),
                "processing_time_ms": processing_time,
                "response_length": len(result.get("response_message", ""))
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "processing_time_ms": 0
            }
    
    # Run concurrent requests
    start_time = datetime.now()
    tasks = [single_request() for _ in range(concurrent_requests)]
    results = await asyncio.gather(*tasks)
    end_time = datetime.now()
    
    # Analyze results
    total_time = (end_time - start_time).total_seconds()
    successful_requests = [r for r in results if r["success"]]
    failed_requests = [r for r in results if not r["success"]]
    
    processing_times = [r["processing_time_ms"] for r in successful_requests]
    avg_processing_time = sum(processing_times) / len(processing_times) if processing_times else 0
    max_processing_time = max(processing_times) if processing_times else 0
    min_processing_time = min(processing_times) if processing_times else 0
    
    # Print results
    print(f"📈 LOAD TEST RESULTS:")
    print(f"  Total Requests: {concurrent_requests}")
    print(f"  Successful: {len(successful_requests)}")
    print(f"  Failed: {len(failed_requests)}")
    print(f"  Success Rate: {(len(successful_requests)/concurrent_requests)*100:.1f}%")
    print(f"  Total Time: {total_time:.2f} seconds")
    print(f"  Requests/Second: {concurrent_requests/total_time:.2f}")
    print(f"  Avg Processing Time: {avg_processing_time:.2f}ms")
    print(f"  Min Processing Time: {min_processing_time:.2f}ms") 
    print(f"  Max Processing Time: {max_processing_time:.2f}ms")
    
    if failed_requests:
        print(f"\n❌ FAILURES:")
        for i, failure in enumerate(failed_requests[:5]):  # Show first 5 failures
            print(f"  {i+1}. {failure.get('error', 'Unknown error')}")
    
    # Save detailed results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"load_test_results_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump({
            "test_config": {
                "concurrent_requests": concurrent_requests,
                "industry": industry,
                "scenario": test_scenario
            },
            "summary": {
                "total_requests": concurrent_requests,
                "successful_requests": len(successful_requests),
                "failed_requests": len(failed_requests),
                "success_rate": (len(successful_requests)/concurrent_requests)*100,
                "total_time_seconds": total_time,
                "requests_per_second": concurrent_requests/total_time,
                "avg_processing_time_ms": avg_processing_time,
                "min_processing_time_ms": min_processing_time,
                "max_processing_time_ms": max_processing_time
            },
            "detailed_results": results
        }, f, indent=2, default=str)
    
    print(f"📄 Load test results saved to: {filename}")
    
    return results


def print_test_menu():
    """Print available test options"""
    print("🏠 HOME SERVICE AI AGENT TEST SUITE")
    print("=" * 60)
    print("Available test modes:")
    print("  manual     - Interactive scenario testing with detailed output")
    print("  pytest     - Automated unit/integration tests with coverage")
    print("  langsmith  - Traced tests with LangSmith observability")
    print("  load       - Concurrent load testing")
    print("  all        - Run all test modes")
    print()
    print("Test Categories:")
    print("  • Business Information (hours, services, areas)")
    print("  • Appointment Management (booking, rescheduling)")
    print("  • Contact Information (address, phone updates)")
    print("  • Industry-Specific (plumbing emergencies, repairs)")
    print("  • Pricing & Estimates")
    print()


async def main():
    parser = argparse.ArgumentParser(description="Home Service AI Agent Test Runner")
    parser.add_argument(
        "--mode", 
        choices=["manual", "pytest", "langsmith", "load", "all"],
        default="manual",
        help="Test mode to run"
    )
    parser.add_argument(
        "--industry",
        default="plumbing", 
        help="Industry to test (plumbing, hvac, roofing, etc.)"
    )
    parser.add_argument(
        "--client-id",
        default="tennessee_standard",
        help="Client ID for testing"
    )
    parser.add_argument(
        "--concurrent",
        type=int,
        default=10,
        help="Number of concurrent requests for load testing"
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Verbose output"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level)
    
    # Print menu
    print_test_menu()
    
    print(f"🎯 Running tests for: {args.industry.title()} Company")
    print(f"📋 Test mode: {args.mode}")
    print("=" * 60)
    
    results = {}
    
    try:
        if args.mode in ["manual", "all"]:
            print("\n" + "="*60)
            results["manual"] = await run_manual_tests(args.industry, args.client_id)
        
        if args.mode in ["pytest", "all"]:
            print("\n" + "="*60)
            results["pytest"] = run_pytest_tests(args.verbose)
        
        if args.mode in ["langsmith", "all"]:
            print("\n" + "="*60)
            results["langsmith"] = await run_langsmith_traced_tests(args.industry, args.client_id)
        
        if args.mode == "load":
            print("\n" + "="*60)
            results["load"] = await run_load_tests(args.concurrent, args.industry)
        
        # Final summary
        print("\n" + "="*60)
        print("🎉 TEST SUITE COMPLETE!")
        print("="*60)
        
        if results:
            for mode, result in results.items():
                if mode == "pytest":
                    status = "✅ PASSED" if result else "❌ FAILED"
                    print(f"  {mode.upper()}: {status}")
                elif isinstance(result, list) and len(result) > 0:
                    if isinstance(result[0], dict) and "result" in result[0]:
                        success_count = sum(1 for r in result if r.get("result", {}).get("success", False))
                        total_count = len(result)
                        print(f"  {mode.upper()}: {success_count}/{total_count} scenarios passed")
        
        print("\n📊 Check the generated report files for detailed analysis!")
        
    except KeyboardInterrupt:
        print("\n⏹️  Test execution interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test execution failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())