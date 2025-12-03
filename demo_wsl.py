"""Demo script to verify MCP tools in WSL."""

import asyncio
import json
import os
from pathlib import Path

from umcp.core.models import AuthContext, AuthType, ToolRequest
from umcp.handlers.tools import ToolsHandler
from umcp.security.audit import AuditLogger
from umcp.security.authorization import AuthorizationManager
from umcp.security.whitelist import WhitelistManager
from umcp.services.filesystem import FilesystemService
from umcp.services.git import GitService
from umcp.services.network import NetworkService
from umcp.services.package import PackageService
from umcp.services.process import ProcessService
from umcp.services.service import ServiceManager
from umcp.services.system import SystemService
from umcp.utils.executor import CommandExecutor
from umcp.utils.logger import setup_logging

# Setup logging
setup_logging(level="INFO")


async def main():
    print("\n=== Starting UMCP Demo in WSL ===\n")

    # 1. Initialize Components
    print("1. Initializing components...")
    executor = CommandExecutor()
    
    # Use the whitelist config from the project
    config_path = Path("config/whitelist.yaml")
    if not config_path.exists():
        print(f"Error: Config not found at {config_path}")
        return

    whitelist_manager = WhitelistManager(config_path)
    
    # Initialize services
    fs_service = FilesystemService(executor, whitelist_manager)
    process_service = ProcessService(executor)
    system_service = SystemService(executor)
    network_service = NetworkService(executor)
    package_service = PackageService(executor, whitelist_manager)
    git_service = GitService(executor, whitelist_manager)
    service_manager = ServiceManager(executor, whitelist_manager)
    
    # Initialize security
    authz_manager = AuthorizationManager()
    audit_logger = AuditLogger()
    
    # Initialize tools handler
    tools_handler = ToolsHandler(
        filesystem_service=fs_service,
        process_service=process_service,
        system_service=system_service,
        network_service=network_service,
        package_service=package_service,
        git_service=git_service,
        service_manager=service_manager,
        authorization_manager=authz_manager,
        audit_logger=audit_logger,
    )
    
    print("Components initialized successfully.")

    # 2. Create Admin Context
    print("\n2. Creating admin context...")
    admin_context = AuthContext(
        user="admin",
        roles=["admin"],
        permissions=[],
        auth_type=AuthType.API_KEY,
    )
    print(f"Context created for user: {admin_context.user}")

    # 3. Execute Tools
    print("\n3. Executing tools...")

    # Test 1: System Info
    print("\n--- Test 1: get_system_info ---")
    request = ToolRequest(tool_name="get_system_info", parameters={})
    response = await tools_handler.execute_tool(request, admin_context)
    if response.success:
        print("Success!")
        print(f"Platform: {response.result['platform']['system']} {response.result['platform']['release']}")
        print(f"CPU: {response.result['cpu']['physical_cores']} cores")
    else:
        print(f"Failed: {response.error}")

    # Test 2: Disk Usage
    print("\n--- Test 2: get_disk_usage ---")
    request = ToolRequest(tool_name="get_disk_usage", parameters={"human_readable": True})
    response = await tools_handler.execute_tool(request, admin_context)
    if response.success:
        print("Success!")
        for fs in response.result['filesystems'][:2]:  # Show first 2
            print(f"Filesystem: {fs['filesystem']}, Size: {fs['size']}, Used: {fs['used']}")
    else:
        print(f"Failed: {response.error}")

    # Test 3: List Processes
    print("\n--- Test 3: list_processes ---")
    request = ToolRequest(tool_name="list_processes", parameters={"sort_by": "cpu"})
    response = await tools_handler.execute_tool(request, admin_context)
    if response.success:
        print("Success!")
        print(f"Total processes: {response.result['process_count']}")
        print("Top 3 CPU consumers:")
        for proc in response.result['processes'][:3]:
            print(f"  PID: {proc['pid']}, Name: {proc['name']}, CPU: {proc['cpu_percent']}%")
    else:
        print(f"Failed: {response.error}")

    # Test 4: Network Stats
    print("\n--- Test 4: get_network_stats ---")
    request = ToolRequest(tool_name="get_network_stats", parameters={})
    response = await tools_handler.execute_tool(request, admin_context)
    if response.success:
        print("Success!")
        print(f"Active connections: {response.result['connections']['total']}")
    else:
        print(f"Failed: {response.error}")

    print("\n=== Demo Complete ===")

if __name__ == "__main__":
    asyncio.run(main())
