from datetime import datetime, timezone
from pymongo import MongoClient, ReturnDocument
from rag_chatbot.config import MONGODB_DB, MONGODB_URI

def ping_mongodb():
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        return client.admin.command("ping")

def ensure_user_identity_index() -> str:
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        users = client[MONGODB_DB]["users"]
        return users.create_index(
            [("oidc_issuer", 1), ("oidc_subject", 1)],
            unique=True,
            name="unique_oidc_identity",
        )

def get_or_create_user(issuer: str, subject: str):
    with MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000) as client:
        users = client[MONGODB_DB]["users"]
        user = users.find_one_and_update(
            {"oidc_issuer": issuer, "oidc_subject": subject},
            {"$setOnInsert": {"created_at": datetime.now(timezone.utc)}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return user["_id"]