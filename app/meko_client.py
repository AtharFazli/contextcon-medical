"""Minimal MCP client over the streamable-HTTP endpoint (stdlib only)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://mcp.mekodata.ai/mcp"
TIMEOUT = 20


class MekoError(Exception):
    pass


def _sse_json(body: str, request_id: int | None) -> dict | None:
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        try:
            message = json.loads(line[len("data:"):].strip())
        except json.JSONDecodeError:
            continue
        if request_id is None or message.get("id") == request_id:
            return message
    return None


class MekoClient:
    def __init__(self, api_key: str, url: str = URL, timeout: int = TIMEOUT,
                 client_name: str = "hermes", packs: dict[str, str] | None = None):
        self.api_key = api_key
        self.url = url
        self.timeout = timeout
        self.client_name = client_name
        self.packs = packs or {}
        self.conversation_id: str | None = None

    def _post(self, payload: dict) -> dict | None:
        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            raise MekoError(f"HTTP {exc.code}: {exc.read()[:400]!r}") from exc
        except urllib.error.URLError as exc:
            raise MekoError(str(exc.reason)) from exc

        request_id = payload.get("id")
        message = _sse_json(body, request_id)
        if message is None:
            if request_id is None:
                return None
            raise MekoError("no JSON-RPC response in stream")
        if "error" in message:
            raise MekoError(str(message["error"]))
        return message.get("result")

    def initialize(self) -> dict:
        return self._post({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": self.client_name, "version": "0.1"},
            },
        }) or {}

    def notify_initialized(self) -> None:
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call_tool(self, name: str, arguments: dict) -> dict:
        result = self._post({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        })
        return result or {}

    def list_tools(self) -> dict:
        result = self._post({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/list",
            "params": {},
        })
        return result or {}

    def _ensure_conversation(self) -> str:
        if self.conversation_id:
            return self.conversation_id
        created = self.call_tool("conversation_create", {"agent_id": "demo", "title": "demo"})
        self.conversation_id = json.loads(created["content"][0]["text"])["id"]
        return self.conversation_id

    def lookup(self, pack: str, query: str) -> dict:
        datapack = self.packs.get(pack, pack)
        try:
            result = self.call_tool("knowledgebase_search", {
                "query": query,
                "conversation_id": self._ensure_conversation(),
                "datapack_id": datapack,
            })
        except MekoError as exc:
            return {"status": "error", "error": str(exc)}
        if result.get("isError"):
            return {"status": "error", "error": "tool error"}
        data = json.loads(result["content"][0]["text"])
        return {"status": "ok", "evidence_ids": [row.get("id") for row in data.get("results", [])]}


def load_api_key(env: dict[str, str] | None = None) -> str:
    env = os.environ if env is None else env
    dotenv = Path(__file__).resolve().parent.parent / ".env"
    if not env.get("MEKO_API_KEY") and dotenv.exists():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            if line.startswith("MEKO_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"')
    return env.get("MEKO_API_KEY", "").strip()