"""
AI Reasoning Service Evaluation Framework
Adapted from Anthropic's tool evaluation cookbook for voice agent platform testing
"""
import asyncio
import json
import time
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Add the src directory to the path so we can import our modules
import sys
import os
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)
    print(f"✅ Loaded environment from {env_path}")
else:
    print("⚠️ No .env file found")

sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from core.ai_reasoning import get_ai_reasoning, ResponseFormat

# Evaluation prompt for our AI reasoning service
EVALUATION_PROMPT = """You are an AI reasoning service evaluator for a voice agent platform.

When given a task, you MUST:
1. Use the AI reasoning service to analyze the customer message
2. Provide a summary of your analysis approach, wrapped in <summary> tags
3. Provide feedback on the AI reasoning service performance, wrapped in <feedback> tags  
4. Provide your final response matching the expected format, wrapped in <response> tags

Summary Requirements:
- Explain which AI reasoning capabilities you used (intent, sentiment, emergency, entities, etc.)
- Describe the response format you selected and why
- Note the confidence levels and reasoning quality
- Summarize how well the service handled the specific use case

Feedback Requirements:
- Comment on accuracy of intent classification
- Evaluate entity extraction completeness and accuracy  
- Assess emergency detection sensitivity and specificity
- Review sentiment analysis appropriateness
- Note any missing capabilities or edge cases
- Rate response time and overall performance

Response Requirements:
- Your response should match exactly what the test expects
- For intent classification, provide the intent name
- For emergency detection, provide the emergency level
- For entity extraction, provide JSON format
- For sentiment analysis, provide the sentiment
- Always wrap your final response in <response> tags
"""

class AIReasoningEvaluator:
    """Evaluator for the AI Reasoning Service"""
    
    def __init__(self):
        self.ai_reasoning = get_ai_reasoning()
    
    async def evaluate_intent_classification(self, prompt: str) -> Tuple[str, Dict[str, Any]]:
        """Evaluate intent classification capability"""
        start_time = time.time()
        
        try:
            analysis = await self.ai_reasoning.analyze_message(
                message=prompt,
                response_format=ResponseFormat.MINIMAL,
                analyses_needed={"intent"}
            )
            
            duration = time.time() - start_time
            result = analysis.intent.primary_intent.value
            
            return result, {
                "duration": duration,
                "confidence": analysis.intent.confidence,
                "reasoning": analysis.intent.reasoning,
                "secondary_intents": [intent.value for intent in analysis.intent.secondary_intents]
            }
            
        except Exception as e:
            duration = time.time() - start_time
            return f"ERROR: {str(e)}", {"duration": duration, "error": str(e)}
    
    async def evaluate_emergency_detection(self, prompt: str) -> Tuple[str, Dict[str, Any]]:
        """Evaluate emergency detection capability"""
        start_time = time.time()
        
        try:
            analysis = await self.ai_reasoning.analyze_message(
                message=prompt,
                response_format=ResponseFormat.MINIMAL,
                analyses_needed={"emergency"}
            )
            
            duration = time.time() - start_time
            result = analysis.emergency.level.value
            
            return result, {
                "duration": duration,
                "confidence": analysis.emergency.confidence,
                "reasoning": analysis.emergency.reasoning,
                "requires_immediate": analysis.emergency.requires_immediate_response
            }
            
        except Exception as e:
            duration = time.time() - start_time
            return f"ERROR: {str(e)}", {"duration": duration, "error": str(e)}
    
    async def evaluate_entity_extraction(self, prompt: str) -> Tuple[str, Dict[str, Any]]:
        """Evaluate entity extraction capability"""
        start_time = time.time()
        
        try:
            analysis = await self.ai_reasoning.analyze_message(
                message=prompt,
                response_format=ResponseFormat.STANDARD,
                analyses_needed={"entities"}
            )
            
            duration = time.time() - start_time
            # Convert entities to JSON string for comparison
            result = json.dumps(analysis.entities, sort_keys=True)
            
            return result, {
                "duration": duration,
                "entity_count": len(analysis.entities),
                "entities": analysis.entities
            }
            
        except Exception as e:
            duration = time.time() - start_time
            return f"ERROR: {str(e)}", {"duration": duration, "error": str(e)}
    
    async def evaluate_sentiment_analysis(self, prompt: str) -> Tuple[str, Dict[str, Any]]:
        """Evaluate sentiment analysis capability"""
        start_time = time.time()
        
        try:
            analysis = await self.ai_reasoning.analyze_message(
                message=prompt,
                response_format=ResponseFormat.MINIMAL,
                analyses_needed={"sentiment"}
            )
            
            duration = time.time() - start_time
            result = analysis.sentiment.sentiment
            
            return result, {
                "duration": duration,
                "emotion": analysis.sentiment.emotion,
                "intensity": analysis.sentiment.intensity,
                "reasoning": analysis.sentiment.reasoning
            }
            
        except Exception as e:
            duration = time.time() - start_time
            return f"ERROR: {str(e)}", {"duration": duration, "error": str(e)}
    
    async def evaluate_comprehensive_analysis(self, prompt: str) -> Tuple[str, Dict[str, Any]]:
        """Evaluate comprehensive analysis capability"""
        start_time = time.time()
        
        try:
            analysis = await self.ai_reasoning.analyze_message(
                message=prompt,
                response_format=ResponseFormat.FULL
            )
            
            duration = time.time() - start_time
            
            # For complex analyses, return a structured result
            result = {
                "primary_intent": analysis.intent.primary_intent.value,
                "secondary_intents": [intent.value for intent in analysis.intent.secondary_intents],
                "urgency": analysis.intent.urgency_level,
                "emergency_level": analysis.emergency.level.value,
                "sentiment": analysis.sentiment.sentiment,
                "entities": analysis.entities
            }
            
            return json.dumps(result, sort_keys=True), {
                "duration": duration,
                "analysis": result
            }
            
        except Exception as e:
            duration = time.time() - start_time
            return f"ERROR: {str(e)}", {"duration": duration, "error": str(e)}

