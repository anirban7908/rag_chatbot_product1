from pathlib import Path


def validate_upload(filename: str, content: bytes) -> str:
    """Return the file extension or raise ValueError for an invalid upload."""
    extension = Path(filename).suffix.lower()

    if extension not in {".pdf", ".txt"}:
        raise ValueError("Choose a PDF or TXT file.")

    if not content:
        raise ValueError("The uploaded file is empty.")

    return extension