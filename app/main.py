"""Compatibility entry point for the design's app/main.py."""

from __future__ import annotations

from .server import make_handler, serve

__all__ = ["make_handler", "serve"]

if __name__ == "__main__":
    serve().serve_forever()