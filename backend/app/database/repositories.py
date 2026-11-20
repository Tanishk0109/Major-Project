import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from app.database.connection import get_db

logger = logging.getLogger("blockintel.repositories")


def _format_id(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Format MongoDB ObjectId to string 'id'."""
    if not doc:
        return None
    res = dict(doc)
    if "_id" in res:
        res["id"] = str(res.pop("_id"))
    return res


# ---------------------------------------------------------------------------
# User Repository
# ---------------------------------------------------------------------------

class UserRepository:

    @staticmethod
    async def get_by_id(user_id: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        try:
            doc = await db.users.find_one({"_id": ObjectId(user_id)})
            return _format_id(doc)
        except Exception as exc:
            logger.debug("Invalid ObjectId or error finding user by id %s: %s", user_id, exc)
            return None

    @staticmethod
    async def get_by_email(email: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        normalized_email = email.strip().lower()
        doc = await db.users.find_one({"email": normalized_email})
        return _format_id(doc)

    @staticmethod
    async def create_user(
        name: str,
        email: str,
        password_hash: str,
        role: str = "issuer",
        is_active: bool = True,
    ) -> Dict[str, Any]:
        db = get_db()
        normalized_email = email.strip().lower()
        now = datetime.now(timezone.utc)

        user_doc = {
            "name": name.strip(),
            "email": normalized_email,
            "password_hash": password_hash,
            "role": role,
            "is_active": is_active,
            "created_at": now,
            "updated_at": now,
            "last_login_at": None,
        }

        try:
            result = await db.users.insert_one(user_doc)
            user_doc["id"] = str(result.inserted_id)
            user_doc.pop("_id", None)
            return user_doc
        except DuplicateKeyError:
            raise ValueError(f"User with email '{normalized_email}' already exists.")

    @staticmethod
    async def list_users(skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        db = get_db()
        cursor = db.users.find().sort("created_at", -1).skip(skip).limit(limit)
        users = []
        async for doc in cursor:
            user = _format_id(doc)
            if user:
                user.pop("password_hash", None)
                users.append(user)
        return users

    @staticmethod
    async def count_users() -> int:
        db = get_db()
        return await db.users.count_documents({})

    @staticmethod
    async def update_status(user_id: str, is_active: bool) -> Optional[Dict[str, Any]]:
        db = get_db()
        try:
            res = await db.users.find_one_and_update(
                {"_id": ObjectId(user_id)},
                {"$set": {"is_active": is_active, "updated_at": datetime.now(timezone.utc)}},
                return_document=True,
            )
            user = _format_id(res)
            if user:
                user.pop("password_hash", None)
            return user
        except Exception as exc:
            logger.error("Failed to update user status: %s", exc)
            return None

    @staticmethod
    async def update_role(user_id: str, role: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        try:
            res = await db.users.find_one_and_update(
                {"_id": ObjectId(user_id)},
                {"$set": {"role": role, "updated_at": datetime.now(timezone.utc)}},
                return_document=True,
            )
            user = _format_id(res)
            if user:
                user.pop("password_hash", None)
            return user
        except Exception as exc:
            logger.error("Failed to update user role: %s", exc)
            return None

    @staticmethod
    async def update_last_login(user_id: str) -> None:
        db = get_db()
        try:
            await db.users.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": {"last_login_at": datetime.now(timezone.utc)}},
            )
        except Exception as exc:
            logger.warning("Failed to update last_login_at for %s: %s", user_id, exc)


# ---------------------------------------------------------------------------
# Credential Repository
# ---------------------------------------------------------------------------

class CredentialRepository:

    @staticmethod
    async def get_by_hash(credential_hash: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        clean_hash = credential_hash.strip().lower()
        if clean_hash.startswith("0x"):
            clean_hash = clean_hash[2:]
        doc = await db.credentials.find_one({"credential_hash": clean_hash})
        return _format_id(doc)

    @staticmethod
    async def create_credential(
        credential_hash: str,
        filename: str,
        issuer_user_id: str,
        issuer_name: str,
        network: str,
        chain_id: int,
        contract_address: str,
        registration_tx_hash: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        db = get_db()
        clean_hash = credential_hash.strip().lower()
        if clean_hash.startswith("0x"):
            clean_hash = clean_hash[2:]

        now = datetime.now(timezone.utc)
        doc = {
            "credential_hash": clean_hash,
            "filename": filename,
            "issuer_user_id": issuer_user_id,
            "issuer_name": issuer_name,
            "network": network,
            "chain_id": chain_id,
            "contract_address": contract_address,
            "registration_tx_hash": registration_tx_hash,
            "registered_at": now,
            "revocation_tx_hash": None,
            "revoked_at": None,
            "revoked_by_user_id": None,
            "is_revoked": False,
            "metadata": metadata or {},
        }

        try:
            result = await db.credentials.insert_one(doc)
            doc["id"] = str(result.inserted_id)
            doc.pop("_id", None)
            return doc
        except DuplicateKeyError:
            # If already inserted, return existing record
            existing = await db.credentials.find_one({"credential_hash": clean_hash})
            return _format_id(existing) or doc

    @staticmethod
    async def update_revocation(
        credential_hash: str,
        revocation_tx_hash: str,
        revoked_by_user_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        db = get_db()
        clean_hash = credential_hash.strip().lower()
        if clean_hash.startswith("0x"):
            clean_hash = clean_hash[2:]

        now = datetime.now(timezone.utc)
        res = await db.credentials.find_one_and_update(
            {"credential_hash": clean_hash},
            {
                "$set": {
                    "is_revoked": True,
                    "revocation_tx_hash": revocation_tx_hash,
                    "revoked_at": now,
                    "revoked_by_user_id": revoked_by_user_id,
                }
            },
            return_document=True,
        )
        return _format_id(res)

    @staticmethod
    async def list_credentials(
        issuer_user_id: Optional[str] = None,
        query: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        db = get_db()
        filter_dict: Dict[str, Any] = {}

        if issuer_user_id:
            filter_dict["issuer_user_id"] = issuer_user_id

        if query:
            clean_q = query.strip()
            filter_dict["$or"] = [
                {"filename": {"$regex": clean_q, "$options": "i"}},
                {"credential_hash": {"$regex": clean_q, "$options": "i"}},
                {"issuer_name": {"$regex": clean_q, "$options": "i"}},
            ]

        cursor = db.credentials.find(filter_dict).sort("registered_at", -1).skip(skip).limit(limit)
        items = []
        async for doc in cursor:
            items.append(_format_id(doc))
        return items

    @staticmethod
    async def count_credentials(
        issuer_user_id: Optional[str] = None,
        query: Optional[str] = None,
    ) -> int:
        db = get_db()
        filter_dict: Dict[str, Any] = {}

        if issuer_user_id:
            filter_dict["issuer_user_id"] = issuer_user_id

        if query:
            clean_q = query.strip()
            filter_dict["$or"] = [
                {"filename": {"$regex": clean_q, "$options": "i"}},
                {"credential_hash": {"$regex": clean_q, "$options": "i"}},
                {"issuer_name": {"$regex": clean_q, "$options": "i"}},
            ]

        return await db.credentials.count_documents(filter_dict)

    @staticmethod
    async def get_stats() -> Dict[str, int]:
        db = get_db()
        total = await db.credentials.count_documents({})
        revoked = await db.credentials.count_documents({"is_revoked": True})
        active = total - revoked
        return {
            "total_registered": total,
            "active_credentials": active,
            "revoked_credentials": revoked,
        }


# ---------------------------------------------------------------------------
# Audit Log Repository
# ---------------------------------------------------------------------------

class AuditLogRepository:

    @staticmethod
    async def log_event(
        action: str,
        actor_user_id: Optional[str] = None,
        actor_email: Optional[str] = None,
        resource_id: Optional[str] = None,
        success: bool = True,
        details: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> None:
        try:
            db = get_db()
            doc = {
                "action": action,
                "actor_user_id": actor_user_id,
                "actor_email": actor_email,
                "resource_id": resource_id,
                "success": success,
                "details": details,
                "ip_address": ip_address,
                "timestamp": datetime.now(timezone.utc),
            }
            await db.audit_logs.insert_one(doc)
        except Exception as exc:
            logger.warning("Failed to record audit log: %s", exc)

    @staticmethod
    async def list_logs(skip: int = 0, limit: int = 50) -> List[Dict[str, Any]]:
        try:
            db = get_db()
            cursor = db.audit_logs.find().sort("timestamp", -1).skip(skip).limit(limit)
            logs = []
            async for doc in cursor:
                logs.append(_format_id(doc))
            return logs
        except Exception as exc:
            logger.warning("Failed to list audit logs: %s", exc)
            return []


# ---------------------------------------------------------------------------
# Resume Profile Repository
# ---------------------------------------------------------------------------

class ResumeProfileRepository:

    @staticmethod
    async def get_by_user(user_id: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        doc = await db.resume_profiles.find_one({"user_id": user_id})
        return _format_id(doc)

    @staticmethod
    async def upsert(user_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        db = get_db()
        now = datetime.now(timezone.utc)
        document = dict(payload)
        document["user_id"] = user_id
        document["updated_at"] = now

        await db.resume_profiles.update_one(
            {"user_id": user_id},
            {
                "$set": document,
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )

        return await ResumeProfileRepository.get_by_user(user_id)

    @staticmethod
    async def delete(user_id: str) -> None:
        db = get_db()
        await db.resume_profiles.delete_one({"user_id": user_id})
