"""Smoke the real Meko endpoint: initialize, list tools, one search per pack."""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.meko_client import MekoClient, MekoError, load_api_key  # noqa: E402


def packs_from_env() -> dict[str, str]:
    packs = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("MEKO_DATAPACK_"):
            key, value = line.split("=", 1)
            packs[key.split("_", 2)[2].lower()] = value.strip()
    return packs


def main() -> int:
    key = load_api_key()
    if not key:
        print("no MEKO_API_KEY in .env")
        return 2
    packs = packs_from_env()
    client = MekoClient(key)
    try:
        client.initialize()
        client.notify_initialized()
        tools = client.list_tools()
        names = [tool.get("name") for tool in tools.get("tools", [])]
        print("tools", len(names), names[:8])
        created = client.call_tool("conversation_create", {"agent_id": "demo", "title": "smoke"})
        conversation_id = json.loads(created["content"][0]["text"])["id"]
        for pack, datapack in packs.items():
            result = client.call_tool("knowledgebase_search", {
                "query": "INR 3.4 high",
                "conversation_id": conversation_id,
                "datapack_id": datapack,
            })
            content = result.get("content", [])
            print(f"{pack}: ok items={len(content)} preview={str(content[:1])[:160]}")
        return 0
    except MekoError as exc:
        print("MEKO ERROR", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())