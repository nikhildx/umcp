"""System information service."""

from typing import Any

import psutil

from umcp.utils.executor import CommandExecutor
from umcp.utils.errors import ExecutionError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class SystemService:
    """Provides system information."""

    def __init__(self, executor: CommandExecutor) -> None:
        """Initialize system service.

        Args:
            executor: Command executor instance
        """
        self.executor = executor

    async def get_memory_info(self, human_readable: bool = True) -> dict[str, Any]:
        """Get system memory information.

        Args:
            human_readable: Format sizes in human-readable format

        Returns:
            Dictionary with memory information
        """
        logger.info("Getting memory info")

        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()

        def format_bytes(bytes_val: int) -> str:
            """Format bytes to human-readable format."""
            if not human_readable:
                return str(bytes_val)

            for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
                if bytes_val < 1024.0:
                    return f"{bytes_val:.1f}{unit}"
                bytes_val /= 1024.0
            return f"{bytes_val:.1f}PB"

        return {
            "memory": {
                "total": format_bytes(mem.total),
                "available": format_bytes(mem.available),
                "used": format_bytes(mem.used),
                "free": format_bytes(mem.free),
                "percent": mem.percent,
            },
            "swap": {
                "total": format_bytes(swap.total),
                "used": format_bytes(swap.used),
                "free": format_bytes(swap.free),
                "percent": swap.percent,
            },
        }

    async def get_system_info(self) -> dict[str, Any]:
        """Get general system information.

        Returns:
            Dictionary with system information
        """
        logger.info("Getting system info")

        boot_time = psutil.boot_time()
        cpu_count = psutil.cpu_count()
        cpu_count_logical = psutil.cpu_count(logical=True)

        # Get CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_per_core = psutil.cpu_percent(interval=1, percpu=True)

        # Get load average (Unix only)
        try:
            load_avg = psutil.getloadavg()
            load_average = {
                "1min": load_avg[0],
                "5min": load_avg[1],
                "15min": load_avg[2],
            }
        except AttributeError:
            load_average = None

        # Get platform info
        import platform
        
        return {
            "platform": {
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
                "processor": platform.processor(),
            },
            "cpu": {
                "physical_cores": cpu_count,
                "logical_cores": cpu_count_logical,
                "usage_percent": cpu_percent,
                "per_core_percent": cpu_per_core,
            },
            "load_average": load_average,
            "boot_time": boot_time,
            "uptime_seconds": psutil.time.time() - boot_time,
        }

    async def list_users(self) -> dict[str, Any]:
        """List system users.

        Returns:
            Dictionary with user information
        """
        logger.info("Listing system users")

        # Use getent command to list users
        result = await self.executor.execute(["getent", "passwd"])

        if not result.success:
            raise ExecutionError(
                "Failed to list users",
                command="getent passwd",
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        users = []
        for line in result.stdout.strip().split("\n"):
            if line:
                parts = line.split(":")
                if len(parts) >= 7:
                    users.append({
                        "username": parts[0],
                        "uid": parts[2],
                        "gid": parts[3],
                        "home": parts[5],
                        "shell": parts[6],
                    })

        return {"users": users}
