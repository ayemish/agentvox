#!/usr/bin/env python3
"""
Show current customer data structure and metadata usage
"""
import asyncio
import json
from src.database.client_mvp import get_mvp_database

async def show_customer_data():
    """Show current customer data structure"""
    try:
        db = await get_mvp_database()
        
        print("👥 CURRENT CUSTOMERS DATA:")
        print("=" * 50)
        
        # Get all customers
        result = db.client.table("customers").select("*").execute()
        
        if not result.data:
            print("No customers found")
            return
            
        for i, customer in enumerate(result.data, 1):
            print(f"\n🔹 Customer {i}:")
            print(f"  ID: {customer.get('id')}")
            print(f"  Name: {customer.get('first_name', 'N/A')} {customer.get('last_name', 'N/A')}")
            print(f"  Phone: {customer.get('phone', 'N/A')}")
            print(f"  Email: {customer.get('email', 'N/A')}")
            print(f"  Industry: {customer.get('industry_key', 'N/A')}")
            print(f"  CRM Type: {customer.get('primary_crm_type', 'N/A')}")
            print(f"  Lifecycle: {customer.get('lifecycle_stage', 'N/A')}")
            
            # Show metadata (this is where we can store unified context!)
            metadata = customer.get('metadata', {})
            if metadata:
                print(f"  📊 Metadata: {json.dumps(metadata, indent=4)}")
            else:
                print(f"  📊 Metadata: Empty (ready for unified context)")
            
            # Show tags
            tags = customer.get('tags', [])
            if tags:
                print(f"  🏷️  Tags: {', '.join(tags)}")
            else:
                print(f"  🏷️  Tags: None")
                
        print(f"\n📈 TOTAL CUSTOMERS: {len(result.data)}")
        
        # Check conversations for these customers
        print(f"\n💬 CONVERSATIONS BY CHANNEL:")
        print("-" * 30)
        
        conversations_result = db.client.table("conversations").select("customer_id, channel").execute()
        
        channel_counts = {}
        customer_conversations = {}
        
        for conv in conversations_result.data:
            customer_id = conv.get('customer_id')
            channel = conv.get('channel')
            
            # Count by channel
            if channel not in channel_counts:
                channel_counts[channel] = 0
            channel_counts[channel] += 1
            
            # Count by customer
            if customer_id not in customer_conversations:
                customer_conversations[customer_id] = []
            customer_conversations[customer_id].append(channel)
        
        for channel, count in channel_counts.items():
            print(f"  📱 {channel}: {count} conversations")
            
        print(f"\n🔄 CROSS-CHANNEL CUSTOMERS:")
        print("-" * 30)
        
        for customer_id, channels in customer_conversations.items():
            unique_channels = list(set(channels))
            if len(unique_channels) > 1:
                print(f"  👤 {customer_id}: {', '.join(unique_channels)} ({len(channels)} total convos)")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(show_customer_data())