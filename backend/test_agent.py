import asyncio
import json
import httpx

from agent import GenieAgent

BASE_URL = "http://127.0.0.1:8000"


async def main():

    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Hyderabad",
                "budget": 500,
                "address": "Hyderabad"
            }
        )

        response.raise_for_status()

        token = response.json()["token"]

    agent = GenieAgent(token)

    try:

        await agent.initialize()

        print("=" * 60)
        print("TWIGGY GENIE AI AGENT")
        print("=" * 60)

        print("Agent initialized successfully!")
        print("Model connected")
        print("MCP tools connected")
        print("Type exit to stop.\n")

        while True:

            text = input("\nYou: ").strip()

            if text.lower() == "exit":
                break

            if not text:
                continue

            try:

                result = await agent.chat(text)

                print("\nGenie:")
                print(result["reply"])

                print("\nTool Trace:")

                print(json.dumps(
                    result["tool_trace"],
                    indent=2
                ))

                print(
                    "\nTool calls:",
                    result["tool_calls"]
                )

                print(
                    "Latency:",
                    result["latency_ms"],
                    "ms"
                )

            except Exception as error:

                print("Error:", error)

                print(
                    "Restart the test session "
                    "before continuing."
                )

                break

    finally:

        await agent.close()


if __name__ == "__main__":

    asyncio.run(main())