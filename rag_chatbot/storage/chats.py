from datetime import datetime, timezone

from bson import ObjectId
from pymongo import MongoClient

from rag_chatbot.config import MONGODB_DB, MONGODB_URI


def ensure_chat_indexes() -> None:
    """Create indexes for chats, chat_documents, and messages."""
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        db = client[MONGODB_DB]
        db["chats"].create_index(
            [("owner_id", 1), ("updated_at", -1)],
            name="owner_chats_by_updated",
        )
        db["chat_documents"].create_index(
            [("owner_id", 1), ("chat_id", 1), ("document_id", 1)],
            unique=True,
            name="unique_chat_document_attachment",
        )
        db["messages"].create_index(
            [("owner_id", 1), ("chat_id", 1), ("created_at", 1), ("_id", 1)],
            name="chat_messages_chronological",
        )


def create_chat(owner_id: ObjectId, title: str = "New Chat") -> ObjectId:
    cleaned_title = title.strip() or "New Chat"
    now = datetime.now(timezone.utc)
    record = {
        "owner_id": owner_id,
        "title": cleaned_title,
        "created_at": now,
        "updated_at": now,
    }
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        return client[MONGODB_DB]["chats"].insert_one(record).inserted_id


def list_user_chats(owner_id: ObjectId) -> list[dict]:
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        cursor = (
            client[MONGODB_DB]["chats"]
            .find({"owner_id": owner_id})
            .sort([("updated_at", -1), ("_id", -1)])
        )
        return list(cursor)


def get_user_chat(owner_id: ObjectId, chat_id: ObjectId) -> dict | None:
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        return client[MONGODB_DB]["chats"].find_one(
            {"_id": chat_id, "owner_id": owner_id}
        )


def rename_chat(owner_id: ObjectId, chat_id: ObjectId, new_title: str) -> bool:
    cleaned_title = new_title.strip()
    if not cleaned_title:
        raise ValueError("Chat title cannot be empty.")

    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        result = client[MONGODB_DB]["chats"].update_one(
            {"_id": chat_id, "owner_id": owner_id},
            {
                "$set": {
                    "title": cleaned_title,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )
        return result.modified_count == 1


def set_chat_documents(
    owner_id: ObjectId,
    chat_id: ObjectId,
    document_ids: list[ObjectId],
) -> list[ObjectId]:
    """Attach only owner's ready documents to an owned chat (replaces current selection)."""
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        db = client[MONGODB_DB]

        if db["chats"].find_one({"_id": chat_id, "owner_id": owner_id}) is None:
            raise ValueError("Chat not found for this user.")

        valid_docs = list(
            db["documents"].find(
                {
                    "_id": {"$in": document_ids},
                    "owner_id": owner_id,
                    "status": "ready",
                },
                {"_id": 1},
            )
        )
        valid_ids = [doc["_id"] for doc in valid_docs]

        # Remove links no longer selected
        db["chat_documents"].delete_many(
            {
                "owner_id": owner_id,
                "chat_id": chat_id,
                "document_id": {"$nin": valid_ids},
            }
        )

        # Upsert each valid attachment
        now = datetime.now(timezone.utc)
        for doc_id in valid_ids:
            db["chat_documents"].update_one(
                {"owner_id": owner_id, "chat_id": chat_id, "document_id": doc_id},
                {"$setOnInsert": {"attached_at": now}},
                upsert=True,
            )

        return valid_ids


def list_chat_document_ids(owner_id: ObjectId, chat_id: ObjectId) -> list[ObjectId]:
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        cursor = client[MONGODB_DB]["chat_documents"].find(
            {"owner_id": owner_id, "chat_id": chat_id},
            {"document_id": 1},
        )
        return [row["document_id"] for row in cursor]


def add_message(
    *,
    owner_id: ObjectId,
    chat_id: ObjectId,
    role: str,
    content: str,
    citations: list[dict] | None = None,
) -> ObjectId:
    if role not in {"user", "assistant"}:
        raise ValueError("Role must be 'user' or 'assistant'.")

    now = datetime.now(timezone.utc)
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        db = client[MONGODB_DB]

        if db["chats"].find_one({"_id": chat_id, "owner_id": owner_id}) is None:
            raise ValueError("Chat not found for this user.")

        record = {
            "owner_id": owner_id,
            "chat_id": chat_id,
            "role": role,
            "content": content,
            "citations": citations or [],
            "created_at": now,
        }
        msg_id = db["messages"].insert_one(record).inserted_id
        db["chats"].update_one(
            {"_id": chat_id, "owner_id": owner_id},
            {"$set": {"updated_at": now}},
        )
        return msg_id


def list_chat_messages(owner_id: ObjectId, chat_id: ObjectId) -> list[dict]:
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        db = client[MONGODB_DB]
        if db["chats"].find_one({"_id": chat_id, "owner_id": owner_id}) is None:
            return []

        cursor = (
            db["messages"]
            .find({"owner_id": owner_id, "chat_id": chat_id})
            .sort([("created_at", 1), ("_id", 1)])
        )
        return list(cursor)


def delete_chat(owner_id: ObjectId, chat_id: ObjectId) -> bool:
    """Delete a chat, its messages, and its document links. Safe to repeat."""
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        db = client[MONGODB_DB]
        db["messages"].delete_many({"owner_id": owner_id, "chat_id": chat_id})
        db["chat_documents"].delete_many({"owner_id": owner_id, "chat_id": chat_id})
        result = db["chats"].delete_one({"_id": chat_id, "owner_id": owner_id})
        return result.deleted_count == 1