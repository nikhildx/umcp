"""MCP Resources handler."""

import json
from pathlib import Path
from typing import Any, Optional

from umcp.core.models import AuthContext, ResourceRequest, ResourceResponse
from umcp.security.authorization import AuthorizationManager
from umcp.security.audit import AuditLogger
from umcp.security.whitelist import WhitelistManager
from umcp.services.filesystem import FilesystemService
from umcp.services.system import SystemService
from umcp.utils.errors import ValidationError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class ResourcesHandler:
    """Handles MCP resource access."""

    def __init__(
        self,
        filesystem_service: FilesystemService,
        system_service: SystemService,
        whitelist_manager: WhitelistManager,
        authorization_manager: AuthorizationManager,
        audit_logger: AuditLogger,
        config_dir: Path,
    ) -> None:
        """Initialize resources handler.

        Args:
            filesystem_service: Filesystem service
            system_service: System service
            whitelist_manager: Whitelist manager
            authorization_manager: Authorization manager
            audit_logger: Audit logger
            config_dir: Configuration directory path
        """
        self.fs = filesystem_service
        self.system = system_service
        self.whitelist = whitelist_manager
        self.authz = authorization_manager
        self.audit = audit_logger
        self.config_dir = config_dir

    async def get_resource(
        self,
        request: ResourceRequest,
        auth_context: Optional[AuthContext] = None,
    ) -> ResourceResponse:
        """Get a resource.

        Args:
            request: Resource request
            auth_context: Authentication context

        Returns:
            Resource response
        """
        request_id = request.request_id or "unknown"

        try:
            # Authorize
            self.authz.authorize_resource(auth_context, request.uri)

            # Route to appropriate handler
            if request.uri.startswith("system://"):
                content, content_type = await self._get_system_resource(request.uri)
            elif request.uri.startswith("logs://"):
                content, content_type = await self._get_log_resource(request.uri)
            elif request.uri.startswith("config://"):
                content, content_type = await self._get_config_resource(request.uri)
            else:
                raise ValidationError(f"Unknown resource URI scheme: {request.uri}")

            # Audit log
            self.audit.log_resource_access(
                request_id=request_id,
                auth_context=auth_context,
                resource_uri=request.uri,
                result="success",
            )

            return ResourceResponse(
                success=True,
                content=content,
                content_type=content_type,
                request_id=request_id,
            )

        except Exception as e:
            # Audit log
            self.audit.log_resource_access(
                request_id=request_id,
                auth_context=auth_context,
                resource_uri=request.uri,
                result="failure",
                error=str(e),
            )

            return ResourceResponse(
                success=False,
                error=str(e),
                request_id=request_id,
            )

    async def _get_system_resource(self, uri: str) -> tuple[str, str]:
        """Get system resource.

        Args:
            uri: Resource URI (e.g., system://info, system://disk, system://memory)

        Returns:
            Tuple of (content, content_type)
        """
        resource_type = uri.replace("system://", "")

        if resource_type == "info":
            data = await self.system.get_system_info()
        elif resource_type == "disk":
            data = await self.fs.get_disk_usage(human_readable=True)
        elif resource_type == "memory":
            data = await self.system.get_memory_info(human_readable=True)
        else:
            raise ValidationError(f"Unknown system resource: {resource_type}")

        return json.dumps(data, indent=2), "application/json"

    async def _get_log_resource(self, uri: str) -> tuple[str, str]:
        """Get log file resource.

        Args:
            uri: Resource URI (e.g., logs:///var/log/app.log)

        Returns:
            Tuple of (content, content_type)
        """
        # Extract path from URI
        log_path = uri.replace("logs://", "")

        # Validate path
        self.whitelist.validate_path(log_path)

        # Read log file (last 1000 lines)
        import aiofiles

        try:
            async with aiofiles.open(log_path, "r") as f:
                lines = await f.readlines()
                # Return last 1000 lines
                content = "".join(lines[-1000:])
                return content, "text/plain"
        except FileNotFoundError:
            raise ValidationError(f"Log file not found: {log_path}")
        except PermissionError:
            raise ValidationError(f"Permission denied: {log_path}")

    async def _get_config_resource(self, uri: str) -> tuple[str, str]:
        """Get configuration resource.

        Args:
            uri: Resource URI (e.g., config://server, config://whitelist)

        Returns:
            Tuple of (content, content_type)
        """
        config_type = uri.replace("config://", "")

        if config_type == "server":
            config_file = self.config_dir / "server.yaml"
        elif config_type == "whitelist":
            config_file = self.config_dir / "whitelist.yaml"
        else:
            raise ValidationError(f"Unknown config resource: {config_type}")

        if not config_file.exists():
            raise ValidationError(f"Config file not found: {config_file}")

        import aiofiles

        async with aiofiles.open(config_file, "r") as f:
            content = await f.read()
            return content, "text/yaml"

    def list_resources(self) -> list[dict[str, Any]]:
        """List available resources.

        Returns:
            List of resource metadata
        """
        return [
            {
                "uri": "system://info",
                "description": "System information (platform, CPU, uptime)",
                "content_type": "application/json",
            },
            {
                "uri": "system://disk",
                "description": "Disk usage for all filesystems",
                "content_type": "application/json",
            },
            {
                "uri": "system://memory",
                "description": "Memory and swap statistics",
                "content_type": "application/json",
            },
            {
                "uri": "logs://{path}",
                "description": "Log file contents (last 1000 lines)",
                "content_type": "text/plain",
            },
            {
                "uri": "config://server",
                "description": "Server configuration",
                "content_type": "text/yaml",
            },
            {
                "uri": "config://whitelist",
                "description": "Whitelist configuration",
                "content_type": "text/yaml",
            },
        ]
