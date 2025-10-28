"""MCP Server plugin to launch Windows applications."""

__version__ = "0.1.0"

from .server import open_in_edge, open_with_default_app

__all__ = ["open_in_edge", "open_with_default_app"]
