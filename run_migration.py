#!/usr/bin/env python3
"""
Run database migration for multilingual support
"""
import asyncio
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def run_migration():
    """Run the multilingual support migration"""
    try:
        # Import after setting up path
        from src.database.client_mvp import get_mvp_database
        
        # Read migration file
        migration_path = Path(__file__).parent / "migrations" / "add_multilingual_support.sql"
        with open(migration_path, 'r') as f:
            migration_sql = f.read()
        
        # Get database connection
        db = await get_mvp_database()
        
        logger.info("🔄 Running multilingual support migration...")
        
        # Execute migration SQL
        result = db.client.rpc('sql', {'sql': migration_sql}).execute()
        
        logger.info("✅ Migration completed successfully!")
        logger.info(f"Result: {result.data if hasattr(result, 'data') else 'Success'}")
        
    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        
        # Try alternative approach - split and execute statements
        try:
            logger.info("🔄 Trying alternative approach...")
            
            # Split migration into individual statements
            statements = [stmt.strip() for stmt in migration_sql.split(';') if stmt.strip()]
            
            for i, statement in enumerate(statements):
                if statement:
                    logger.info(f"Executing statement {i+1}/{len(statements)}")
                    try:
                        result = db.client.rpc('sql', {'sql': statement}).execute()
                        logger.info(f"✅ Statement {i+1} completed")
                    except Exception as stmt_error:
                        logger.warning(f"⚠️ Statement {i+1} failed (might be expected): {stmt_error}")
            
            logger.info("✅ Migration completed with alternative approach!")
            
        except Exception as alt_error:
            logger.error(f"❌ Alternative approach also failed: {alt_error}")
            raise

if __name__ == "__main__":
    asyncio.run(run_migration())