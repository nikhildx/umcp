"""Tool registry for MCP tools."""

from typing import Any, Callable, Optional

from umcp.core.models import ToolMetadata
from umcp.utils.errors import ValidationError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class ToolRegistry:
    """Registry for MCP tools."""

    def __init__(self) -> None:
        """Initialize tool registry."""
        self.tools: dict[str, dict[str, Any]] = {}

    def register(
        self,
        name: str,
        handler: Callable,
        description: str,
        parameters_schema: dict[str, Any],
        required_permissions: Optional[list[str]] = None,
        timeout: int = 30,
    ) -> None:
        """Register a tool.

        Args:
            name: Tool name
            handler: Async function to handle tool execution
            description: Tool description
            parameters_schema: JSON schema for parameters
            required_permissions: Required permissions
            timeout: Execution timeout in seconds
        """
        metadata = ToolMetadata(
            name=name,
            description=description,
            parameters=parameters_schema,
            required_permissions=required_permissions or [],
            timeout=timeout,
        )

        self.tools[name] = {
            "metadata": metadata,
            "handler": handler,
        }

        logger.info(f"Registered tool: {name}")

    def get_tool(self, name: str) -> Optional[dict[str, Any]]:
        """Get tool by name.

        Args:
            name: Tool name

        Returns:
            Tool dict with metadata and handler, or None
        """
        return self.tools.get(name)

    def get_metadata(self, name: str) -> Optional[ToolMetadata]:
        """Get tool metadata.

        Args:
            name: Tool name

        Returns:
            Tool metadata or None
        """
        tool = self.tools.get(name)
        return tool["metadata"] if tool else None

    def list_tools(self) -> list[ToolMetadata]:
        """List all registered tools.

        Returns:
            List of tool metadata
        """
        return [tool["metadata"] for tool in self.tools.values()]

    def validate_parameters(
        self,
        tool_name: str,
        parameters: dict[str, Any],
    ) -> bool:
        """Validate tool parameters against schema.

        Args:
            tool_name: Tool name
            parameters: Parameters to validate

        Returns:
            True if valid

        Raises:
            ValidationError: If parameters are invalid
        """
        tool = self.get_tool(tool_name)
        if not tool:
            raise ValidationError(f"Tool not found: {tool_name}")

        # Basic validation - check required fields
        schema = tool["metadata"].parameters
        required = schema.get("required", [])

        for field in required:
            if field not in parameters:
                raise ValidationError(
                    f"Missing required parameter: {field}",
                    field=field,
                )

        return True
