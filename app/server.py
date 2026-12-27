"""Stdlib HTTP server for the demo (no third-party web framework required)."""

from __future__ import annotations

import json
import os
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .agents import FakeClient, Runner
from .config import JOURNEYS, Config, ConfigError, load_config
from .meko_client import MekoClient, load_api_key
from .explain import render_file

ROOT = Path(__file__).resolve().parent.parent
RECORDS = ROOT / "records"


def make_handler(config: Config, client) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _json(self, code: int, payload: dict, headers: dict | None = None) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/healthz":
                self._json(200, {"status": "ok"})
                return
            if self.path.startswith("/runs/") and self.path.endswith("/explain"):
                run_id = self.path.split("/")[2]
                path = RECORDS / f"{run_id}.jsonl"
                if not path.exists():
                    self._json(404, {"error": "unknown run"})
                    return
                self._json(200, {"explanation": render_file(path)})
                return
            self._json(404, {"error": "not found"})

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/demo/run":
                patient = body.get("patient_id")
                journey = body.get("journey")
                if not patient or not journey:
                    self._json(400, {"error": "patient_id and journey are required"})
                    return
                if journey not in JOURNEYS and journey not in JOURNEYS.values():
                    self._json(400, {"error": "unknown journey"})
                    return
                role = JOURNEYS.get(journey, journey)
                run_id = f"demo-{patient}-{journey}-{uuid.uuid4().hex[:8]}"
                RECORDS.mkdir(exist_ok=True)
                runner = Runner(config, client, str(RECORDS / f"{run_id}.jsonl"))
                runner.start(run_id)
                if role == "summarizer":
                    runner.summarize(patient)
                elif role == "reconciliation":
                    runner.reconcile(patient)
                else:
                    runner.billing_lookup(patient)
                    runner.billing_request_clinical(patient, "clinical")
                last = runner.records[-1]
                exit_code = 10 if last["status"] == "denied" else 0
                self._json(200, {"run_id": run_id, "last_status": last["status"],
                                "records_path": str(RECORDS / f"{run_id}.jsonl")},
                           {"X-Exit-Code": str(exit_code)})
                return
            self._json(404, {"error": "not found"})

    return Handler


def serve(config: Config | None = None, client=None, host: str = "127.0.0.1", port: int = 8000):
    config = config or load_config()
    if client is None:
        if os.environ.get("MEKO_USE_FAKE") == "1":
            client = FakeClient(set(config.packs))
        elif not load_api_key():
            raise ConfigError("MEKO_API_KEY not set; use MEKO_USE_FAKE=1 for offline")
        else:
            client = MekoClient(load_api_key(), packs=config.packs)
    return ThreadingHTTPServer((host, port), make_handler(config, client))


if __name__ == "__main__":
    serve().serve_forever()