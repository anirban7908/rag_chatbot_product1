import time
from functools import lru_cache

from google import genai
from google.genai import types

from rag_chatbot.config import GEMINI_API_KEY, GEMINI_EMBEDDING_MODEL

BATCH_SIZE = 80
BATCH_PAUSE_SECONDS = 65.0
EMBEDDING_DIMENSIONS = 768


@lru_cache(maxsize=1)
def get_genai_client() -> genai.Client:
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set in .env.")
    return genai.Client(api_key=GEMINI_API_KEY)


def encode_texts(
    texts: list[str],
    batch_size: int = BATCH_SIZE,
) -> list[list[float]]:
    """Return one embedding per input text."""
    if not texts:
        return []

    client = get_genai_client()
    vectors: list[list[float]] = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        response = client.models.embed_content(
            model=GEMINI_EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(
                output_dimensionality=EMBEDDING_DIMENSIONS,
            ),
        )
        vectors.extend(item.values for item in response.embeddings)

        # Pause only when a document needs multiple batches (avoids 429 RPM limits)
        if start + batch_size < len(texts):
            time.sleep(BATCH_PAUSE_SECONDS)

    return vectors


def check_embedding() -> tuple[int, ...]:
    vectors = encode_texts(
        ["How do I book a service?", "How do I look for a service?"]
    )
    return (len(vectors), len(vectors[0]))