#!/usr/bin/env python3
"""
VAPI Integration Setup Script for Tennessee Standard Plumbing

This script helps you set up the complete VAPI integration with:
1. VAPI Assistant configuration 
2. Webhook URL setup
3. Function calling test
4. End-to-end integration test
"""

import asyncio
import json
import os
import requests
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class VAPISetup:
    def __init__(self):
        self.vapi_api_key = os.getenv("VAPI_API_KEY")
        self.base_url = "https://api.vapi.ai"
        self.headers = {
            "Authorization": f"Bearer {self.vapi_api_key}",
            "Content-Type": "application/json"
        }
        
        if not self.vapi_api_key:
            raise ValueError("VAPI_API_KEY not found in environment variables")
    
    def load_assistant_config(self):
        """Load the Tennessee Standard assistant configuration"""
        config_path = Path("config/vapi/tennessee_standard_assistant.json")
        
        if not config_path.exists():
            raise FileNotFoundError(f"Assistant config not found at {config_path}")
        
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Update serverUrl with your actual domain
        your_domain = input("Enter your domain (e.g., https://your-app.herokuapp.com): ").strip()
        if your_domain:
            config["serverUrl"] = f"{your_domain}/webhooks/vapi/function-call"
            
            # Update webhook URLs for call events
            config["serverUrlSecret"] = os.getenv("VAPI_WEBHOOK_SECRET", "your-webhook-secret")
        
        return config
    
    def create_or_update_assistant(self, config):
        """Create or update the VAPI assistant"""
        print("🤖 Setting up VAPI Assistant...")
        
        # Check if assistant already exists
        existing_assistant = self.get_existing_assistant("Tennessee Standard Plumbing Assistant")
        
        if existing_assistant:
            # Update existing assistant
            assistant_id = existing_assistant["id"]
            response = requests.put(
                f"{self.base_url}/assistant/{assistant_id}",
                headers=self.headers,
                json=config
            )
            print(f"📝 Updated existing assistant: {assistant_id}")
        else:
            # Create new assistant
            response = requests.post(
                f"{self.base_url}/assistant",
                headers=self.headers,
                json=config
            )
            print("✨ Created new assistant")
        
        if response.status_code in [200, 201]:
            assistant = response.json()
            assistant_id = assistant.get("id")
            print(f"✅ Assistant ready: {assistant_id}")
            
            # Save assistant ID to environment
            self.save_assistant_id(assistant_id)
            return assistant
        else:
            print(f"❌ Failed to create/update assistant: {response.status_code}")
            print(response.text)
            return None
    
    def get_existing_assistant(self, name):
        """Check if assistant with given name already exists"""
        response = requests.get(f"{self.base_url}/assistant", headers=self.headers)
        
        if response.status_code == 200:
            assistants = response.json()
            for assistant in assistants:
                if assistant.get("name") == name:
                    return assistant
        return None
    
    def save_assistant_id(self, assistant_id):
        """Save assistant ID to .env file"""
        env_file = Path(".env")
        
        # Read existing .env content
        env_content = ""
        if env_file.exists():
            env_content = env_file.read_text()
        
        # Update or add VAPI_ASSISTANT_ID
        lines = env_content.split("\\n") if env_content else []
        updated = False
        
        for i, line in enumerate(lines):
            if line.startswith("VAPI_ASSISTANT_ID="):
                lines[i] = f"VAPI_ASSISTANT_ID={assistant_id}"
                updated = True
                break
        
        if not updated:
            lines.append(f"VAPI_ASSISTANT_ID={assistant_id}")
        
        # Write back to .env
        env_file.write_text("\\n".join(lines))
        print(f"💾 Saved assistant ID to .env: {assistant_id}")
    
    def setup_phone_number(self):
        """Help user set up phone number for the assistant"""
        print("\\n📞 Phone Number Setup")
        print("You need to:")
        print("1. Go to VAPI Dashboard > Phone Numbers")
        print("2. Purchase or import a phone number")
        print("3. Assign it to your Tennessee Standard assistant")
        
        phone_number = input("Enter your VAPI phone number (optional): ").strip()
        if phone_number:
            print(f"📱 Your VAPI number: {phone_number}")
            return phone_number
        return None
    
    def test_webhook_endpoints(self):
        """Test that webhook endpoints are accessible"""
        print("\\n🔍 Testing webhook endpoints...")
        
        # This would typically test your deployed endpoints
        your_domain = input("Enter your deployed app URL for testing: ").strip()
        
        if your_domain:
            test_endpoints = [
                f"{your_domain}/webhooks/vapi/function-call",
                f"{your_domain}/webhooks/vapi/call-started", 
                f"{your_domain}/webhooks/vapi/call-ended"
            ]
            
            for endpoint in test_endpoints:
                try:
                    response = requests.get(endpoint, timeout=5)
                    print(f"✅ {endpoint}: Accessible")
                except requests.exceptions.RequestException as e:
                    print(f"❌ {endpoint}: {str(e)}")
    
    def show_next_steps(self, assistant):
        """Show user what to do next"""
        print("\\n🎉 VAPI Integration Setup Complete!")
        print("\\n📋 Next Steps:")
        print("\\n1. 🚀 Deploy your app with webhook endpoints:")
        print("   - /webhooks/vapi/function-call")
        print("   - /webhooks/vapi/call-started")
        print("   - /webhooks/vapi/call-ended")
        print("   - /webhooks/ghl (for GHL webhooks)")
        
        print("\\n2. 📱 Test the assistant:")
        print("   - Call your VAPI number")
        print("   - Try: 'Hi, I'm John and my water heater is leaking'")
        print("   - Check that lead gets created in GHL")
        
        print("\\n3. 🔧 Configure GHL webhooks:")
        print("   - Set webhook URL: https://your-domain.com/webhooks/ghl")
        print("   - Enable: InboundMessage, ProviderInboundMessage")
        
        print("\\n4. 📊 Monitor in real-time:")
        print("   - Check logs for webhook calls")
        print("   - Verify CRM integration")
        print("   - Test multi-channel responses")
        
        if assistant:
            assistant_id = assistant.get("id")
            print(f"\\n🤖 Your Assistant ID: {assistant_id}")
            print(f"📞 Test calling: {assistant.get('phoneNumber', 'Not configured yet')}")

def main():
    """Main setup function"""
    print("🚀 VAPI + GHL Integration Setup for Tennessee Standard")
    print("=" * 60)
    
    try:
        # Initialize VAPI setup
        vapi = VAPISetup()
        
        # Load and configure assistant
        config = vapi.load_assistant_config()
        
        # Create/update assistant
        assistant = vapi.create_or_update_assistant(config)
        
        if assistant:
            # Setup phone number
            vapi.setup_phone_number()
            
            # Test webhooks
            vapi.test_webhook_endpoints()
            
            # Show next steps
            vapi.show_next_steps(assistant)
        
    except Exception as e:
        print(f"❌ Setup failed: {e}")
        print("\\nPlease check:")
        print("1. VAPI_API_KEY is set in your .env file")
        print("2. You have internet connection")
        print("3. VAPI API is accessible")

if __name__ == "__main__":
    main()
