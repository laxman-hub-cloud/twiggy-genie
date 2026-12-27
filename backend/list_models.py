import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parent / ".env")

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL")
)

models = client.models.list()

print("Available models:")
print("=" * 50)

for model in models.data:
    print(model.id)