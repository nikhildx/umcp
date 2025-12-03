"""Process and system information service."""

import json
from typing import Any, Optional

import psutil

from umcp.utils.executor import CommandExecutor
from umcp.utils.errors import ExecutionError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class ProcessService:
    """Provides process information and management."""

    def __init__(self, executor: CommandExecutor) -> None:
        """Initialize process service.

        Args:
            executor: Command executor instance
        """
        self.executor = executor

    async def list_processes(
        self,
        user: Optional[str] = None,
        sort_by: str = "cpu",
    ) -> dict[str, Any]:
        """List running processes.

        Args:
            user: Filter by username (optional)
            sort_by: Sort by 'cpu', 'memory', or 'pid'

        Returns:
            Dictionary with process information
        """
        logger.info(f"Listing processes (user={user}, sort={sort_by})")

        # Use psutil for better cross-platform support
        processes = []

        for proc in psutil.process_iter(['pid', 'name', 'username', 'cpu_percent', 'memory_percent', 'status']):
            try:
                pinfo = proc.info

                # Filter by user if specified
                if user and pinfo['username'] != user:
                    continue

                processes.append({
                    "pid": pinfo['pid'],
                    "name": pinfo['name'],
                    "user": pinfo['username'],
                    "cpu_percent": pinfo['cpu_percent'],
                    "memory_percent": round(pinfo['memory_percent'], 2),
                    "status": pinfo['status'],
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        # Sort processes
        if sort_by == "cpu":
            processes.sort(key=lambda p: p['cpu_percent'], reverse=True)
        elif sort_by == "memory":
            processes.sort(key=lambda p: p['memory_percent'], reverse=True)
        elif sort_by == "pid":
            processes.sort(key=lambda p: p['pid'])

        return {
            "process_count": len(processes),
            "processes": processes[:100],  # Limit to top 100
        }

    async def get_process_info(self, pid: int) -> dict[str, Any]:
        """Get detailed information about a process.

        Args:
            pid: Process ID

        Returns:
            Dictionary with process details

        Raises:
            ExecutionError: If process not found
        """
        logger.info(f"Getting process info for PID {pid}")

        try:
            proc = psutil.Process(pid)

            return {
                "pid": proc.pid,
                "name": proc.name(),
                "exe": proc.exe(),
                "cmdline": proc.cmdline(),
                "username": proc.username(),
                "status": proc.status(),
                "create_time": proc.create_time(),
                "cpu_percent": proc.cpu_percent(interval=0.1),
                "memory_percent": round(proc.memory_percent(), 2),
                "memory_info": {
                    "rss": proc.memory_info().rss,
                    "vms": proc.memory_info().vms,
                },
                "num_threads": proc.num_threads(),
                "num_fds": proc.num_fds() if hasattr(proc, 'num_fds') else None,
            }
        except psutil.NoSuchProcess:
            raise ExecutionError(
                f"Process not found: {pid}",
                command=f"get_process_info({pid})",
                exit_code=1,
            )
        except psutil.AccessDenied:
            raise ExecutionError(
                f"Access denied to process: {pid}",
                command=f"get_process_info({pid})",
                exit_code=1,
            )
