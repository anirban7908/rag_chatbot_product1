
from dataclasses import dataclass

@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    page_number: int | None
    text: str


def build_chunks(
    blocks: list[tuple[int | None, str]],
    max_words: int = 120,
    overlap_words: int = 20,
) -> list[TextChunk]:
    """Split each text block and preserve its source page number."""
    chunks: list[TextChunk] = []

    for page_number, text in blocks:
        for passage in split_text(text, max_words, overlap_words):
            chunks.append(TextChunk(len(chunks), page_number, passage))

    return chunks

def split_text(
    text: str,
    max_words: int = 120,
    overlap_words: int = 20,
) -> list[str]:
    """Split text into word-based chunks with a shared overlap."""
    if not 0 <= overlap_words < max_words:
        raise ValueError("Overlap must be at least zero and smaller than the chunk size.")

    words = text.split()
    chunks = []
    step = max_words - overlap_words

    for start in range(0, len(words), step):
        end = start + max_words
        chunks.append(" ".join(words[start:end]))

        if end >= len(words):
            break

    return chunks