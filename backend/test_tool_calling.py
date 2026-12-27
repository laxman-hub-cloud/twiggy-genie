import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parent / ".env")

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL")
)

tools = [
    {
        "type": "function",
        "function": {
            "name": "search_restaurants",
            "description": "Search restaurants and food by user preferences",
            "parameters": {
                "type": "object",
                "properties": {
                    "dish_name": {
                        "type": "string"
                    },
                    "max_price": {
                        "type": "number"
                    },
                    "veg_only": {
                        "type": "boolean"
                    }
                },
                "required": [
                    "dish_name",
                    "max_price",
                    "veg_only"
                ]
            }
        }
    }
]

response = client.chat.completions.create(
    model=os.getenv("LLM_MODEL"),
    messages=[
        {
            "role": "system",
            "content": "You are Twiggy Genie. Use tools to search food."
        },
        {
            "role": "user",
            "content": "Find vegetarian biryani under 300 rupees"
        }
    ],
    tools=tools,
    tool_choice="auto",
    temperature=0.1
)

message = response.choices[0].message

if message.tool_calls:

    print("TOOL CALLING SUCCESSFUL!")

    for tool in message.tool_calls:
        print("Tool:", tool.function.name)
        print("Arguments:", tool.function.arguments)

else:
    print("No tool selected")
    print(message.content)