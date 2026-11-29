"""MongoDB Atlas connection manager with indexes, TTL policies, and safe session fallback."""

from datetime import datetime, timezone
import logging
from threading import Lock
from typing import Any, Dict, List, Optional

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.constants import (
    CONVERSATIONS_TTL_DAYS,
    MONGODB_CONNECT_TIMEOUT_MS,
    MONGODB_SERVER_SELECTION_TIMEOUT_MS,
    MONGODB_SOCKET_TIMEOUT_MS,
    POLLUTION_HISTORY_TTL_DAYS,
    SAVED_PLANS_TTL_DAYS,
)

logger = logging.getLogger("safesky.database")


class DatabaseManager:
    """Manages MongoDB Atlas collections, indexes, and fallback state."""

    def __init__(self) -> None:
        """Initialize connection state and thread-safe in-memory fallback collections."""
        self._client: Optional[MongoClient] = None
        self._db: Optional[Database] = None
        self._connected: bool = False
        self._last_error: Optional[str] = None
        self._lock = Lock()

        # In-memory fallback used only when MongoDB is not configured/reachable
        self._memory: Dict[str, List[Dict[str, Any]]] = {
            "users": [],
            "conversations": [],
            "saved_plans": [],
            "pollution_history": [],
            "user_activities": [],
        }

    @property
    def is_connected(self) -> bool:
        """Return True when MongoDB Atlas client is connected."""
        return self._connected and self._db is not None

    @property
    def storage_mode(self) -> str:
        """Return active storage backend identifier ('mongodb_atlas' or 'in_memory_fallback')."""
        return "mongodb_atlas" if self.is_connected else "in_memory_fallback"

    @property
    def last_error(self) -> Optional[str]:
        """Return the last MongoDB connection error message, if any."""
        return self._last_error

    def connect(self) -> bool:
        """Connect to MongoDB Atlas and ensure required indexes and TTLs."""
        settings = get_settings()
        if not settings.has_valid_mongodb_uri:
            self._connected = False
            self._last_error = "MONGODB_URI is not configured with real credentials."
            logger.info("MongoDB URI not configured; running with in-memory fallback store.")
            return False

        try:
            client = MongoClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=MONGODB_SERVER_SELECTION_TIMEOUT_MS,
                connectTimeoutMS=MONGODB_CONNECT_TIMEOUT_MS,
                socketTimeoutMS=MONGODB_SOCKET_TIMEOUT_MS,
            )
            client.admin.command("ping")
            db = client[settings.mongodb_db_name]
            self._ensure_indexes(db)
            self._client = client
            self._db = db
            self._connected = True
            self._last_error = None
            logger.info("Connected to MongoDB database '%s'.", settings.mongodb_db_name)
            return True
        except PyMongoError as exc:
            self._connected = False
            self._last_error = str(exc)
            logger.warning("MongoDB connection unavailable; using fallback store: %s", exc)
            return False

    def close(self) -> None:
        """Close MongoDB Atlas client connections cleanly."""
        if self._client is not None:
            self._client.close()
            self._client = None
            self._db = None
            self._connected = False

    def _ensure_indexes(self, db: Database) -> None:
        """Create query indexes and TTL expiration policies."""
        db.users.create_index([("session_id", ASCENDING)], unique=True)
        db.users.create_index([("updated_at", DESCENDING)])

        db.conversations.create_index([("session_id", ASCENDING), ("updated_at", DESCENDING)])
        db.conversations.create_index([("conversation_id", ASCENDING)], unique=True)
        # Expire inactive guest conversation logs after configured TTL
        db.conversations.create_index(
            [("updated_at", ASCENDING)],
            expireAfterSeconds=CONVERSATIONS_TTL_DAYS * 24 * 3600,
            name="conversations_ttl_30d",
        )

        db.saved_plans.create_index([("session_id", ASCENDING), ("created_at", DESCENDING)])
        db.saved_plans.create_index(
            [("created_at", ASCENDING)],
            expireAfterSeconds=SAVED_PLANS_TTL_DAYS * 24 * 3600,
            name="saved_plans_ttl_30d",
        )

        db.pollution_history.create_index(
            [("session_id", ASCENDING), ("recorded_at", DESCENDING)]
        )
        db.pollution_history.create_index(
            [("latitude", ASCENDING), ("longitude", ASCENDING), ("recorded_at", DESCENDING)]
        )
        db.pollution_history.create_index(
            [("recorded_at", ASCENDING)],
            expireAfterSeconds=POLLUTION_HISTORY_TTL_DAYS * 24 * 3600,
            name="pollution_history_ttl_60d",
        )

        db.user_activities.create_index(
            [("session_id", ASCENDING), ("created_at", DESCENDING)]
        )

    def upsert_user_profile(self, session_id: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create or update non-sensitive household preferences for a session."""
        now = datetime.now(timezone.utc)
        doc = {
            **profile_data,
            "session_id": session_id,
            "updated_at": now,
        }
        if self.is_connected and self._db is not None:
            self._db.users.update_one(
                {"session_id": session_id},
                {"$set": doc, "$setOnInsert": {"created_at": now}},
                upsert=True,
            )
            saved = self._db.users.find_one({"session_id": session_id}, {"_id": 0})
            return saved or doc

        with self._lock:
            for idx, existing in enumerate(self._memory["users"]):
                if existing.get("session_id") == session_id:
                    merged = {**existing, **doc}
                    self._memory["users"][idx] = merged
                    return merged
            doc["created_at"] = now
            self._memory["users"].append(doc)
            return doc

    def get_user_profile(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve stored user preferences for a session, or None if unset."""
        if self.is_connected and self._db is not None:
            return self._db.users.find_one({"session_id": session_id}, {"_id": 0})
        with self._lock:
            for existing in self._memory["users"]:
                if existing.get("session_id") == session_id:
                    return dict(existing)
        return None

    def get_conversation(self, session_id: str, conversation_id: Optional[str] = None) -> Dict[str, Any]:
        """Return conversation history document for a session."""
        cid = conversation_id or f"conv_{session_id}"
        if self.is_connected and self._db is not None:
            doc = self._db.conversations.find_one(
                {"session_id": session_id, "conversation_id": cid}, {"_id": 0}
            )
            if doc:
                return doc
            return {"conversation_id": cid, "session_id": session_id, "messages": []}

        with self._lock:
            for doc in self._memory["conversations"]:
                if doc.get("session_id") == session_id and doc.get("conversation_id") == cid:
                    return dict(doc)
        return {"conversation_id": cid, "session_id": session_id, "messages": []}

    def append_conversation_messages(
        self, session_id: str, conversation_id: str, new_messages: List[Dict[str, Any]]
    ) -> None:
        """Append chat messages while bounding retained history to the latest 40 messages."""
        now = datetime.now(timezone.utc)
        if self.is_connected and self._db is not None:
            self._db.conversations.update_one(
                {"session_id": session_id, "conversation_id": conversation_id},
                {
                    "$push": {"messages": {"$each": new_messages, "$slice": -40}},
                    "$set": {"updated_at": now},
                    "$setOnInsert": {"created_at": now},
                },
                upsert=True,
            )
            return

        with self._lock:
            for doc in self._memory["conversations"]:
                if doc.get("session_id") == session_id and doc.get("conversation_id") == conversation_id:
                    doc["messages"] = (doc.get("messages", []) + new_messages)[-40:]
                    doc["updated_at"] = now
                    return
            self._memory["conversations"].append(
                {
                    "conversation_id": conversation_id,
                    "session_id": session_id,
                    "messages": new_messages[-40:],
                    "created_at": now,
                    "updated_at": now,
                }
            )

    def clear_conversation(self, session_id: str, conversation_id: Optional[str] = None) -> None:
        """Remove stored messages for the given conversation."""
        cid = conversation_id or f"conv_{session_id}"
        if self.is_connected and self._db is not None:
            self._db.conversations.delete_one(
                {"session_id": session_id, "conversation_id": cid}
            )
            return
        with self._lock:
            self._memory["conversations"] = [
                doc
                for doc in self._memory["conversations"]
                if not (doc.get("session_id") == session_id and doc.get("conversation_id") == cid)
            ]

    def save_daily_plan(self, session_id: str, plan_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Store a generated Smart Daily Plan for a session."""
        now = datetime.now(timezone.utc)
        record = {**plan_doc, "session_id": session_id, "created_at": now}
        if self.is_connected and self._db is not None:
            self._db.saved_plans.insert_one({**record})
            return record
        with self._lock:
            self._memory["saved_plans"].append(record)
            self._memory["saved_plans"] = self._memory["saved_plans"][-100:]
        return record

    def get_latest_plan(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Return the most recently saved Smart Daily Plan for a session."""
        if self.is_connected and self._db is not None:
            return self._db.saved_plans.find_one(
                {"session_id": session_id},
                {"_id": 0},
                sort=[("created_at", DESCENDING)],
            )
        with self._lock:
            matches = [p for p in self._memory["saved_plans"] if p.get("session_id") == session_id]
            return dict(matches[-1]) if matches else None

    def log_pollution_reading(self, session_id: str, reading: Dict[str, Any]) -> None:
        """Log a deduplicated environmental observation for trend and alert checks."""
        now = datetime.now(timezone.utc)
        record = {**reading, "session_id": session_id, "recorded_at": now}
        if self.is_connected and self._db is not None:
            # Avoid duplicate entries within 5 minutes for the same coordinates
            latest = self._db.pollution_history.find_one(
                {
                    "session_id": session_id,
                    "latitude": round(float(reading.get("latitude", 0)), 3),
                    "longitude": round(float(reading.get("longitude", 0)), 3),
                },
                sort=[("recorded_at", DESCENDING)],
            )
            if latest and (now - latest["recorded_at"].replace(tzinfo=timezone.utc)).total_seconds() < 300:
                return
            self._db.pollution_history.insert_one({**record})
            return

        with self._lock:
            self._memory["pollution_history"].append(record)
            self._memory["pollution_history"] = self._memory["pollution_history"][-200:]

    def log_user_activity(self, session_id: str, activity: Dict[str, Any]) -> Dict[str, Any]:
        """Record an environmental impact commute calculation for a session."""
        now = datetime.now(timezone.utc)
        record = {**activity, "session_id": session_id, "created_at": now}
        if self.is_connected and self._db is not None:
            self._db.user_activities.insert_one({**record})
            return record
        with self._lock:
            self._memory["user_activities"].append(record)
            self._memory["user_activities"] = self._memory["user_activities"][-200:]
        return record

    def get_history(self, session_id: str, limit: int = 20) -> Dict[str, Any]:
        """Return recent pollution observations, activity logs, and saved daily plans."""
        if self.is_connected and self._db is not None:
            pollution = list(
                self._db.pollution_history.find({"session_id": session_id}, {"_id": 0})
                .sort("recorded_at", DESCENDING)
                .limit(limit)
            )
            activities = list(
                self._db.user_activities.find({"session_id": session_id}, {"_id": 0})
                .sort("created_at", DESCENDING)
                .limit(limit)
            )
            plans = list(
                self._db.saved_plans.find({"session_id": session_id}, {"_id": 0})
                .sort("created_at", DESCENDING)
                .limit(limit)
            )
            return {
                "pollution_history": pollution,
                "user_activities": activities,
                "saved_plans": plans,
                "storage_mode": self.storage_mode,
            }

        with self._lock:
            pollution = [
                dict(r) for r in reversed(self._memory["pollution_history"]) if r.get("session_id") == session_id
            ][:limit]
            activities = [
                dict(r) for r in reversed(self._memory["user_activities"]) if r.get("session_id") == session_id
            ][:limit]
            plans = [
                dict(r) for r in reversed(self._memory["saved_plans"]) if r.get("session_id") == session_id
            ][:limit]
            return {
                "pollution_history": pollution,
                "user_activities": activities,
                "saved_plans": plans,
                "storage_mode": self.storage_mode,
            }


db_manager = DatabaseManager()

