#!/usr/bin/env python3
"""
Run database migration using Supabase RPC
"""
from supabase import create_client, Client

SUPABASE_URL = "https://wbuqrcijfjvfvqwpfrrc.supabase.co"
SERVICE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6IndidXFyY2lqZmp2ZnZxd3BmcnJjIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc1NzM2Mjk0OCwiZXhwIjoyMDcyOTM4OTQ4fQ.sqIhBr7mfytizzvbp51ZcGOuXnjBBLOVcUeXH4HG910"

def run_migration():
    """Run the migration using sql RPC function"""
    try:
        supabase: Client = create_client(SUPABASE_URL, SERVICE_KEY)
        
        print("🔄 Adding agent_flow_path column...")
        
        # Try the sql RPC function
        sql = "ALTER TABLE conversations ADD COLUMN IF NOT EXISTS agent_flow_path JSONB DEFAULT '[]'::jsonb;"
        result = supabase.rpc('sql', {'query': sql}).execute()
        print(f"✅ Added column: {result.data}")
        
    except Exception as e:
        print(f"❌ RPC sql failed: {e}")
        
        # Final approach: use PostgREST direct
        try:
            print("🔄 Trying PostgREST approach...")
            
            # Create a migration function and call it
            create_func = """
            CREATE OR REPLACE FUNCTION migrate_agent_flow_path() 
            RETURNS TEXT AS $$
            BEGIN
                ALTER TABLE conversations ADD COLUMN IF NOT EXISTS agent_flow_path JSONB DEFAULT '[]'::jsonb;
                RETURN 'Migration completed successfully';
            END;
            $$ LANGUAGE plpgsql;
            """
            
            # Create the function
            supabase.rpc('sql', {'query': create_func}).execute()
            
            # Call the function  
            result = supabase.rpc('migrate_agent_flow_path').execute()
            print(f"✅ Migration completed: {result.data}")
            
            # Clean up
            cleanup = "DROP FUNCTION IF EXISTS migrate_agent_flow_path();"
            supabase.rpc('sql', {'query': cleanup}).execute()
            
        except Exception as final_e:
            print(f"❌ All approaches failed: {final_e}")
            print("🔧 Manual solution needed - please run this SQL in Supabase dashboard:")
            print("ALTER TABLE conversations ADD COLUMN IF NOT EXISTS agent_flow_path JSONB DEFAULT '[]'::jsonb;")

if __name__ == "__main__":
    run_migration()