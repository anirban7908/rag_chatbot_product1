from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    page_number: int | None
    text: str


def build_chunks(
    blocks: list[tuple[int | None, str]],
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> list[TextChunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    chunks: list[TextChunk] = []
    for page_number, text in blocks:
        for passage in splitter.split_text(text):
            cleaned = passage.strip()
            if cleaned:
                chunks.append(TextChunk(len(chunks), page_number, cleaned))
    return chunks