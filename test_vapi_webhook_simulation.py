#!/usr/bin/env python3
"""
VAPI Webhook Simulation Test
Simulates the exact webhook that caused the previous errors to test our fixes
"""

import asyncio
import aiohttp
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Your deployed URL - update this to your actual deployment
BASE_URL = "https://voice-agent-platform-production.up.railway.app"
WEBHOOK_URL = f"{BASE_URL}/webhooks/vapi/function-call"

# Exact webhook data from your error logs
VAPI_WEBHOOK_DATA = {
    "message": {
        "timestamp": 1757710500558,
        "type": "tool-calls",
        "toolCalls": [
            {
                "id": "call_CpaR6uiOJMWvJrD9iyz5hsAq",
                "type": "function",
                "function": {
                    "name": "get_contact_info",
                    "arguments": {"phone": "2025400350"}
                }
            }
        ],
        "toolCallList": [
            {
                "id": "call_CpaR6uiOJMWvJrD9iyz5hsAq",
                "type": "function", 
                "function": {
                    "name": "get_contact_info",
                    "arguments": {"phone": "2025400350"}
                }
            }
        ],
        "toolWithToolCallList": [
            {
                "type": "function",
                "function": {
                    "name": "get_contact_info",
                    "parameters": {
                        "type": "object",
                        "required": [],
                        "properties": {
                            "name": {"type": "string", "description": "Name to search for"},
                            "email": {"type": "string", "description": "Email address to search for"},
                            "phone": {"type": "string", "description": "Phone number to search for"}
                        }
                    },
                    "description": "Retrieve contact information from the CRM system"
                },
                "server": {"url": f"{BASE_URL}/webhooks/vapi/function-call"},
                "messages": [],
                "toolCall": {
                    "id": "call_CpaR6uiOJMWvJrD9iyz5hsAq",
                    "type": "function",
                    "function": {
                        "name": "get_contact_info",
                        "arguments": {"phone": "2025400350"}
                    }
                }
            }
        ],
        "artifact": {
            "messages": [
                {
                    "role": "system",
                    "message": "You are a professional customer service representative for TN Standard...",
                    "time": 1757710462840,
                    "secondsFromStart": 0
                },
                {
                    "role": "bot",
                    "message": "Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?",
                    "time": 1757710464768,
                    "endTime": 1757710469058.0002,
                    "secondsFromStart": 1.68,
                    "duration": 4050.000244140625,
                    "source": ""
                },
                {
                    "role": "user",
                    "message": "Because I wanted to learn more about your service I need to have someone come to my home. To make sure that my faucet is tightened. It's really loose right now.",
                    "time": 1757710472278.001,
                    "endTime": 1757710485798,
                    "secondsFromStart": 9.190001,
                    "duration": 9810.0009765625
                },
                {
                    "role": "bot",
                    "message": "I'd be happy to help with that. To get started, can I have your phone number so I can check if you're already in our system?",
                    "time": 1757710487808,
                    "endTime": 1757710493388.001,
                    "secondsFromStart": 24.72,
                    "duration": 5420.0009765625,
                    "source": ""
                },
                {
                    "role": "user",
                    "message": "Sure. It's 2 0 2 5 4 0 0 3 5 0.",
                    "time": 1757710493918,
                    "endTime": 1757710497748,
                    "secondsFromStart": 30.83,
                    "duration": 3830
                }
            ]
        },
        "call": {
            "id": "f10a4f96-ce59-4988-9091-b29e8597c5bf",
            "orgId": "cb413967-31fe-4029-aa82-d9ee46216c50",
            "createdAt": "2025-09-12T20:54:22.646Z",
            "updatedAt": "2025-09-12T20:54:22.646Z",
            "type": "webCall",
            "cost": 0,
            "monitor": {
                "listenUrl": "wss://phone-call-websocket.aws-us-west-2-backend-production3.vapi.ai/f10a4f96-ce59-4988-9091-b29e8597c5bf/listen",
                "controlUrl": "https://phone-call-websocket.aws-us-west-2-backend-production3.vapi.ai/f10a4f96-ce59-4988-9091-b29e8597c5bf/control"
            },
            "transport": {
                "provider": "daily",
                "assistantVideoEnabled": False,
                "callUrl": "https://vapi.daily.co/CdTRgr4fbADgxAkaTSjL"
            },
            "webCallUrl": "https://vapi.daily.co/CdTRgr4fbADgxAkaTSjL",
            "status": "queued",
            "assistantId": "2e284d87-0f96-48a2-ba5e-c09a13ab9354"
        },
        "assistant": {
            "id": "2e284d87-0f96-48a2-ba5e-c09a13ab9354",
            "orgId": "cb413967-31fe-4029-aa82-d9ee46216c50",
            "name": "2. TN Standard Demo - Tool Call"
        }
    }
}

