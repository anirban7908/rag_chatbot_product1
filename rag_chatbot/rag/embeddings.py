from functools import lru_cache
from sentence_transformers import SentenceTransformer

def check_embedding() -> tuple[int, ...]:
    model = SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu",
    )
    embedding = model.encode(["How do I book a service?","How do I look for a service?"])
    return embedding.shape

@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu",
    )


def encode_texts(texts: list[str]) -> list[list[float]]:
    """Return one embedding per input text."""
    if not texts:
        return []

    model = get_embedding_model()
    max_tokens = model.max_seq_length

    token_ids = model.tokenizer(
        texts,
        add_special_tokens=True,
        truncation=False,
    )["input_ids"]

    if max_tokens is not None and any(len(ids) > max_tokens for ids in token_ids):
        raise ValueError("A chunk exceeds the embedding model's token limit.")

    return model.encode(texts).tolist()