def parse_evaluation_file(file_path: Path) -> List[Dict[str, Any]]:
    """Parse XML evaluation file and return list of evaluation tasks."""
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()
        evaluations = []

        # Check for task elements
        tasks = root.findall(".//task")
        for task in tasks:
            prompt_elem = task.find("prompt")
            response_elem = task.find("response")
            category = task.get("category", "unknown")

            if prompt_elem is not None and response_elem is not None:
                eval_dict = {
                    "prompt": (prompt_elem.text or "").strip(),
                    "response": (response_elem.text or "").strip(),
                    "category": category
                }
                evaluations.append(eval_dict)

        return evaluations
    except Exception as e:
        print(f"Error parsing evaluation file {file_path}: {e}")
        return []

async def evaluate_single_task(
    task: Dict[str, Any], evaluator: AIReasoningEvaluator, task_index: int
) -> Dict[str, Any]:
    """Evaluate a single task with the AI reasoning service."""
    start_time = time.time()
    category = task["category"]
    
    print(f"Task {task_index + 1} ({category}): {task['prompt'][:60]}...")
    
    try:
        # Route to appropriate evaluation method based on category
        if category == "intent_classification":
            result, metrics = await evaluator.evaluate_intent_classification(task["prompt"])
        elif category == "emergency_detection":
            result, metrics = await evaluator.evaluate_emergency_detection(task["prompt"])
        elif category == "entity_extraction":
            result, metrics = await evaluator.evaluate_entity_extraction(task["prompt"])
        elif category == "sentiment_analysis":
            result, metrics = await evaluator.evaluate_sentiment_analysis(task["prompt"])
        elif category in ["appointment_analysis", "multi_intent", "customer_journey"]:
            result, metrics = await evaluator.evaluate_comprehensive_analysis(task["prompt"])
        else:
            # Default to comprehensive analysis
            result, metrics = await evaluator.evaluate_comprehensive_analysis(task["prompt"])
        
        # Check if result matches expected
        expected = task["response"]
        
        # For JSON responses, parse and compare
        if category in ["entity_extraction", "appointment_analysis", "multi_intent", "customer_journey"]:
            try:
                expected_json = json.loads(expected)
                result_json = json.loads(result) if result.startswith("{") else {"error": result}
                score = 1 if expected_json == result_json else 0
            except:
                score = 1 if result == expected else 0
        else:
            score = 1 if result == expected else 0
        
        duration_seconds = time.time() - start_time
        
        return {
            "category": category,
            "prompt": task["prompt"],
            "expected": expected,
            "actual": result,
            "score": score,
            "total_duration": duration_seconds,
            "ai_metrics": metrics,
            "success": True
        }
        
    except Exception as e:
        duration_seconds = time.time() - start_time
        return {
            "category": category,
            "prompt": task["prompt"],
            "expected": task["response"],
            "actual": f"ERROR: {str(e)}",
            "score": 0,
            "total_duration": duration_seconds,
            "ai_metrics": {"error": str(e)},
            "success": False
        }

