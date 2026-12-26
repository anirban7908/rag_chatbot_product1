from sentence_transformers import SentenceTransformer

def check_embedding() -> tuple[int, ...]:
    model = SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu",
    )
    embedding = model.encode(["How do I book a service?","How do I look for a service?"])
    return embedding.shape