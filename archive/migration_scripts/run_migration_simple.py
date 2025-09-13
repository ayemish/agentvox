#!/usr/bin/env python3
"""
Run database migration using Supabase client
"""
from supabase import create_client, Client

# Get env vars  
SUPABASE_URL = "https://wbuqrcijfjvfvqwpfrrc.supabase.co"
SERVICE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6IndidXFyY2lqZmp2ZnZxd3BmcnJjIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc1NzM2Mjk0OCwiZXhwIjoyMDcyOTM4OTQ4fQ.sqIhBr7mfytizzvbp51ZcGOuXnjBBLOVcUeXH4HG910"

def run_migration():
    """Run the migration"""
    try:
        # Create client with service role key for admin operations
        supabase: Client = create_client(SUPABASE_URL, SERVICE_KEY)
        
        print("🔄 Running migration...")
        
        # Add the missing column
        sql = """
        ALTER TABLE conversations
        ADD COLUMN IF NOT EXISTS agent_flow_path JSONB DEFAULT '[]'::jsonb;
        """
        
        result = supabase.rpc('exec_sql', {'sql': sql}).execute()
        print(f"✅ Migration result: {result}")
        
        # Verify the column was added
        check_sql = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'conversations' AND column_name = 'agent_flow_path';
        """
        
        check_result = supabase.rpc('exec_sql', {'sql': check_sql}).execute()
        print(f"✅ Verification: {check_result}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        
        # Try alternative approach
        try:
            print("🔄 Trying direct table modification...")
            
            # Just add the essential column
            alt_sql = "ALTER TABLE conversations ADD COLUMN agent_flow_path JSONB DEFAULT '[]'::jsonb;"
            result = supabase.rpc('exec_sql', {'sql': alt_sql}).execute()
            print(f"✅ Alternative succeeded: {result}")
            
        except Exception as alt_e:
            print(f"❌ Alternative failed: {alt_e}")
            
            # Manual check - see if column exists
            try:
                print("🔄 Checking if column already exists...")
                result = supabase.table("conversations").select("agent_flow_path").limit(1).execute()
                print("✅ agent_flow_path column already exists!")
                
            except Exception as check_e:
                print(f"❌ Column does not exist: {check_e}")

if __name__ == "__main__":
    run_migration()