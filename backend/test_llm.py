import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

env_path = Path(__file__).resolve().parent / ".env"

load_dotenv(env_path)

api_key = os.getenv("GROQ_API_KEY")
base_url = os.getenv("LLM_BASE_URL")
model = os.getenv("LLM_MODEL")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing in .env")

print("API key loaded successfully!")

client = OpenAI(
    api_key=api_key,
    base_url=base_url
)

response = client.chat.completions.create(
    model=model,
    messages=[
        {
            "role": "system",
            "content": "You are Twiggy Genie, a food ordering assistant."
        },
        {
            "role": "user",
            "content": "Introduce yourself in one sentence."
        }
    ],
    temperature=0.2,
    max_tokens=100
)

print("LLM connected successfully!")
print("Model:", model)
print("Response:", response.choices[0].message.content)