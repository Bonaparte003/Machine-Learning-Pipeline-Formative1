# MongoDB cache layer (optional).
from config import MONGODB_URI, MONGODB_DB, MONGODB_COLLECTION

_mongo_client = None
_mongo_db = None


def get_mongo():
    global _mongo_client, _mongo_db
    try:
        from pymongo import MongoClient
        if _mongo_client is None:
            _mongo_client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=2000)
            _mongo_db = _mongo_client[MONGODB_DB]
        _mongo_client.admin.command("ping")
        return _mongo_db[MONGODB_COLLECTION]
    except Exception:
        return None
