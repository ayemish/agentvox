#!/usr/bin/env python3
"""
Check current database schema to see what columns already exist
"""
from supabase import create_client, Client

SUPABASE_URL = "https://wbuqrcijfjvfvqwpfrrc.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6IndidXFyY2lqZmp2ZnZxd3BmcnJjIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTczNjI5NDgsImV4cCI6MjA3MjkzODk0OH0.m7cFUH9_jFRiDPboxKG0UzRJx9plZEnLplHVzbWFYOM"

def check_schema():
    """Check what tables and columns we have"""
    try:
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        
        tables = ['customers', 'conversations', 'messages']
        
        for table in tables:
            print(f"\n🔍 Checking {table} table:")
            try:
                # Try to insert a dummy record to see what columns are expected
                result = supabase.table(table).select("*").limit(1).execute()
                
                if result.data:
                    print(f"✅ {table} columns: {list(result.data[0].keys())}")
                else:
                    print(f"⚠️ {table} is empty, trying to see required columns...")
                    
                    # Try a minimal insert to see what's required
                    if table == 'customers':
                        test_data = {"phone": "test", "first_name": "test"}
                    elif table == 'conversations':
                        test_data = {"customer_id": "00000000-0000-0000-0000-000000000000", "channel": "sms"}
                    elif table == 'messages':
                        test_data = {"conversation_id": "00000000-0000-0000-0000-000000000000", "content": "test", "sender_type": "customer"}
                    
                    try:
                        # This will fail but show us what columns are expected
                        supabase.table(table).insert(test_data).execute()
                    except Exception as insert_e:
                        print(f"📋 {table} schema info from error: {str(insert_e)}")
                        
            except Exception as e:
                print(f"❌ Error checking {table}: {e}")
                
    except Exception as e:
        print(f"❌ Database connection error: {e}")

if __name__ == "__main__":
    check_schema()