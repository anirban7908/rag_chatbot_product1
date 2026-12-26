import os
from dotenv import load_dotenv
load_dotenv()
GROQ_MODEL = os.getenv("GROQ_MODEL")
MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB = os.getenv("MONGODB_DB")