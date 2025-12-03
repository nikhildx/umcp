"""Network information service."""

from typing import Any

import psutil

from umcp.utils.executor import CommandExecutor
from umcp.utils.errors import ExecutionError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class NetworkService:
    """Provides network information."""

    def __init__(self, executor: CommandExecutor) -> None:
        """Initialize network service.

        Args:
            executor: Command executor instance
        """
        self.executor = executor

    async def get_network_stats(self) -> dict[str, Any]:
        """Get network interface statistics.

        Returns:
            Dictionary with network statistics
        """
        logger.info("Getting network stats")

        # Get network interfaces
        net_io = psutil.net_io_counters(pernic=True)
        net_if_addrs = psutil.net_if_addrs()

        interfaces = {}
        for iface, counters in net_io.items():
            addresses = []
            if iface in net_if_addrs:
                for addr in net_if_addrs[iface]:
                    addresses.append({
                        "family": str(addr.family),
                        "address": addr.address,
                        "netmask": addr.netmask,
                        "broadcast": addr.broadcast,
                    })

            interfaces[iface] = {
                "addresses": addresses,
                "stats": {
                    "bytes_sent": counters.bytes_sent,
                    "bytes_recv": counters.bytes_recv,
                    "packets_sent": counters.packets_sent,
                    "packets_recv": counters.packets_recv,
                    "errin": counters.errin,
                    "errout": counters.errout,
                    "dropin": counters.dropin,
                    "dropout": counters.dropout,
                },
            }

        # Get connection count
        connections = psutil.net_connections()
        connection_stats = {
            "total": len(connections),
            "established": len([c for c in connections if c.status == "ESTABLISHED"]),
            "listen": len([c for c in connections if c.status == "LISTEN"]),
        }

        return {
            "interfaces": interfaces,
            "connections": connection_stats,
        }

    async def netstat_query(
        self,
        listening: bool = False,
        numeric: bool = True,
    ) -> dict[str, Any]:
        """Query network connections using netstat.

        Args:
            listening: Show only listening sockets
            numeric: Show numeric addresses

        Returns:
            Dictionary with netstat information
        """
        logger.info("Running netstat query")

        # Build netstat command
        cmd = ["netstat"]
        if listening:
            cmd.append("-l")
        else:
            cmd.append("-a")
        if numeric:
            cmd.append("-n")
        cmd.append("-t")  # TCP
        cmd.append("-u")  # UDP

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                "Failed to run netstat",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse netstat output
        connections = []
        lines = result.stdout.strip().split("\n")

        # Skip header lines
        for line in lines[2:]:
            if line.strip():
                connections.append({"raw": line.strip()})

        return {
            "connection_count": len(connections),
            "connections": connections[:100],  # Limit to 100
        }

    async def lsof_query(
        self,
        port: int | None = None,
        process: str | None = None,
    ) -> dict[str, Any]:
        """Query open files and network connections using lsof.

        Args:
            port: Filter by port number
            process: Filter by process name

        Returns:
            Dictionary with lsof information
        """
        logger.info(f"Running lsof query (port={port}, process={process})")

        # Build lsof command
        cmd = ["lsof"]

        if port:
            cmd.extend(["-i", f":{port}"])
        elif process:
            cmd.extend(["-c", process])
        else:
            cmd.append("-i")  # All internet connections

        cmd.append("-n")  # No hostname resolution
        cmd.append("-P")  # No port name resolution

        result = await self.executor.execute(cmd)

        # lsof returns exit code 1 if no matches found
        if result.exit_code != 0 and result.exit_code != 1:
            raise ExecutionError(
                "Failed to run lsof",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse lsof output
        entries = []
        lines = result.stdout.strip().split("\n")

        # Skip header
        for line in lines[1:]:
            if line.strip():
                entries.append({"raw": line.strip()})

        return {
            "entry_count": len(entries),
            "entries": entries[:100],  # Limit to 100
        }
