"""
MongoDB connection manager.
Uses pymongo with a singleton pattern and safe TLS/offline handling.
"""
import certifi
from pymongo import MongoClient, ASCENDING, DESCENDING
from config import Config

_client = None
_db = None


def set_db(db_instance):
    """Inject a database instance (primarily for unit/integration tests)."""
    global _db
    _db = db_instance


def _uri_uses_tls(uri: str) -> bool:
    """Return True when the MongoDB URI requires TLS (SRV or explicit tls/ssl params)."""
    lowered = (uri or "").lower()
    return lowered.startswith("mongodb+srv://") or "tls=true" in lowered or "ssl=true" in lowered


def get_db():
    """Get the MongoDB database instance (singleton). Returns None if unreachable."""
    global _client, _db
    if _db is None:
        client = None
        try:
            print("Connecting to MongoDB...")
            kwargs = {
                "serverSelectionTimeoutMS": 5000,
                "connectTimeoutMS": 10000,
            }
            if _uri_uses_tls(Config.MONGO_URI):
                kwargs["tlsCAFile"] = certifi.where()

            client = MongoClient(Config.MONGO_URI, **kwargs)
            client.admin.command("ping")
            _client = client
            _db = client.get_default_database()
            print("MongoDB connection successful")
        except Exception as e:
            print("\nMongoDB connection unavailable")
            print(f"   Error: {e}")
            if client is not None:
                try:
                    client.close()
                except Exception:
                    pass
            _client = None
            _db = None

    return _db


def init_db() -> bool:
    """Initialize database indexes when connected. Returns True on success."""
    db = get_db()
    if db is None:
        print("Skipping MongoDB index initialization (no active database connection).")
        return False

    # Users indexes
    db.users.create_index([("email", ASCENDING)], unique=True)

    # Test results indexes
    db.test_results.create_index([("user_id", ASCENDING)])
    db.test_results.create_index([("date", DESCENDING)])

    # Submissions indexes
    db.submissions.create_index([("user_id", ASCENDING)])
    db.submissions.create_index([("status", ASCENDING)])
    db.submissions.create_index([("date", DESCENDING)])

    # Leaderboard-style compound index
    db.test_results.create_index([
        ("test_type", ASCENDING),
        ("percentile", DESCENDING),
    ])

    print("MongoDB indexes created")
    return True


def close_db():
    """Close the MongoDB connection."""
    global _client, _db
    if _client:
        _client.close()
        _client = None
    _db = None