# Second webhook - get_free_slots call
VAPI_WEBHOOK_DATA_2 = {
    "message": {
        "timestamp": 1757710525623,
        "type": "tool-calls",
        "toolCalls": [
            {
                "id": "call_XcfpeOFBHT3nlwRHYh7HZpYc",
                "type": "function",
                "function": {
                    "name": "get_free_slots",
                    "arguments": {"date": "2025-09-18", "timezone": "America/New_York"}
                }
            }
        ],
        "toolCallList": [
            {
                "id": "call_XcfpeOFBHT3nlwRHYh7HZpYc",
                "type": "function",
                "function": {
                    "name": "get_free_slots", 
                    "arguments": {"date": "2025-09-18", "timezone": "America/New_York"}
                }
            }
        ],
        "call": {
            "id": "f10a4f96-ce59-4988-9091-b29e8597c5bf"
        }
    }
}

# Third webhook - book_appointment call
VAPI_WEBHOOK_DATA_3 = {
    "message": {
        "timestamp": 1757710539043,
        "type": "tool-calls", 
        "toolCalls": [
            {
                "id": "call_9eFw5a8F4EkpzCQYWtn8md3u",
                "type": "function",
                "function": {
                    "name": "book_appointment",
                    "arguments": {
                        "address": "9505 locust hill drive, great falls, va, 22066",
                        "contact_id": "MwsTWCWiZbrDfS2QPPBt",
                        "date": "2025-09-18",
                        "time": "9:00 AM",
                        "email": "hacheng1@gmail.com",
                        "service": "Faucet tightening"
                    }
                }
            }
        ],
        "call": {
            "id": "f10a4f96-ce59-4988-9091-b29e8597c5bf"
        }
    }
}


async def test_vapi_webhook(webhook_data: dict, test_name: str):
    """Send a simulated VAPI webhook and check response"""
    print(f"\n{'='*50}")
    print(f"🧪 Testing: {test_name}")
    print(f"{'='*50}")
    
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "VAPI/1.0"
    }
    
    timeout = aiohttp.ClientTimeout(total=30)
    
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            print(f"📡 Sending webhook to: {WEBHOOK_URL}")
            print(f"📋 Function: {webhook_data['message']['toolCalls'][0]['function']['name']}")
            print(f"📝 Arguments: {webhook_data['message']['toolCalls'][0]['function']['arguments']}")
            
            async with session.post(WEBHOOK_URL, json=webhook_data, headers=headers) as response:
                status = response.status
                response_text = await response.text()
                
                print(f"📊 Response Status: {status}")
                
                if status == 200:
                    try:
                        response_json = json.loads(response_text)
                        print("✅ SUCCESS! Response:")
                        print(json.dumps(response_json, indent=2))
                    except json.JSONDecodeError:
                        print(f"✅ SUCCESS! Response (text): {response_text}")
                else:
                    print(f"❌ FAILED! Status: {status}")
                    print(f"Error: {response_text}")
                
                return status == 200
                
    except asyncio.TimeoutError:
        print("⏰ TIMEOUT! The webhook took too long to respond")
        return False
    except aiohttp.ClientConnectorError as e:
        print(f"🔌 CONNECTION ERROR! Could not connect to {WEBHOOK_URL}")
        print(f"Error: {e}")
        return False
    except Exception as e:
        print(f"💥 UNEXPECTED ERROR: {e}")
        return False


async def main():
    """Run all VAPI webhook tests"""
    print("🚀 Starting VAPI Webhook Simulation Tests")
    print(f"🎯 Target URL: {WEBHOOK_URL}")
    
    tests = [
        (VAPI_WEBHOOK_DATA, "get_contact_info - Phone Lookup"),
        (VAPI_WEBHOOK_DATA_2, "get_free_slots - Availability Check"), 
        (VAPI_WEBHOOK_DATA_3, "book_appointment - Schedule Appointment")
    ]
    
    results = []
    
    for webhook_data, test_name in tests:
        success = await test_vapi_webhook(webhook_data, test_name)
        results.append((test_name, success))
        
        # Small delay between tests
        await asyncio.sleep(2)
    
    # Summary
    print(f"\n{'='*60}")
    print("📊 TEST RESULTS SUMMARY")
    print(f"{'='*60}")
    
    passed = 0
    for test_name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status} - {test_name}")
        if success:
            passed += 1
    
    print(f"\n🎯 Overall: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 ALL TESTS PASSED! Your webhook processing is working correctly!")
    else:
        print("⚠️  Some tests failed. Check the error messages above.")


if __name__ == "__main__":
    print("🧪 VAPI Webhook Simulator")
    print("This script simulates the exact webhooks from your error logs")
    print("to test if the fixes resolved the issues.\n")
    
    # Use default URL (Railway deployment)
    print(f"📡 Using webhook URL: {WEBHOOK_URL}")
    
    asyncio.run(main())