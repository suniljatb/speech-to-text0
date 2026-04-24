from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import get_settings

settings = get_settings()
client = AsyncIOMotorClient(settings.mongodb_url)
database: AsyncIOMotorDatabase = client[settings.mongodb_db]


def get_database() -> AsyncIOMotorDatabase:
    return database
