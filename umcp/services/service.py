"""Systemd service management."""

from typing import Any, Literal

from umcp.security.whitelist import WhitelistManager
from umcp.utils.executor import CommandExecutor
from umcp.utils.errors import ExecutionError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)

ServiceAction = Literal["start", "stop", "restart", "reload", "enable", "disable"]


class ServiceManager:
    """Provides systemd service management operations."""

    def __init__(
        self,
        executor: CommandExecutor,
        whitelist_manager: WhitelistManager,
    ) -> None:
        """Initialize service manager.

        Args:
            executor: Command executor instance
            whitelist_manager: Whitelist manager for validation
        """
        self.executor = executor
        self.whitelist = whitelist_manager

    async def systemctl_control(
        self,
        service_name: str,
        action: ServiceAction,
    ) -> dict[str, Any]:
        """Control a systemd service.

        Args:
            service_name: Name of the service
            action: Action to perform (start, stop, restart, reload, enable, disable)

        Returns:
            Dictionary with control results

        Raises:
            ValidationError: If service is not whitelisted
        """
        # Validate service name
        self.whitelist.validate_systemctl_service(service_name)

        logger.info(f"Systemctl {action}: {service_name}")

        cmd = ["systemctl", action, service_name]

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to {action} service: {service_name}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        return {
            "success": True,
            "service": service_name,
            "action": action,
            "output": result.stdout,
        }

    async def systemctl_status(self, service_name: str) -> dict[str, Any]:
        """Get systemd service status.

        Args:
            service_name: Name of the service

        Returns:
            Dictionary with service status

        Raises:
            ValidationError: If service is not whitelisted
        """
        # Validate service name
        self.whitelist.validate_systemctl_service(service_name)

        logger.info(f"Getting systemctl status: {service_name}")

        cmd = ["systemctl", "status", service_name]

        result = await self.executor.execute(cmd)

        # systemctl status returns non-zero for inactive services
        # Parse output to determine actual status
        output = result.stdout

        # Extract key information
        active_state = "unknown"
        load_state = "unknown"
        sub_state = "unknown"

        for line in output.split("\n"):
            line = line.strip()
            if "Active:" in line:
                parts = line.split("Active:")[1].strip().split()
                if parts:
                    active_state = parts[0]
            elif "Loaded:" in line:
                parts = line.split("Loaded:")[1].strip().split()
                if parts:
                    load_state = parts[0]

        return {
            "service": service_name,
            "active_state": active_state,
            "load_state": load_state,
            "output": output,
        }

    async def systemctl_list_services(
        self,
        state: Literal["running", "failed", "all"] = "all",
    ) -> dict[str, Any]:
        """List systemd services.

        Args:
            state: Filter by state (running, failed, all)

        Returns:
            Dictionary with service list
        """
        logger.info(f"Listing systemctl services (state={state})")

        cmd = ["systemctl", "list-units", "--type=service"]

        if state == "running":
            cmd.append("--state=running")
        elif state == "failed":
            cmd.append("--state=failed")

        cmd.append("--no-pager")

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                "Failed to list services",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse service list
        services = []
        lines = result.stdout.strip().split("\n")

        for line in lines[1:]:  # Skip header
            if line.strip() and ".service" in line:
                parts = line.split()
                if len(parts) >= 4:
                    services.append({
                        "unit": parts[0],
                        "load": parts[1],
                        "active": parts[2],
                        "sub": parts[3],
                    })

        return {
            "service_count": len(services),
            "services": services,
        }
