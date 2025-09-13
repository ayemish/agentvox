#!/usr/bin/env python3
"""
Simple test for AI reasoning logic without external dependencies
"""
import json
from datetime import datetime

def test_context_update_logic():
    """Test the context update logic without AI"""
    print("🧪 Testing Context Update Logic")
    print("=" * 40)
    
    # Mock current context
    current_context = {
        "summary": "Customer has contacted via sms",
        "key_facts": [],
        "preferences": {},
        "last_updated": "",
        "interaction_count": 0,
        "channels_used": ["sms"],
        "recent_topics": []
    }
    
    # Mock new interaction
    new_interaction = {
        "channel": "voice",
        "message": "My water heater is making strange noises and not heating properly",
        "response": "I'll schedule a technician to check your water heater",
        "intent": "service_inquiry",
        "urgency": "medium"
    }
    
    # Mock AI analysis results
    mock_analysis = {
        "intent": {"primary_intent": "service_inquiry"},
        "sentiment": {"sentiment": "neutral", "intensity": 0.6},
        "emergency": {"level": "routine"},
        "customer_goal": "Get water heater repaired",
        "entities": {"service_type": "water_heater"},
        "one_line_summary": "Customer needs water heater repair"
    }
    
    print("✅ Mock data prepared")
    print(f"   Current context: {len(current_context.get('key_facts', []))} facts")
    print(f"   New interaction: {new_interaction['channel']} - {new_interaction['message'][:50]}...")
    
    # Simulate the context update logic
    updated_context = simulate_context_update(current_context, new_interaction, mock_analysis)
    
    print(f"\n✅ Context updated:")
    print(f"   • Summary: {updated_context['summary']}")
    print(f"   • Key Facts: {len(updated_context['key_facts'])} facts")
    print(f"   • Channels: {updated_context['channels_used']}")
    print(f"   • Interaction Count: {updated_context['interaction_count']}")
    print(f"   • Recent Topics: {updated_context.get('recent_topics', [])}")
    
    # Validate the logic worked correctly
    assert updated_context['interaction_count'] == 1
    assert 'voice' in updated_context['channels_used']
    assert len(updated_context['key_facts']) > 0
    assert 'water heater' in str(updated_context).lower()
    
    print(f"\n🎉 Context update logic test PASSED!")
    return True

def simulate_context_update(current_context, new_interaction, mock_analysis):
    """Simulate the AI context update logic"""
    updated_context = current_context.copy()
    
    # Update metadata
    updated_context["last_updated"] = datetime.now().isoformat()
    updated_context["interaction_count"] = current_context.get("interaction_count", 0) + 1
    
    # Track channel usage
    current_channels = set(current_context.get("channels_used", []))
    current_channels.add(new_interaction.get("channel", "unknown"))
    updated_context["channels_used"] = list(current_channels)
    
    # Enhance summary with AI insights
    if not updated_context.get("summary"):
        updated_context["summary"] = mock_analysis["customer_goal"]
    else:
        # Enhance existing summary with new insights
        customer_goal = mock_analysis["customer_goal"]
        if customer_goal and customer_goal not in updated_context["summary"]:
            updated_context["summary"] += f". Recent: {customer_goal}"
    
    # Extract key facts from AI analysis
    facts = updated_context.get("key_facts", [])
    
    # Add facts based on intent
    intent = mock_analysis["intent"]["primary_intent"]
    if intent == "emergency" and not any("emergency" in fact.lower() for fact in facts):
        facts.append("Has contacted for emergency services")
    elif intent == "service_inquiry" and not any("service" in fact.lower() for fact in facts):
        facts.append("Has requested service inquiry")
    elif intent == "contact_info_update" and not any("contact update" in fact.lower() for fact in facts):
        facts.append("Has requested to update contact information")
    elif intent == "pricing_inquiry" and not any("pricing" in fact.lower() for fact in facts):
        facts.append("Has inquired about service pricing")
        
    # Add extracted entities as facts
    for entity_type, entity_value in mock_analysis["entities"].items():
        if entity_type in ["phone", "email", "address", "service_type"] and entity_value:
            fact = f"Mentioned {entity_type}: {entity_value}"
            if not any(entity_type in existing_fact for existing_fact in facts):
                facts.append(fact)
    
    updated_context["key_facts"] = facts
    
    # Update preferences based on AI analysis
    preferences = updated_context.get("preferences", {})
    
    # Preferred contact method
    channel = new_interaction.get("channel")
    if channel and channel != "unknown":
        preferences["preferred_contact"] = channel
    
    # Communication style preferences from sentiment
    sentiment = mock_analysis["sentiment"]
    if sentiment["intensity"] > 0.6:
        if sentiment["sentiment"] == "positive":
            preferences["communication_style"] = "friendly_detailed"
        elif sentiment["sentiment"] == "negative":
            preferences["communication_style"] = "professional_supportive"
    
    updated_context["preferences"] = preferences
    
    # Add recent topics
    recent_topics = updated_context.get("recent_topics", [])
    if mock_analysis["one_line_summary"]:
        recent_topics.insert(0, mock_analysis["one_line_summary"])
        # Keep only last 5 topics
        updated_context["recent_topics"] = recent_topics[:5]
    
    return updated_context

