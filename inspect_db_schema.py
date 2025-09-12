#!/usr/bin/env python3
"""
Quick script to inspect current Supabase database schema
"""
import asyncio
from src.database.client_mvp import get_mvp_database

async def inspect_schema():
    """Inspect current database schema"""
    try:
        db = await get_mvp_database()
        
        print("🔍 Inspecting Supabase Database Schema...")
        print("=" * 50)
        
        # Test each table mentioned in the models
        tables_to_check = [
            "customers",
            "conversations", 
            "messages",
            "appointments",
            "conversation_summaries",
            "agent_metrics",
            "agent_interactions",
            "industry_configs",
            "crm_sync_logs"
        ]
        
        existing_tables = []
        missing_tables = []
        
        for table_name in tables_to_check:
            try:
                # Try a simple count query
                result = db.client.table(table_name).select("*", count="exact").limit(1).execute()
                count = result.count if hasattr(result, 'count') else len(result.data)
                existing_tables.append(f"✅ {table_name} (rows: {count})")
                
                # Get first row to see structure
                if result.data:
                    first_row = result.data[0]
                    columns = list(first_row.keys())
                    print(f"   📋 Columns: {', '.join(columns[:10])}{'...' if len(columns) > 10 else ''}")
                
            except Exception as e:
                missing_tables.append(f"❌ {table_name} - {str(e)}")
        
        print("\n📊 EXISTING TABLES:")
        for table in existing_tables:
            print(f"  {table}")
            
        print(f"\n❌ MISSING TABLES:")
        for table in missing_tables:
            print(f"  {table}")
            
        print(f"\n📈 SUMMARY:")
        print(f"  Existing: {len(existing_tables)}")
        print(f"  Missing: {len(missing_tables)}")
        print(f"  Database connection: {'✅ Connected' if db.client else '❌ Failed'}")
        
    except Exception as e:
        print(f"❌ Database inspection failed: {e}")

if __name__ == "__main__":
    asyncio.run(inspect_schema())