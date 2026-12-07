import os
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongodb:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "ffe_chess")


class MongoService:
    _client: AsyncIOMotorClient | None = None

    @classmethod
    def get_collection(cls):
        if cls._client is None:
            cls._client = AsyncIOMotorClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        return cls._client[MONGO_DB_NAME]["analyses_history"]

    @classmethod
    async def save_analysis(cls, analysis_data: dict) -> None:
        try:
            doc = {
                **analysis_data,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            await cls.get_collection().insert_one(doc)
        except Exception:
            pass

    @classmethod
    async def get_recent_analyses(cls, limit: int = 10) -> list[dict]:
        try:
            cursor = (
                cls.get_collection()
                .find({}, {"_id": 0})
                .sort("created_at", -1)
                .limit(limit)
            )
            return await cursor.to_list(length=limit)
        except Exception:
            return []