#!/usr/bin/env python3
"""
Simple test to verify LLM configuration without imports
"""
import os

def test_env():
    """Test environment variables"""
    print("🔍 Environment Variables:")
    print(f"OPENROUTER_API_KEY: {'✅ SET' if os.getenv('OPENROUTER_API_KEY') else '❌ NOT SET'}")
    print(f"OPENAI_API_KEY: {'✅ SET' if os.getenv('OPENAI_API_KEY') else '❌ NOT SET'}")
    
    # Show first few characters to verify it's real
    openrouter_key = os.getenv('OPENROUTER_API_KEY')
    if openrouter_key:
        print(f"OpenRouter key starts with: {openrouter_key[:15]}...")
    
    openai_key = os.getenv('OPENAI_API_KEY')  
    if openai_key:
        print(f"OpenAI key starts with: {openai_key[:15]}...")

if __name__ == "__main__":
    test_env()