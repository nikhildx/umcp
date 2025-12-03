"""Ubuntu OS MCP Server - Secure system administration via Model Context Protocol."""

__version__ = "0.1.0"
__author__ = "UMCP Team"
__license__ = "MIT"

from umcp.core.config import Settings
from umcp.core.models import ToolRequest, ToolResponse

__all__ = ["Settings", "ToolRequest", "ToolResponse", "__version__"]