# Report Templates
REPORT_HEADER = """
# AI Reasoning Service Evaluation Report

## Summary

- **Overall Accuracy**: {correct}/{total} ({accuracy:.1f}%)
- **Average Task Duration**: {average_duration_s:.3f}s
- **Categories Tested**: {categories}

## Category Performance

{category_performance}

---
"""

TASK_TEMPLATE = """
### Task {task_num} ({category})

**Prompt**: {prompt}
**Expected**: `{expected_response}`
**Actual**: `{actual_response}`
**Result**: {correct_indicator}
**Duration**: {total_duration:.3f}s
**AI Metrics**: {ai_metrics}

---
"""

async def run_ai_reasoning_evaluation(eval_path: str) -> str:
    """
    Run evaluation of AI reasoning service capabilities.
    
    Args:
        eval_path: Path to XML evaluation file
    """
    print("🚀 Starting AI Reasoning Service Evaluation")
    
    eval_file = Path(eval_path)
    evaluator = AIReasoningEvaluator()
    
    # Parse evaluation tasks
    tasks = parse_evaluation_file(eval_file)
    print(f"📋 Loaded {len(tasks)} evaluation tasks")
    
    # Run all tasks
    results = []
    for i, task in enumerate(tasks):
        print(f"Processing task {i + 1}/{len(tasks)}")
        result = await evaluate_single_task(task, evaluator, i)
        results.append(result)
    
    # Calculate summary statistics
    correct = sum(r["score"] for r in results)
    accuracy = (correct / len(results)) * 100 if results else 0
    average_duration_s = sum(r["total_duration"] for r in results) / len(results) if results else 0
    
    # Calculate category performance
    categories = {}
    for result in results:
        cat = result["category"]
        if cat not in categories:
            categories[cat] = {"correct": 0, "total": 0, "durations": []}
        categories[cat]["total"] += 1
        categories[cat]["correct"] += result["score"]
        categories[cat]["durations"].append(result["total_duration"])
    
    category_performance = []
    for cat, stats in categories.items():
        cat_accuracy = (stats["correct"] / stats["total"]) * 100
        cat_avg_duration = sum(stats["durations"]) / len(stats["durations"])
        category_performance.append(
            f"- **{cat}**: {stats['correct']}/{stats['total']} ({cat_accuracy:.1f}%) - Avg: {cat_avg_duration:.3f}s"
        )
    
    report = REPORT_HEADER.format(
        correct=correct,
        total=len(results),
        accuracy=accuracy,
        average_duration_s=average_duration_s,
        categories=", ".join(categories.keys()),
        category_performance="\n".join(category_performance)
    )
    
    # Add individual task details
    for i, (task, result) in enumerate(zip(tasks, results)):
        report += TASK_TEMPLATE.format(
            task_num=i+1,
            category=result["category"],
            prompt=task["prompt"][:100] + ("..." if len(task["prompt"]) > 100 else ""),
            expected_response=task["response"],
            actual_response=result["actual"],
            correct_indicator="✅" if result["score"] else "❌",
            total_duration=result["total_duration"],
            ai_metrics=json.dumps(result["ai_metrics"], indent=2)
        )
    
    return report

if __name__ == "__main__":
    async def main():
        report = await run_ai_reasoning_evaluation("voice_agent_evaluation.xml")
        print(report)
        
        # Save report to file
        with open("ai_reasoning_evaluation_report.md", "w") as f:
            f.write(report)
        print("\n📊 Report saved to ai_reasoning_evaluation_report.md")
    
    asyncio.run(main())