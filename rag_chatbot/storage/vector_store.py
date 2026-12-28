from pathlib import Path
from bson import ObjectId
import chromadb
from rag_chatbot.rag.chunking import TextChunk

def check_chroma():
    return get_chroma_client().heartbeat()

def get_chroma_client():
    project_root = Path(__file__).resolve().parents[2]
    chroma_path = project_root / "data" / "chroma"

    client = chromadb.PersistentClient(path=str(chroma_path))
    return client

def write_chroma_test_record():
    client = get_chroma_client() 
    collection =  client.get_or_create_collection(
        name="setup_check",
        embedding_function=None,
    )
    collection.upsert(
        ids=["sample-1"],
        documents=["Chroma persistence test"],
        embeddings=[[0.1, 0.2, 0.3]],
    )

    return collection.count()

def read_chroma_test_record():
    client = get_chroma_client() 
    
    collection =  client.get_collection(
            name="setup_check",
            embedding_function=None,
        )

    documents = collection.get(ids=["sample-1"], include=["documents"])
    return documents["documents"]

def get_document_collection():
    return get_chroma_client().get_or_create_collection(
        name="document_chunks_gemini",
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}},
    )


def store_document_chunks(
    owner_id: ObjectId,
    document_id: ObjectId,
    chunks: list[TextChunk],
    embeddings: list[list[float]],
) -> None:
    if not chunks or len(chunks) != len(embeddings):
        raise ValueError("Provide at least one chunk and one embedding per chunk.")

    metadata = []
    for chunk in chunks:
        source = {
            "owner_id": str(owner_id),
            "document_id": str(document_id),
            "chunk_index": chunk.chunk_index,
        }
        if chunk.page_number is not None:
            source["page_number"] = chunk.page_number
        metadata.append(source)

    get_document_collection().upsert(
        ids=[f"{document_id}:{chunk.chunk_index}" for chunk in chunks],
        documents=[chunk.text for chunk in chunks],
        embeddings=embeddings,
        metadatas=metadata,
    )