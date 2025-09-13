#!/usr/bin/env python3
"""
Check if agent_flow_path column exists in conversations table
"""
import os
from supabase import create_client, Client

# Get env vars
SUPABASE_URL = "https://wbuqrcijfjvfvqwpfrrc.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6IndidXFyY2lqZmp2ZnZxd3BmcnJjIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTczNjI5NDgsImV4cCI6MjA3MjkzODk0OH0.m7cFUH9_jFRiDPboxKG0UzRJx9plZEnLplHVzbWFYOM"

def check_columns():
    """Check if migration columns exist"""
    try:
        # Create client
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        
        # Try to query conversations table to see what columns exist
        result = supabase.table("conversations").select("*").limit(1).execute()
        
        if result.data:
            print("✅ Conversations table accessible")
            print(f"Available columns in first record: {list(result.data[0].keys())}")
            
            # Check for agent_flow_path specifically
            if 'agent_flow_path' in result.data[0]:
                print("✅ agent_flow_path column exists")
            else:
                print("❌ agent_flow_path column missing")
        else:
            print("⚠️ No data in conversations table, but table is accessible")
            
    except Exception as e:
        print(f"❌ Error checking database: {e}")

if __name__ == "__main__":
    check_columns()