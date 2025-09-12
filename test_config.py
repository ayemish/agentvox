#!/usr/bin/env python3
"""
Test config reading
"""
import sys
import os
sys.path.append('/Users/hansoncheng/Documents/Projects/voice-agent-platform')

from src.core.config import get_settings

def test_config():
    """Test config values"""
    settings = get_settings()
    
    print("🔍 Config Test:")
    print(f"llm_provider: {settings.llm_provider}")
    print(f"openrouter_api_key: {'SET' if settings.openrouter_api_key else 'NOT SET'}")
    print(f"openrouter_base_url: {settings.openrouter_base_url}")
    print(f"openai_api_key: {'SET' if settings.openai_api_key else 'NOT SET'}")
    
    # Direct env check
    print(f"\n🌍 Direct Env Check:")
    print(f"OPENROUTER_API_KEY: {'SET' if os.getenv('OPENROUTER_API_KEY') else 'NOT SET'}")
    print(f"OPENAI_API_KEY: {'SET' if os.getenv('OPENAI_API_KEY') else 'NOT SET'}")

if __name__ == "__main__":
    test_config()