"""Role-based access control (RBAC) and authorization."""

from enum import Enum
from typing import Optional

from umcp.core.models import AuthContext
from umcp.utils.errors import AuthorizationError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class Role(str, Enum):
    """Predefined user roles."""

    ADMIN = "admin"
    OPERATOR = "operator"
    READER = "reader"
    DEPLOYER = "deployer"


class Permission(str, Enum):
    """Granular permissions."""

    # Read permissions
    READ_SYSTEM_INFO = "read:system_info"
    READ_DISK_INFO = "read:disk_info"
    READ_PROCESS_INFO = "read:process_info"
    READ_NETWORK_INFO = "read:network_info"
    READ_LOGS = "read:logs"

    # Write permissions
    WRITE_FILES = "write:files"
    CHANGE_PERMISSIONS = "change:permissions"
    CHANGE_OWNERSHIP = "change:ownership"

    # Execute permissions
    EXECUTE_GIT = "execute:git"
    EXECUTE_APT = "execute:apt"
    EXECUTE_SYSTEMCTL = "execute:systemctl"
    CLEANUP_LOGS = "cleanup:logs"


# Role to permissions mapping
ROLE_PERMISSIONS: dict[Role, list[Permission]] = {
    Role.ADMIN: [
        # Admin has all permissions
        Permission.READ_SYSTEM_INFO,
        Permission.READ_DISK_INFO,
        Permission.READ_PROCESS_INFO,
        Permission.READ_NETWORK_INFO,
        Permission.READ_LOGS,
        Permission.WRITE_FILES,
        Permission.CHANGE_PERMISSIONS,
        Permission.CHANGE_OWNERSHIP,
        Permission.EXECUTE_GIT,
        Permission.EXECUTE_APT,
        Permission.EXECUTE_SYSTEMCTL,
        Permission.CLEANUP_LOGS,
    ],
    Role.OPERATOR: [
        # Operator can read and write, but not install packages or manage services
        Permission.READ_SYSTEM_INFO,
        Permission.READ_DISK_INFO,
        Permission.READ_PROCESS_INFO,
        Permission.READ_NETWORK_INFO,
        Permission.READ_LOGS,
        Permission.WRITE_FILES,
        Permission.CHANGE_PERMISSIONS,
        Permission.CHANGE_OWNERSHIP,
        Permission.EXECUTE_GIT,
        Permission.CLEANUP_LOGS,
    ],
    Role.READER: [
        # Reader can only read information
        Permission.READ_SYSTEM_INFO,
        Permission.READ_DISK_INFO,
        Permission.READ_PROCESS_INFO,
        Permission.READ_NETWORK_INFO,
        Permission.READ_LOGS,
    ],
    Role.DEPLOYER: [
        # Deployer can deploy applications
        Permission.READ_SYSTEM_INFO,
        Permission.READ_DISK_INFO,
        Permission.READ_PROCESS_INFO,
        Permission.READ_NETWORK_INFO,
        Permission.WRITE_FILES,
        Permission.CHANGE_PERMISSIONS,
        Permission.CHANGE_OWNERSHIP,
        Permission.EXECUTE_GIT,
        Permission.EXECUTE_APT,
    ],
}

# Tool to required permission mapping
TOOL_PERMISSIONS: dict[str, Permission] = {
    # System info tools
    "get_disk_usage": Permission.READ_DISK_INFO,
    "get_memory_info": Permission.READ_SYSTEM_INFO,
    "get_system_info": Permission.READ_SYSTEM_INFO,
    # Filesystem tools
    "list_directory": Permission.READ_DISK_INFO,
    "get_file_info": Permission.READ_DISK_INFO,
    "change_permissions": Permission.CHANGE_PERMISSIONS,
    "change_ownership": Permission.CHANGE_OWNERSHIP,
    "cleanup_logs": Permission.CLEANUP_LOGS,
    # Process tools
    "list_processes": Permission.READ_PROCESS_INFO,
    "get_process_info": Permission.READ_PROCESS_INFO,
    # Network tools
    "get_network_stats": Permission.READ_NETWORK_INFO,
    "netstat_query": Permission.READ_NETWORK_INFO,
    "lsof_query": Permission.READ_NETWORK_INFO,
    # User tools
    "list_users": Permission.READ_SYSTEM_INFO,
    # Git tools
    "git_clone": Permission.EXECUTE_GIT,
    "git_pull": Permission.EXECUTE_GIT,
    "git_status": Permission.EXECUTE_GIT,
    "git_log": Permission.EXECUTE_GIT,
    "git_checkout": Permission.EXECUTE_GIT,
    # Package tools
    "apt_update": Permission.EXECUTE_APT,
    "apt_install": Permission.EXECUTE_APT,
    # Service tools
    "systemctl_control": Permission.EXECUTE_SYSTEMCTL,
    "systemctl_status": Permission.READ_SYSTEM_INFO,
}


