from pathlib import Path

import chromadb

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