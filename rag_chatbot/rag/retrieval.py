from bson import ObjectId

from rag_chatbot.rag.embeddings import encode_texts
from rag_chatbot.storage.chats import get_user_chat, list_chat_document_ids
from rag_chatbot.storage.documents import list_user_documents
from rag_chatbot.storage.vector_store import get_document_collection


def get_ready_chat_documents(
    owner_id: ObjectId,
    chat_id: ObjectId,
) -> dict[str, dict]:
    """Return a map of {document_id_str: doc_record} for ready docs attached to this chat."""
    if get_user_chat(owner_id, chat_id) is None:
        raise ValueError("Chat not found for this user.")

    attached_ids = set(list_chat_document_ids(owner_id, chat_id))
    if not attached_ids:
        return {}

    ready_docs = {}
    for doc in list_user_documents(owner_id):
        if doc["_id"] in attached_ids and doc["status"] == "ready":
            ready_docs[str(doc["_id"])] = doc
    return ready_docs


def retrieve_chat_passages(
    *,
    owner_id: ObjectId,
    chat_id: ObjectId,
    query: str,
    top_k: int = 5,
) -> list[dict]:
    """Embed the query and search Chroma strictly within this chat's ready documents."""
    ready_docs = get_ready_chat_documents(owner_id, chat_id)
    if not ready_docs:
        return []

    allowed_document_ids = list(ready_docs.keys())
    query_embedding = encode_texts([query])[0]

    results = get_document_collection().query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={
            "$and": [
                {"owner_id": {"$eq": str(owner_id)}},
                {"document_id": {"$in": allowed_document_ids}},
            ]
        },
        include=["documents", "metadatas", "distances"],
    )

    documents = (results.get("documents") or [[]])[0]
    metadatas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]

    passages = []
    for idx, (text, meta, distance) in enumerate(
        zip(documents, metadatas, distances), start=1
    ):
        doc_id_str = meta["document_id"]
        doc_record = ready_docs.get(doc_id_str)
        if not doc_record:
            continue

        passages.append(
            {
                "ref_id": f"S{idx}",
                "document_id": doc_id_str,
                "display_name": doc_record["display_name"],
                "page_number": meta.get("page_number"),
                "text": text,
                "distance": distance,
            }
        )

    return passages