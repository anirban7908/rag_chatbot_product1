from pathlib import Path
from pypdf import PdfReader

def extract_txt_blocks(file_path: Path) -> list[tuple[int | None, str]]:
    """Read a TXT file and return one text block without a page number."""
    text = file_path.read_text(encoding="utf-8-sig").strip()

    if not text:
        raise ValueError("The TXT file contains no readable text.")

    return [(None, text)]


def extract_pdf_blocks(file_path: Path) -> list[tuple[int, str]]:
    """Return one text block per PDF page that contains readable text."""
    blocks = []

    with file_path.open("rb") as source:
        reader = PdfReader(source)

        for page_number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                blocks.append((page_number, text))

    if not blocks:
        raise ValueError("The PDF contains no readable text.")

    return blocks

def extract_document_blocks(
    file_path: Path,
    file_type: str,
) -> list[tuple[int | None, str]]:
    """Read a stored document using its recorded file type."""
    if file_type == "txt":
        return extract_txt_blocks(file_path)

    if file_type == "pdf":
        return extract_pdf_blocks(file_path)

    raise ValueError("Unsupported document type. Choose a PDF or TXT file.")