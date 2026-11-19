import logging
import os
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("blockintel.database")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "blockintel")

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None


async def init_db() -> AsyncIOMotorDatabase:
    """Initialize MongoDB connection and create required unique indexes."""
    global _client, _db

    if _db is not None:
        return _db

    logger.info("Connecting to MongoDB at %s (database: %s)", MONGODB_URI.split("@")[-1], MONGODB_DATABASE)
    _client = AsyncIOMotorClient(
        MONGODB_URI,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
    )
    _db = _client[MONGODB_DATABASE]

    # Quick ping check
    try:
        await _db.command("ping")
        logger.info("Successfully connected to MongoDB database '%s'", MONGODB_DATABASE)
    except Exception as exc:
        logger.warning("MongoDB ping failed: %s. Operations will retry when database is reachable.", exc)

    # Ensure required indexes
    await _ensure_indexes(_db)

    return _db


async def _ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create unique and search indexes for all collections."""
    try:
        # Users collection indexes
        await db.users.create_index("email", unique=True, name="uniq_user_email")
        await db.users.create_index("role", name="idx_user_role")

        # Credentials collection indexes
        await db.credentials.create_index("credential_hash", unique=True, name="uniq_credential_hash")
        await db.credentials.create_index("issuer_user_id", name="idx_cred_issuer")
        await db.credentials.create_index("registered_at", name="idx_cred_registered_at")
        await db.credentials.create_index("filename", name="idx_cred_filename")

        # Audit logs collection indexes
        await db.audit_logs.create_index("timestamp", name="idx_audit_timestamp")
        await db.audit_logs.create_index("actor_user_id", name="idx_audit_actor")
        await db.audit_logs.create_index("action", name="idx_audit_action")

        # Resume profile indexes
        await db.resume_profiles.create_index("user_id", unique=True, name="uniq_resume_profile_user")
        await db.resume_profiles.create_index("updated_at", name="idx_resume_profile_updated_at")

        logger.info("MongoDB indexes verified successfully")
    except Exception as exc:
        logger.error("Failed to ensure MongoDB indexes: %s", exc)


import asyncio

def get_db() -> AsyncIOMotorDatabase:
    """Get the active database instance, adapting if the asyncio event loop changes."""
    global _db, _client
    try:
        current_loop = asyncio.get_running_loop()
    except RuntimeError:
        current_loop = None

    if _client is None or (current_loop is not None and _client.get_io_loop() != current_loop):
        _client = AsyncIOMotorClient(
            MONGODB_URI,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
        )
        _db = _client[MONGODB_DATABASE]
    return _db


async def check_db_health() -> bool:
    """Health check for MongoDB connection."""
    try:
        db = get_db()
        await db.command("ping")
        return True
    except Exception:
        return False


async def close_db() -> None:
    """Close MongoDB connection gracefully."""
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None
        logger.info("MongoDB connection closed")
