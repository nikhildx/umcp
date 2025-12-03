"""Package management service (APT)."""

from typing import Any

from umcp.security.whitelist import WhitelistManager
from umcp.utils.executor import CommandExecutor
from umcp.utils.errors import ExecutionError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class PackageService:
    """Provides APT package management operations."""

    def __init__(
        self,
        executor: CommandExecutor,
        whitelist_manager: WhitelistManager,
    ) -> None:
        """Initialize package service.

        Args:
            executor: Command executor instance
            whitelist_manager: Whitelist manager for validation
        """
        self.executor = executor
        self.whitelist = whitelist_manager

    async def apt_update(self) -> dict[str, Any]:
        """Update APT package lists.

        Returns:
            Dictionary with update results
        """
        logger.info("Running apt update")

        cmd = ["apt-get", "update"]

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                "Failed to update package lists",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        return {
            "success": True,
            "output": result.stdout,
        }

    async def apt_install(
        self,
        packages: list[str],
        assume_yes: bool = True,
    ) -> dict[str, Any]:
        """Install APT packages.

        Args:
            packages: List of package names to install
            assume_yes: Automatically answer yes to prompts

        Returns:
            Dictionary with installation results

        Raises:
            ValidationError: If any package is not whitelisted
        """
        # Validate all packages
        for package in packages:
            self.whitelist.validate_apt_package(package)

        logger.info(f"Installing packages: {', '.join(packages)}")

        # Build apt-get install command
        cmd = ["apt-get", "install"]
        if assume_yes:
            cmd.append("-y")
        cmd.extend(packages)

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to install packages: {', '.join(packages)}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        return {
            "success": True,
            "packages": packages,
            "output": result.stdout,
        }

    async def apt_list_installed(self, pattern: str | None = None) -> dict[str, Any]:
        """List installed packages.

        Args:
            pattern: Optional pattern to filter packages

        Returns:
            Dictionary with installed packages
        """
        logger.info(f"Listing installed packages (pattern={pattern})")

        cmd = ["dpkg", "-l"]
        if pattern:
            cmd.append(pattern)

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                "Failed to list installed packages",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse dpkg output
        packages = []
        lines = result.stdout.strip().split("\n")

        for line in lines:
            if line.startswith("ii"):  # Installed packages
                parts = line.split()
                if len(parts) >= 3:
                    packages.append({
                        "name": parts[1],
                        "version": parts[2],
                        "architecture": parts[3] if len(parts) > 3 else None,
                    })

        return {
            "package_count": len(packages),
            "packages": packages,
        }
