"""MCP Tools handler."""

import time
import uuid
from typing import Any, Optional

from umcp.core.models import AuthContext, ToolRequest, ToolResponse
from umcp.handlers.registry import ToolRegistry
from umcp.security.authorization import AuthorizationManager
from umcp.security.audit import AuditLogger
from umcp.services.filesystem import FilesystemService
from umcp.services.git import GitService
from umcp.services.network import NetworkService
from umcp.services.package import PackageService
from umcp.services.process import ProcessService
from umcp.services.service import ServiceManager
from umcp.services.system import SystemService
from umcp.utils.errors import AuthorizationError, ExecutionError, ValidationError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class ToolsHandler:
    """Handles MCP tool execution."""

    def __init__(
        self,
        filesystem_service: FilesystemService,
        process_service: ProcessService,
        system_service: SystemService,
        network_service: NetworkService,
        package_service: PackageService,
        git_service: GitService,
        service_manager: ServiceManager,
        authorization_manager: AuthorizationManager,
        audit_logger: AuditLogger,
    ) -> None:
        """Initialize tools handler.

        Args:
            filesystem_service: Filesystem service instance
            process_service: Process service instance
            system_service: System service instance
            network_service: Network service instance
            package_service: Package service instance
            git_service: Git service instance
            service_manager: Service manager instance
            authorization_manager: Authorization manager
            audit_logger: Audit logger
        """
        self.fs = filesystem_service
        self.process = process_service
        self.system = system_service
        self.network = network_service
        self.package = package_service
        self.git = git_service
        self.service_mgr = service_manager
        self.authz = authorization_manager
        self.audit = audit_logger

        self.registry = ToolRegistry()
        self._register_all_tools()

    def _register_all_tools(self) -> None:
        """Register all MCP tools."""
        # Filesystem tools
        self.registry.register(
            name="get_disk_usage",
            handler=self._get_disk_usage,
            description="Get disk usage for all mounted filesystems",
            parameters_schema={
                "type": "object",
                "properties": {
                    "human_readable": {
                        "type": "boolean",
                        "description": "Format sizes in human-readable format",
                        "default": True,
                    }
                },
            },
        )

        self.registry.register(
            name="list_directory",
            handler=self._list_directory,
            description="List directory contents",
            parameters_schema={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path"},
                    "show_hidden": {
                        "type": "boolean",
                        "description": "Include hidden files",
                        "default": False,
                    },
                    "long_format": {
                        "type": "boolean",
                        "description": "Use long listing format",
                        "default": False,
                    },
                },
                "required": ["path"],
            },
        )

        self.registry.register(
            name="get_file_info",
            handler=self._get_file_info,
            description="Get file or directory information",
            parameters_schema={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File or directory path"}
                },
                "required": ["path"],
            },
        )

        self.registry.register(
            name="change_permissions",
            handler=self._change_permissions,
            description="Change file or directory permissions",
            parameters_schema={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File or directory path"},
                    "mode": {"type": "string", "description": "Permission mode (e.g., '755')"},
                    "recursive": {
                        "type": "boolean",
                        "description": "Apply recursively",
                        "default": False,
                    },
                },
                "required": ["path", "mode"],
            },
        )

        self.registry.register(
            name="change_ownership",
            handler=self._change_ownership,
            description="Change file or directory ownership",
            parameters_schema={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File or directory path"},
                    "owner": {"type": "string", "description": "New owner username"},
                    "group": {"type": "string", "description": "New group name (optional)"},
                    "recursive": {
                        "type": "boolean",
                        "description": "Apply recursively",
                        "default": False,
                    },
                },
                "required": ["path", "owner"],
            },
        )

        self.registry.register(
            name="cleanup_logs",
            handler=self._cleanup_logs,
            description="Clean up old log files",
            parameters_schema={
                "type": "object",
                "properties": {
                    "log_dir": {"type": "string", "description": "Log directory path"},
                    "days_old": {
                        "type": "integer",
                        "description": "Delete files older than this many days",
                        "default": 7,
                    },
                    "pattern": {
                        "type": "string",
                        "description": "File pattern to match",
                        "default": "*.log",
                    },
                    "dry_run": {
                        "type": "boolean",
                        "description": "Only list files without deleting",
                        "default": False,
                    },
                },
                "required": ["log_dir"],
            },
        )

        # Process tools
        self.registry.register(
            name="list_processes",
            handler=self._list_processes,
            description="List running processes",
            parameters_schema={
                "type": "object",
                "properties": {
                    "user": {"type": "string", "description": "Filter by username"},
                    "sort_by": {
                        "type": "string",
                        "description": "Sort by cpu, memory, or pid",
                        "default": "cpu",
                        "enum": ["cpu", "memory", "pid"],
                    },
                },
            },
        )

        self.registry.register(
            name="get_process_info",
            handler=self._get_process_info,
            description="Get detailed process information",
            parameters_schema={
                "type": "object",
                "properties": {
                    "pid": {"type": "integer", "description": "Process ID"}
                },
                "required": ["pid"],
            },
        )

        # System tools
        self.registry.register(
            name="get_memory_info",
            handler=self._get_memory_info,
            description="Get system memory information",
            parameters_schema={
                "type": "object",
                "properties": {
                    "human_readable": {
                        "type": "boolean",
                        "description": "Format sizes in human-readable format",
                        "default": True,
                    }
                },
            },
        )

        self.registry.register(
            name="get_system_info",
            handler=self._get_system_info,
            description="Get general system information",
            parameters_schema={"type": "object", "properties": {}},
        )

        self.registry.register(
            name="list_users",
            handler=self._list_users,
            description="List system users",
            parameters_schema={"type": "object", "properties": {}},
        )

        # Network tools
        self.registry.register(
            name="get_network_stats",
            handler=self._get_network_stats,
            description="Get network interface statistics",
            parameters_schema={"type": "object", "properties": {}},
        )

        self.registry.register(
            name="netstat_query",
            handler=self._netstat_query,
            description="Query network connections",
            parameters_schema={
                "type": "object",
                "properties": {
                    "listening": {
                        "type": "boolean",
                        "description": "Show only listening sockets",
                        "default": False,
                    },
                    "numeric": {
                        "type": "boolean",
                        "description": "Show numeric addresses",
                        "default": True,
                    },
                },
            },
        )

        self.registry.register(
            name="lsof_query",
            handler=self._lsof_query,
            description="Query open files and network connections",
            parameters_schema={
                "type": "object",
                "properties": {
                    "port": {"type": "integer", "description": "Filter by port number"},
                    "process": {"type": "string", "description": "Filter by process name"},
                },
            },
        )

        # Git tools
        self.registry.register(
            name="git_clone",
            handler=self._git_clone,
            description="Clone a git repository",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repository_url": {"type": "string", "description": "Git repository URL"},
                    "destination": {"type": "string", "description": "Destination directory"},
                    "branch": {"type": "string", "description": "Specific branch to clone"},
                },
                "required": ["repository_url", "destination"],
            },
        )

        self.registry.register(
            name="git_pull",
            handler=self._git_pull,
            description="Pull latest changes from git repository",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repository_path": {"type": "string", "description": "Repository path"},
                    "remote": {
                        "type": "string",
                        "description": "Remote name",
                        "default": "origin",
                    },
                    "branch": {"type": "string", "description": "Branch name"},
                },
                "required": ["repository_path"],
            },
        )

        self.registry.register(
            name="git_status",
            handler=self._git_status,
            description="Get git repository status",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repository_path": {"type": "string", "description": "Repository path"}
                },
                "required": ["repository_path"],
            },
        )

        self.registry.register(
            name="git_log",
            handler=self._git_log,
            description="Get git commit history",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repository_path": {"type": "string", "description": "Repository path"},
                    "max_count": {
                        "type": "integer",
                        "description": "Maximum commits to return",
                        "default": 10,
                    },
                },
                "required": ["repository_path"],
            },
        )

        self.registry.register(
            name="git_checkout",
            handler=self._git_checkout,
            description="Checkout a git branch",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repository_path": {"type": "string", "description": "Repository path"},
                    "branch": {"type": "string", "description": "Branch name"},
                },
                "required": ["repository_path", "branch"],
            },
        )

        # Package tools
        self.registry.register(
            name="apt_update",
            handler=self._apt_update,
            description="Update APT package lists",
            parameters_schema={"type": "object", "properties": {}},
        )

        self.registry.register(
            name="apt_install",
            handler=self._apt_install,
            description="Install APT packages",
            parameters_schema={
                "type": "object",
                "properties": {
                    "packages": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Package names to install",
                    },
                    "assume_yes": {
                        "type": "boolean",
                        "description": "Automatically answer yes",
                        "default": True,
                    },
                },
                "required": ["packages"],
            },
        )

        # Service tools
        self.registry.register(
            name="systemctl_control",
            handler=self._systemctl_control,
            description="Control a systemd service",
            parameters_schema={
                "type": "object",
                "properties": {
                    "service_name": {"type": "string", "description": "Service name"},
                    "action": {
                        "type": "string",
                        "description": "Action to perform",
                        "enum": ["start", "stop", "restart", "reload", "enable", "disable"],
                    },
                },
                "required": ["service_name", "action"],
            },
        )

        self.registry.register(
            name="systemctl_status",
            handler=self._systemctl_status,
            description="Get systemd service status",
            parameters_schema={
                "type": "object",
                "properties": {
                    "service_name": {"type": "string", "description": "Service name"}
                },
                "required": ["service_name"],
            },
        )

        logger.info(f"Registered {len(self.registry.tools)} tools")

    async def execute_tool(
        self,
        request: ToolRequest,
        auth_context: Optional[AuthContext] = None,
    ) -> ToolResponse:
        """Execute a tool.

        Args:
            request: Tool request
            auth_context: Authentication context

        Returns:
            Tool response
        """
        start_time = time.time()
        request_id = request.request_id or str(uuid.uuid4())

        try:
            # Get tool
            tool = self.registry.get_tool(request.tool_name)
            if not tool:
                raise ValidationError(f"Tool not found: {request.tool_name}")

            # Authorize
            self.authz.authorize_tool(auth_context, request.tool_name)

            # Validate parameters
            self.registry.validate_parameters(request.tool_name, request.parameters)

            # Execute tool
            result = await tool["handler"](**request.parameters)

            execution_time = int((time.time() - start_time) * 1000)

            # Audit log
            self.audit.log_tool_execution(
                request_id=request_id,
                auth_context=auth_context,
                tool_name=request.tool_name,
                parameters=request.parameters,
                result="success",
                execution_time_ms=execution_time,
            )

            return ToolResponse(
                success=True,
                result=result,
                request_id=request_id,
                execution_time_ms=execution_time,
            )

        except (ValidationError, AuthorizationError, ExecutionError) as e:
            execution_time = int((time.time() - start_time) * 1000)

            # Audit log
            self.audit.log_tool_execution(
                request_id=request_id,
                auth_context=auth_context,
                tool_name=request.tool_name,
                parameters=request.parameters,
                result="failure",
                error=str(e),
                execution_time_ms=execution_time,
            )

            return ToolResponse(
                success=False,
                error=e.message,
                error_code=e.error_code,
                details=e.details,
                request_id=request_id,
                execution_time_ms=execution_time,
            )

    # Tool handler methods
    async def _get_disk_usage(self, human_readable: bool = True) -> dict[str, Any]:
        return await self.fs.get_disk_usage(human_readable)

    async def _list_directory(
        self, path: str, show_hidden: bool = False, long_format: bool = False
    ) -> dict[str, Any]:
        return await self.fs.list_directory(path, show_hidden, long_format)

    async def _get_file_info(self, path: str) -> dict[str, Any]:
        return await self.fs.get_file_info(path)

    async def _change_permissions(
        self, path: str, mode: str, recursive: bool = False
    ) -> dict[str, Any]:
        return await self.fs.change_permissions(path, mode, recursive)

    async def _change_ownership(
        self, path: str, owner: str, group: str | None = None, recursive: bool = False
    ) -> dict[str, Any]:
        return await self.fs.change_ownership(path, owner, group, recursive)

    async def _cleanup_logs(
        self, log_dir: str, days_old: int = 7, pattern: str = "*.log", dry_run: bool = False
    ) -> dict[str, Any]:
        return await self.fs.cleanup_logs(log_dir, days_old, pattern, dry_run)

    async def _list_processes(
        self, user: str | None = None, sort_by: str = "cpu"
    ) -> dict[str, Any]:
        return await self.process.list_processes(user, sort_by)

    async def _get_process_info(self, pid: int) -> dict[str, Any]:
        return await self.process.get_process_info(pid)

    async def _get_memory_info(self, human_readable: bool = True) -> dict[str, Any]:
        return await self.system.get_memory_info(human_readable)

    async def _get_system_info(self) -> dict[str, Any]:
        return await self.system.get_system_info()

    async def _list_users(self) -> dict[str, Any]:
        return await self.system.list_users()

    async def _get_network_stats(self) -> dict[str, Any]:
        return await self.network.get_network_stats()

    async def _netstat_query(
        self, listening: bool = False, numeric: bool = True
    ) -> dict[str, Any]:
        return await self.network.netstat_query(listening, numeric)

    async def _lsof_query(
        self, port: int | None = None, process: str | None = None
    ) -> dict[str, Any]:
        return await self.network.lsof_query(port, process)

    async def _git_clone(
        self, repository_url: str, destination: str, branch: str | None = None
    ) -> dict[str, Any]:
        return await self.git.git_clone(repository_url, destination, branch)

    async def _git_pull(
        self, repository_path: str, remote: str = "origin", branch: str | None = None
    ) -> dict[str, Any]:
        return await self.git.git_pull(repository_path, remote, branch)

    async def _git_status(self, repository_path: str) -> dict[str, Any]:
        return await self.git.git_status(repository_path)

    async def _git_log(self, repository_path: str, max_count: int = 10) -> dict[str, Any]:
        return await self.git.git_log(repository_path, max_count)

    async def _git_checkout(self, repository_path: str, branch: str) -> dict[str, Any]:
        return await self.git.git_checkout(repository_path, branch)

    async def _apt_update(self) -> dict[str, Any]:
        return await self.package.apt_update()

    async def _apt_install(
        self, packages: list[str], assume_yes: bool = True
    ) -> dict[str, Any]:
        return await self.package.apt_install(packages, assume_yes)

    async def _systemctl_control(self, service_name: str, action: str) -> dict[str, Any]:
        return await self.service_mgr.systemctl_control(service_name, action)  # type: ignore

    async def _systemctl_status(self, service_name: str) -> dict[str, Any]:
        return await self.service_mgr.systemctl_status(service_name)
