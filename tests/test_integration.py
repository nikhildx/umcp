"""Integration tests for MCP server."""

import pytest

from umcp.core.models import AuthContext, AuthType, ToolRequest
from umcp.core.server import MCPServer
from umcp.core.config import Settings


@pytest.fixture
def test_config():
    """Create test configuration."""
    config = Settings()
    config.security.auth_type = AuthType.NONE
    config.transport.http_enabled = False
    config.transport.stdio_enabled = True
    return config


@pytest.fixture
def server(test_config):
    """Create test server."""
    return MCPServer(test_config)


@pytest.mark.asyncio
async def test_server_initialization(server):
    """Test server initializes correctly."""
    assert server.tools_handler is not None
    assert server.resources_handler is not None
    assert server.prompts_handler is not None
    assert len(server.tools_handler.registry.tools) == 23


@pytest.mark.asyncio
async def test_tool_execution(server):
    """Test tool execution through server."""
    # Create admin context
    admin_context = AuthContext(
        user="admin",
        roles=["admin"],
        permissions=[],
        auth_type=AuthType.NONE,
    )

    # Execute get_system_info
    request = ToolRequest(tool_name="get_system_info", parameters={})
    response = await server.tools_handler.execute_tool(request, admin_context)

    assert response.success is True
    assert "platform" in response.result
    assert "cpu" in response.result


@pytest.mark.asyncio
async def test_disk_usage_tool(server):
    """Test disk usage tool."""
    admin_context = AuthContext(
        user="admin",
        roles=["admin"],
        permissions=[],
        auth_type=AuthType.NONE,
    )

    request = ToolRequest(
        tool_name="get_disk_usage",
        parameters={"human_readable": True}
    )
    response = await server.tools_handler.execute_tool(request, admin_context)

    assert response.success is True
    assert "filesystems" in response.result
    assert len(response.result["filesystems"]) > 0


@pytest.mark.asyncio
async def test_list_processes_tool(server):
    """Test list processes tool."""
    admin_context = AuthContext(
        user="admin",
        roles=["admin"],
        permissions=[],
        auth_type=AuthType.NONE,
    )

    request = ToolRequest(
        tool_name="list_processes",
        parameters={"sort_by": "cpu"}
    )
    response = await server.tools_handler.execute_tool(request, admin_context)

    assert response.success is True
    assert "process_count" in response.result
    assert response.result["process_count"] > 0


@pytest.mark.asyncio
async def test_authorization(server):
    """Test authorization with reader role."""
    # Create reader context
    reader_context = AuthContext(
        user="reader",
        roles=["reader"],
        permissions=[],
        auth_type=AuthType.NONE,
    )

    # Reader should be able to read system info
    request = ToolRequest(tool_name="get_system_info", parameters={})
    response = await server.tools_handler.execute_tool(request, reader_context)
    assert response.success is True

    # Reader should NOT be able to control systemctl
    request = ToolRequest(
        tool_name="systemctl_control",
        parameters={"service_name": "nginx", "action": "start"}
    )
    response = await server.tools_handler.execute_tool(request, reader_context)
    assert response.success is False
    assert "insufficient permissions" in response.error.lower()
