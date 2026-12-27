"""Configuration and role-to-pack resolution.

The runner is the only holder of the Meko key. Role and the ordered pack list are fixed
here at construction; callers cannot choose a pack.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ROLE_PACKS = {
    "summarizer": ("clinical",),
    "reconciliation": ("clinical", "pharmacy"),
    "billing": ("billing",),
}
JOURNEYS = {"summarize": "summarizer", "reconcile": "reconciliation", "billing": "billing"}


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    api_key: str
    packs: dict[str, str]

    def packs_for(self, role: str) -> tuple[str, ...]:
        try:
            return ROLE_PACKS[role]
        except KeyError:
            raise ConfigError(f"unknown role: {role}") from None

    def packs_for_journey(self, journey: str) -> tuple[str, ...]:
        try:
            return ROLE_PACKS[JOURNEYS[journey]]
        except KeyError:
            raise ConfigError(f"unknown journey: {journey}") from None


def load_config(env: dict[str, str] | None = None) -> Config:
    if env is None:
        env = dict(os.environ)
        dotenv = ROOT / ".env"
        if dotenv.exists():
            for line in dotenv.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                env.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    else:
        env = dict(env)
    key = env.get("MEKO_API_KEY", "").strip()
    if not key:
        raise ConfigError("MEKO_API_KEY is not set")
    packs = {}
    for name in ("CLINICAL", "PHARMACY", "BILLING"):
        value = env.get(f"MEKO_DATAPACK_{name}", "").strip()
        if not value:
            raise ConfigError(f"MEKO_DATAPACK_{name} is not set")
        packs[name.lower()] = value
    return Config(api_key=key, packs=packs)