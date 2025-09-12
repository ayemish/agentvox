import asyncio
from src.database.client_mvp import get_mvp_database

async def check_industries():
    db = await get_mvp_database()
    result = db.client.table('industry_configs').select('industry_key').execute()
    print('Available industries:', [r['industry_key'] for r in result.data])

asyncio.run(check_industries())