class AuthorizationManager:
    """Manages role-based access control and authorization."""

    def __init__(self) -> None:
        """Initialize authorization manager."""
        logger.info("Initialized authorization manager")

    def get_permissions_for_role(self, role: str) -> list[Permission]:
        """Get permissions for a role.

        Args:
            role: Role name

        Returns:
            List of permissions for the role
        """
        try:
            role_enum = Role(role)
            return ROLE_PERMISSIONS.get(role_enum, [])
        except ValueError:
            logger.warning(f"Unknown role: {role}")
            return []

    def get_permissions_for_roles(self, roles: list[str]) -> list[Permission]:
        """Get combined permissions for multiple roles.

        Args:
            roles: List of role names

        Returns:
            Combined list of unique permissions
        """
        all_permissions = set()
        for role in roles:
            permissions = self.get_permissions_for_role(role)
            all_permissions.update(permissions)
        return list(all_permissions)

    def has_permission(
        self,
        auth_context: Optional[AuthContext],
        permission: Permission,
    ) -> bool:
        """Check if user has a specific permission.

        Args:
            auth_context: Authentication context (None if no auth)
            permission: Required permission

        Returns:
            True if user has permission
        """
        # If no auth, allow everything (not recommended for production)
        if auth_context is None:
            return True

        # Check explicit permissions
        if permission.value in auth_context.permissions:
            return True

        # Check role-based permissions
        user_permissions = self.get_permissions_for_roles(auth_context.roles)
        return permission in user_permissions

    def authorize_tool(
        self,
        auth_context: Optional[AuthContext],
        tool_name: str,
    ) -> bool:
        """Authorize tool execution for user.

        Args:
            auth_context: Authentication context
            tool_name: Name of tool to execute

        Returns:
            True if authorized

        Raises:
            AuthorizationError: If user is not authorized
        """
        # Get required permission for tool
        required_permission = TOOL_PERMISSIONS.get(tool_name)
        if not required_permission:
            logger.warning(f"No permission mapping for tool: {tool_name}")
            # Allow tools without explicit permission mapping
            return True

        # Check if user has permission
        if not self.has_permission(auth_context, required_permission):
            user = auth_context.user if auth_context else "anonymous"
            logger.warning(
                f"Authorization failed: user={user}, tool={tool_name}, "
                f"required={required_permission.value}"
            )
            raise AuthorizationError(
                f"Insufficient permissions to execute tool '{tool_name}'",
                required_permission=required_permission.value,
            )

        logger.debug(f"Authorized tool: {tool_name} for user: {auth_context.user if auth_context else 'anonymous'}")
        return True

    def authorize_resource(
        self,
        auth_context: Optional[AuthContext],
        resource_uri: str,
    ) -> bool:
        """Authorize resource access for user.

        Args:
            auth_context: Authentication context
            resource_uri: Resource URI

        Returns:
            True if authorized

        Raises:
            AuthorizationError: If user is not authorized
        """
        # Determine required permission based on resource type
        if resource_uri.startswith("system://"):
            required_permission = Permission.READ_SYSTEM_INFO
        elif resource_uri.startswith("logs://"):
            required_permission = Permission.READ_LOGS
        elif resource_uri.startswith("config://"):
            required_permission = Permission.READ_SYSTEM_INFO
        else:
            logger.warning(f"Unknown resource type: {resource_uri}")
            return True

        # Check if user has permission
        if not self.has_permission(auth_context, required_permission):
            user = auth_context.user if auth_context else "anonymous"
            logger.warning(
                f"Authorization failed: user={user}, resource={resource_uri}, "
                f"required={required_permission.value}"
            )
            raise AuthorizationError(
                f"Insufficient permissions to access resource '{resource_uri}'",
                required_permission=required_permission.value,
            )

        logger.debug(f"Authorized resource: {resource_uri}")
        return True
