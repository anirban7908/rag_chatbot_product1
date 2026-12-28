from datetime import datetime, timezone
from bson import ObjectId
from pymongo import MongoClient
from rag_chatbot.config import MONGODB_DB, MONGODB_URI

def ensure_document_name_index() -> str:
    """Enforce one normalized document name per owner."""
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        documents = client[MONGODB_DB]["documents"]
        return documents.create_index(
            [("owner_id", 1), ("name_key", 1)],
            unique=True,
            name="unique_owner_document_name",
        )
    
    
def normalize_document_name(display_name: str) -> tuple[str, str]:
    """Return the cleaned display name and its lookup key."""
    cleaned_name = display_name.strip()
    if not cleaned_name:
        raise ValueError("Enter a document name.")

    return cleaned_name, cleaned_name.casefold()

def create_document_record(
    *,
    document_id: ObjectId,
    owner_id: ObjectId,
    display_name: str,
    file_key: str,
    file_type: str,
) -> ObjectId:
    """Insert a document record with an initial processing status."""
    cleaned_name, name_key = normalize_document_name(display_name)

    record = {
        "_id": document_id,
        "owner_id": owner_id,
        "display_name": cleaned_name,
        "name_key": name_key,
        "file_key": file_key,
        "file_type": file_type,
        "status": "processing",
        "created_at": datetime.now(timezone.utc),
    }

    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        documents = client[MONGODB_DB]["documents"]
        return documents.insert_one(record).inserted_id

def finish_document_processing(
    owner_id: ObjectId,
    document_id: ObjectId,
    status: str,
) -> bool:
    """Finish processing a document owned by the given user."""
    if status not in {"ready", "failed"}:
        raise ValueError("Status must be 'ready' or 'failed'.")

    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        documents = client[MONGODB_DB]["documents"]
        result = documents.update_one(
            {"_id": document_id, "owner_id": owner_id, "status": "processing"},
            {"$set": {"status": status}},
        )
        return result.modified_count == 1
    
def get_processing_document(
    owner_id: ObjectId,
    document_id: ObjectId,
) -> dict | None:
    """Find a processing document owned by the given user."""
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        documents = client[MONGODB_DB]["documents"]
        return documents.find_one(
            {"_id": document_id, "owner_id": owner_id, "status": "processing"},
            {"file_key": 1, "file_type": 1, "status": 1},
        )

def list_user_documents(owner_id: ObjectId) -> list[dict]:
    """Return all document records owned by the given user, newest first."""
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        documents = client[MONGODB_DB]["documents"]
        cursor = documents.find(
            {"owner_id": owner_id},
            {"display_name": 1, "file_type": 1, "status": 1, "created_at": 1},
        ).sort("created_at", -1)
        return list(cursor)