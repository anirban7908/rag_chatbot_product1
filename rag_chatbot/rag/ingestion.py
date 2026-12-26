from bson import ObjectId

from rag_chatbot.rag.upload_validation import validate_upload
from rag_chatbot.storage.documents import (
    create_document_record,
    finish_document_processing,
)
from rag_chatbot.storage.uploads import build_upload_key, save_original_upload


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