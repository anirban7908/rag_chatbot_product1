from bson import ObjectId

from rag_chatbot.rag.upload_validation import validate_upload
from rag_chatbot.storage.documents import (
    create_document_record,
    finish_document_processing,
)
from rag_chatbot.storage.uploads import build_upload_key, save_original_upload
from rag_chatbot.rag.chunking import build_chunks
from rag_chatbot.rag.embeddings import encode_texts
from rag_chatbot.rag.extraction import extract_document_blocks
from rag_chatbot.storage.documents import get_processing_document
from rag_chatbot.storage.uploads import UPLOADS_DIR
from rag_chatbot.storage.vector_store import store_document_chunks

def register_upload(
    owner_id: ObjectId,
    display_name: str,
    filename: str,
    content: bytes,
) -> ObjectId:
    """Create a document record and save its original file."""
    extension = validate_upload(filename, content)
    document_id = ObjectId()
    file_key = build_upload_key(owner_id, document_id, extension)

    create_document_record(
        document_id=document_id,
        owner_id=owner_id,
        display_name=display_name,
        file_key=file_key,
        file_type=extension.removeprefix("."),
    )

    try:
        save_original_upload(owner_id, document_id, filename, content)
    except OSError:
        finish_document_processing(owner_id, document_id, "failed")
        raise

    return document_id

def index_registered_document(
    owner_id: ObjectId,
    document_id: ObjectId,
) -> int:
    """Index a saved upload and return the number of chunks stored."""
    record = get_processing_document(owner_id, document_id)
    if record is None:
        raise ValueError("No processing document was found for this user.")

    try:
        file_path = UPLOADS_DIR / record["file_key"]
        blocks = extract_document_blocks(file_path, record["file_type"])
        chunks = build_chunks(blocks)
        embeddings = encode_texts([chunk.text for chunk in chunks])

        store_document_chunks(owner_id, document_id, chunks, embeddings)
    except Exception:
        finish_document_processing(owner_id, document_id, "failed")
        raise

    if not finish_document_processing(owner_id, document_id, "ready"):
        raise RuntimeError("The document status could not be changed to ready.")

    return len(chunks)