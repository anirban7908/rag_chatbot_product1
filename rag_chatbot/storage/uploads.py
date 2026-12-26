from bson import ObjectId
from pathlib import Path

from rag_chatbot.rag.upload_validation import validate_upload

UPLOADS_DIR = Path(__file__).resolve().parents[2] / "data" / "uploads"

def build_upload_key(owner_id: ObjectId,document_id: ObjectId,extension: str,) -> str:
    """Return the file's location relative to data/uploads/."""
    return f"{owner_id}/{document_id}{extension}"


def save_original_upload(
    owner_id: ObjectId,
    document_id: ObjectId,
    filename: str,
    content: bytes,
) -> str:
    """Save the original file and return its relative storage key."""
    extension = validate_upload(filename, content)
    file_key = build_upload_key(owner_id, document_id, extension)

    file_path = UPLOADS_DIR / file_key
    file_path.parent.mkdir(parents=True, exist_ok=True)

    output = file_path.open("xb")
    try:
        with output:
            output.write(content)
    except OSError:
        file_path.unlink(missing_ok=True)
        raise

    return file_key