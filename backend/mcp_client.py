
import os
import json
import httpx

from dotenv import load_dotenv

load_dotenv()

PORT = os.getenv("PORT", "8000")

MCP_URL = os.getenv(
    "MCP_URL",
    f"http://127.0.0.1:{PORT}/mcp"
)


class GenieMCPClient:

    def __init__(self, token):

        self.client = httpx.AsyncClient(
            timeout=60,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": "2025-03-26"
            }
        )

        self.request_id = 0

    async def request(self, method, params=None):

        self.request_id += 1

        payload = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method
        }

        if params is not None:
            payload["params"] = params

        response = await self.client.post(
            MCP_URL,
            json=payload
        )

        response.raise_for_status()

        session_id = response.headers.get(
            "Mcp-Session-Id"
        )

        if session_id:
            self.client.headers[
                "Mcp-Session-Id"
            ] = session_id

        data = response.json()

        if "error" in data:
            raise RuntimeError(data["error"])

        return data["result"]

    async def initialize(self):

        result = await self.request(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {
                    "name": "twiggy-genie",
                    "version": "1.0"
                }
            }
        )

        self.client.headers[
            "MCP-Protocol-Version"
        ] = result["protocolVersion"]

        response = await self.client.post(
            MCP_URL,
            json={
                "jsonrpc": "2.0",
                "method": "notifications/initialized"
            }
        )

        response.raise_for_status()

        return result

    async def list_tools(self):

        result = await self.request("tools/list")

        return result["tools"]

    async def call_tool(self, name, arguments=None):

        result = await self.request(
            "tools/call",
            {
                "name": name,
                "arguments": arguments or {}
            }
        )

        if result.get("isError"):
            raise RuntimeError(result.get("content"))

        data = result.get("structuredContent")

        if data is None:

            for item in result.get("content", []):

                if item["type"] == "text":

                    try:
                        data = json.loads(item["text"])

                    except json.JSONDecodeError:
                        data = item["text"]

                    break

        if data is None:
            data = result

        if isinstance(data, dict):

            if data.get("success") is False:

                raise RuntimeError(
                    data.get("error", "Tool failed")
                )

        return data

    async def close(self):

        await self.client.aclose()
