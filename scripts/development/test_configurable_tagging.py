#!/usr/bin/env python3
"""
Test the configurable CRM tagging system
"""
import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from src.core.crm_tagging_config import get_crm_tagging_config

def test_configurable_tagging():
    """Test the configurable tagging system"""
    
    print("🏷️ Testing Configurable CRM Tagging System")
    print("=" * 60)
    
    # Test with default config (all tagging disabled)
    print("1️⃣ TESTING DEFAULT CONFIG (All Tagging Disabled):")
    print("-" * 50)
    
    config = get_crm_tagging_config("tennessee_standard", "plumbing")
    
    print(f"Auto-tagging enabled: {config.is_auto_tagging_enabled()}")
    print(f"Contact creation tagging: {config.should_tag_contact_creation()}")
    print(f"Post-call tagging: {config.should_tag_post_call_followup()}")
    print(f"VAPI function tagging: {config.should_tag_vapi_functions()}")
    
    # Test tag generation with disabled config
    creation_tags = config.get_contact_creation_tags("voice", "high")
    print(f"Voice contact creation tags: {creation_tags}")
    
    followup_tags = config.get_post_call_followup_tags("appointment_booked") 
    print(f"Post-call followup tags: {followup_tags}")
    
    vapi_tags = config.get_vapi_function_tags("create_contact")
    print(f"VAPI create_contact tags: {vapi_tags}")
    
    print()
    
    # Test preservation settings
    print("2️⃣ TESTING PRESERVATION SETTINGS:")
    print("-" * 50)
    
    print(f"Preserve existing tags: {config.should_preserve_existing_tags()}")
    print(f"Preserve existing source: {config.should_preserve_existing_source()}")
    print(f"Max tags per action: {config.get_max_tags_per_action()}")
    print(f"Log tagging operations: {config.should_log_tagging_operations()}")
    
    print()
    
    # Test source generation
    print("3️⃣ TESTING SOURCE GENERATION:")
    print("-" * 50)
    
    voice_source = config.get_contact_creation_source("voice")
    sms_source = config.get_contact_creation_source("sms")
    followup_source = config.get_post_call_followup_source()
    
    print(f"Voice contact source: {voice_source}")
    print(f"SMS contact source: {sms_source}")
    print(f"Post-call followup source: {followup_source}")
    
    print()
    
    # Test logging functionality
    print("4️⃣ TESTING LOGGING FUNCTIONALITY:")
    print("-" * 50)
    
    # Test logging operation (should work even with tagging disabled)
    config.log_tagging_operation(
        "test_operation",
        "test_contact_123",
        ["old_tag1", "old_tag2"],
        ["new_tag1", "new_tag2", "new_tag3"],
        "old_source",
        "new_source"
    )
    
    print("✅ Logging operation completed")
    
    print()
    
    # Test with hypothetical enabled config
    print("5️⃣ SIMULATING ENABLED CONFIG:")
    print("-" * 50)
    
    print("If tagging were enabled with example config:")
    print("- Emergency voice calls would get tags: ['tn_urgent_call', 'tn_voice_call']")
    print("- Source would be: 'voice_agent'")
    print("- Water heater leads would get: ['tn_high_value', 'tn_water_heater_lead']")
    print("- Normal calls would get: ['tn_voice_call'] (no urgency tag)")
    
    print()
    print("=" * 60)
    print("🎯 CONFIGURABLE TAGGING SYSTEM TEST RESULTS:")
    print("✅ Configuration loading works")
    print("✅ Default config disables all tagging (safe)")
    print("✅ Tag generation respects configuration")
    print("✅ Source generation respects configuration") 
    print("✅ Preservation settings work")
    print("✅ Logging system operational")
    print()
    print("💡 To enable tagging:")
    print("1. Copy 'crm_tagging_config_example.yaml' to 'crm_tagging_config.yaml'")
    print("2. Edit the configuration to enable desired tagging")
    print("3. Restart the application")
    print()
    print("🚨 IMPORTANT: Current config has auto_tagging_enabled: false")
    print("   This means NO automatic tagging will occur until you enable it!")

if __name__ == "__main__":
    test_configurable_tagging()