from groq import Groq
from rag_chatbot.config import GROQ_MODEL

def check_groq() -> str | None:
    with Groq() as client:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "user", "content": "Reply with only the word OK."},
            ],
        )
    return response.choices[0].message.content

