"""MCP handlers package initialization."""

from umcp.handlers.tools import ToolsHandler
from umcp.handlers.resources import ResourcesHandler
from umcp.handlers.prompts import PromptsHandler

__all__ = [
    "ToolsHandler",
    "ResourcesHandler",
    "PromptsHandler",
]
