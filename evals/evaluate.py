import json
import asyncio
import argparse
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]

BASE_URL = "http://127.0.0.1:8000"

DATASET = ROOT / "dataset" / "intents.json"

RESULTS = ROOT / "evals" / "results.json"


async def run_case(client, case):

    profile = {
        "budget": 500,
        **case["profile"]
    }

    profile["address"] = profile["city"]

    result = {
        "id": case["id"],
        "profile": profile,
        "text": case["text"],
        "expect": case["expect"]
    }

    token = None
    start = time.perf_counter()

    try:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json=profile
        )

        response.raise_for_status()

        token = response.json()["token"]

        headers = {
            "Authorization": f"Bearer {token}"
        }

        response = await client.post(
            f"{BASE_URL}/api/chat",
            headers=headers,
            json={
                "message": case["text"]
            }
        )

        response.raise_for_status()

        data = response.json()

        result.update({
            "executed": True,
            "reply": data["reply"],
            "tool_trace": data.get("tool_trace", []),
            "tool_calls": data.get("tool_calls", 0),
            "latency_ms": data.get("latency_ms"),
            "usage": data.get("usage"),
            "validation": "pending"
        })

    except Exception as error:

        result.update({
            "executed": False,
            "error": str(error),
            "validation": "error"
        })

    finally:

        result["end_to_end_ms"] = round(
            (time.perf_counter() - start) * 1000,
            2
        )

        if token:

            try:

                await client.post(
                    f"{BASE_URL}/api/chat/reset",
                    headers={
                        "Authorization": f"Bearer {token}"
                    }
                )

            except Exception:
                pass

    return result


async def main(limit):

    with open(DATASET, encoding="utf-8") as f:
        intents = json.load(f)

    intents = intents[:limit]

    results = []

    print("=" * 60)
    print("TWIGGY GENIE AUTOMATED EVALUATION")
    print("=" * 60)

    print("Total cases:", len(intents))

    async with httpx.AsyncClient(timeout=180) as client:

        for case in intents:

            print(f"\nTest Case {case['id']}")
            print("Request:", case["text"])

            result = await run_case(client, case)

            results.append(result)

            if result["executed"]:

                print("Execution: SUCCESS")
                print("Reply:", result["reply"])
                print("Tool calls:", result["tool_calls"])
                print("Latency:", result["latency_ms"], "ms")
                print("Usage:", result["usage"])

            else:

                print("Execution: FAILED")
                print("Error:", result["error"])

            with open(RESULTS, "w", encoding="utf-8") as f:

                json.dump(
                    results,
                    f,
                    indent=2,
                    ensure_ascii=False
                )

            await asyncio.sleep(2)

    completed = sum(
        r["executed"] for r in results
    )

    print("\n" + "=" * 60)
    print("EVALUATION EXECUTION SUMMARY")
    print("=" * 60)

    print("Total cases:", len(results))
    print("Executed successfully:", completed)
    print("Execution errors:", len(results) - completed)
    print("Results saved:", RESULTS)
    print("Task validation: Pending")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=40
    )

    args = parser.parse_args()

    asyncio.run(main(args.limit))