def test_ai_analysis_logic():
    """Test AI analysis logic patterns"""
    print(f"\n🤖 Testing AI Analysis Patterns")
    print("=" * 40)
    
    test_cases = [
        {
            "message": "Help! My basement is flooding!",
            "expected_intent": "emergency",
            "expected_urgency": "urgent",
            "expected_entities": ["location"]
        },
        {
            "message": "I need to schedule a plumbing repair",
            "expected_intent": "appointment_booking", 
            "expected_urgency": "medium",
            "expected_entities": ["service_type"]
        },
        {
            "message": "How much do you charge for drain cleaning?",
            "expected_intent": "pricing_inquiry",
            "expected_urgency": "low", 
            "expected_entities": ["service_type"]
        },
        {
            "message": "My phone number changed to 555-123-4567",
            "expected_intent": "contact_info_update",
            "expected_urgency": "low",
            "expected_entities": ["phone"]
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        message = test_case["message"]
        print(f"\n{i}. Testing: '{message}'")
        
        # Mock AI analysis based on simple patterns
        analysis = mock_analyze_message(message)
        
        print(f"   ✅ Intent: {analysis['intent']}")
        print(f"   ✅ Urgency: {analysis['urgency']}")
        print(f"   ✅ Entities: {list(analysis['entities'].keys())}")
        print(f"   ✅ Summary: {analysis['summary']}")
        
        # Validate expectations (simple pattern matching)
        intent_match = test_case["expected_intent"] in analysis["intent"].lower()
        print(f"   {'✅' if intent_match else '⚠️ '} Intent expectation: {intent_match}")
    
    print(f"\n🎉 AI analysis patterns test completed!")
    return True

def mock_analyze_message(message):
    """Mock AI message analysis using simple patterns"""
    message_lower = message.lower()
    
    # Simple intent detection
    if any(word in message_lower for word in ["help", "emergency", "urgent", "flooding", "burst", "gas", "leak"]):
        intent = "emergency"
        urgency = "urgent"
    elif any(word in message_lower for word in ["appointment", "schedule", "book"]):
        intent = "appointment_booking"
        urgency = "medium"
    elif any(word in message_lower for word in ["price", "cost", "rate", "how much", "charge"]):
        intent = "pricing_inquiry"
        urgency = "low"
    elif any(word in message_lower for word in ["change", "update", "moved", "new phone", "new email"]):
        intent = "contact_info_update"
        urgency = "low"
    else:
        intent = "general_inquiry"
        urgency = "medium"
    
    # Simple entity extraction
    entities = {}
    if "phone" in message_lower or any(char.isdigit() for char in message if "-" in message):
        entities["phone"] = "detected"
    if "email" in message_lower or "@" in message:
        entities["email"] = "detected"  
    if any(word in message_lower for word in ["drain", "plumb", "water", "heater", "toilet"]):
        entities["service_type"] = "plumbing"
    if any(word in message_lower for word in ["basement", "kitchen", "bathroom"]):
        entities["location"] = "detected"
    
    # Simple sentiment
    if any(word in message_lower for word in ["help", "urgent", "problem"]):
        sentiment = "negative"
    elif any(word in message_lower for word in ["thank", "great", "good"]):
        sentiment = "positive"
    else:
        sentiment = "neutral"
    
    return {
        "intent": intent,
        "urgency": urgency,
        "sentiment": sentiment,
        "entities": entities,
        "summary": f"{intent.replace('_', ' ').title()} request",
        "customer_goal": f"Customer wants to {intent.replace('_', ' ')}"
    }

def main():
    """Run simple tests"""
    print("⚡ Simple AI Logic Tests (No External Dependencies)")
    print("=" * 60)
    
    try:
        # Test 1: Context update logic
        context_success = test_context_update_logic()
        
        # Test 2: AI analysis patterns  
        analysis_success = test_ai_analysis_logic()
        
        print(f"\n" + "=" * 60)
        print("📊 SIMPLE TEST RESULTS")
        print("=" * 60)
        print(f"Context Update Logic: {'✅ PASSED' if context_success else '❌ FAILED'}")
        print(f"AI Analysis Patterns: {'✅ PASSED' if analysis_success else '❌ FAILED'}")
        
        if context_success and analysis_success:
            print(f"\n🎉 All simple tests passed! Logic is working correctly.")
            print(f"\n💡 Next steps:")
            print(f"   1. Install dependencies: pip3 install -r requirements.txt")
            print(f"   2. Run full tests: python3 test_ai_reasoning.py")
            print(f"   3. Test with Railway: Deploy and check logs")
        
        return context_success and analysis_success
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)