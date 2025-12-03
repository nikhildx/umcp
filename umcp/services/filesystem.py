"""Filesystem operations service."""

import json
from pathlib import Path
from typing import Any, Optional

from umcp.security.whitelist import WhitelistManager
from umcp.utils.executor import CommandExecutor
from umcp.utils.errors import ExecutionError, ValidationError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class FilesystemService:
    """Provides filesystem operations."""

    def __init__(
        self,
        executor: CommandExecutor,
        whitelist_manager: WhitelistManager,
    ) -> None:
        """Initialize filesystem service.

        Args:
            executor: Command executor instance
            whitelist_manager: Whitelist manager for validation
        """
        self.executor = executor
        self.whitelist = whitelist_manager

    async def get_disk_usage(self, human_readable: bool = True) -> dict[str, Any]:
        """Get disk usage for all mounted filesystems.

        Args:
            human_readable: Format sizes in human-readable format

        Returns:
            Dictionary with filesystem information
        """
        logger.info("Getting disk usage")

        # Build df command
        cmd = ["df"]
        if human_readable:
            cmd.append("-h")
        else:
            cmd.append("-B1")  # Bytes

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                "Failed to get disk usage",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse df output
        filesystems = []
        lines = result.stdout.strip().split("\n")

        # Skip header
        for line in lines[1:]:
            parts = line.split()
            if len(parts) >= 6:
                filesystems.append({
                    "filesystem": parts[0],
                    "size": parts[1],
                    "used": parts[2],
                    "available": parts[3],
                    "use_percent": parts[4].rstrip("%"),
                    "mounted_on": parts[5],
                })

        return {"filesystems": filesystems}

    async def list_directory(
        self,
        path: str,
        show_hidden: bool = False,
        long_format: bool = False,
    ) -> dict[str, Any]:
        """List directory contents.

        Args:
            path: Directory path to list
            show_hidden: Include hidden files
            long_format: Use long listing format

        Returns:
            Dictionary with directory contents

        Raises:
            ValidationError: If path is not whitelisted
        """
        # Validate path
        self.whitelist.validate_path(path)

        logger.info(f"Listing directory: {path}")

        # Build ls command
        cmd = ["ls"]
        if show_hidden:
            cmd.append("-a")
        if long_format:
            cmd.append("-l")
        cmd.append(path)

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to list directory: {path}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse output
        if long_format:
            # Parse long format
            entries = []
            lines = result.stdout.strip().split("\n")
            for line in lines:
                if line and not line.startswith("total"):
                    entries.append({"raw": line})
            return {"path": path, "entries": entries}
        else:
            # Simple format
            files = result.stdout.strip().split()
            return {"path": path, "files": files}

    async def get_file_info(self, path: str) -> dict[str, Any]:
        """Get file or directory information.

        Args:
            path: Path to file or directory

        Returns:
            Dictionary with file information

        Raises:
            ValidationError: If path is not whitelisted
        """
        # Validate path
        self.whitelist.validate_path(path)

        logger.info(f"Getting file info: {path}")

        # Use stat command
        cmd = ["stat", "--format=%F|%s|%a|%U|%G|%Y", path]

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to get file info: {path}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse stat output
        parts = result.stdout.strip().split("|")
        if len(parts) >= 6:
            return {
                "path": path,
                "type": parts[0],
                "size": int(parts[1]),
                "permissions": parts[2],
                "owner": parts[3],
                "group": parts[4],
                "modified_time": int(parts[5]),
            }

        raise ExecutionError("Failed to parse file info", command=" ".join(cmd))

    async def change_permissions(
        self,
        path: str,
        mode: str,
        recursive: bool = False,
    ) -> dict[str, Any]:
        """Change file or directory permissions.

        Args:
            path: Path to file or directory
            mode: Permission mode (e.g., '755', '644')
            recursive: Apply recursively

        Returns:
            Dictionary with operation result

        Raises:
            ValidationError: If path is not whitelisted or mode is invalid
        """
        # Validate path
        self.whitelist.validate_path(path)

        # Validate mode format (octal)
        if not mode.isdigit() or len(mode) not in (3, 4):
            raise ValidationError(
                f"Invalid permission mode: {mode}",
                field="mode",
            )

        logger.info(f"Changing permissions: {path} to {mode}")

        # Build chmod command
        cmd = ["chmod"]
        if recursive:
            cmd.append("-R")
        cmd.extend([mode, path])

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to change permissions: {path}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        return {
            "success": True,
            "path": path,
            "mode": mode,
            "recursive": recursive,
        }

    async def change_ownership(
        self,
        path: str,
        owner: str,
        group: Optional[str] = None,
        recursive: bool = False,
    ) -> dict[str, Any]:
        """Change file or directory ownership.

        Args:
            path: Path to file or directory
            owner: New owner username
            group: New group name (optional)
            recursive: Apply recursively

        Returns:
            Dictionary with operation result

        Raises:
            ValidationError: If path or user is not whitelisted
        """
        # Validate path
        self.whitelist.validate_path(path)

        # Validate owner
        self.whitelist.validate_user(owner)

        # Validate group if provided
        if group:
            self.whitelist.validate_user(group)

        logger.info(f"Changing ownership: {path} to {owner}:{group or ''}")

        # Build chown command
        cmd = ["chown"]
        if recursive:
            cmd.append("-R")

        owner_spec = owner
        if group:
            owner_spec = f"{owner}:{group}"

        cmd.extend([owner_spec, path])

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to change ownership: {path}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        return {
            "success": True,
            "path": path,
            "owner": owner,
            "group": group,
            "recursive": recursive,
        }

    async def cleanup_logs(
        self,
        log_dir: str,
        days_old: int = 7,
        pattern: str = "*.log",
        dry_run: bool = False,
    ) -> dict[str, Any]:
        """Clean up old log files.

        Args:
            log_dir: Log directory path
            days_old: Delete files older than this many days
            pattern: File pattern to match
            dry_run: If True, only list files without deleting

        Returns:
            Dictionary with cleanup results

        Raises:
            ValidationError: If path is not whitelisted
        """
        # Validate path
        self.whitelist.validate_path(log_dir)

        logger.info(f"Cleaning up logs in {log_dir} (older than {days_old} days)")

        # Find old log files
        cmd = [
            "find",
            log_dir,
            "-name",
            pattern,
            "-type",
            "f",
            "-mtime",
            f"+{days_old}",
        ]

        if not dry_run:
            cmd.append("-delete")

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to cleanup logs: {log_dir}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse output (files that would be/were deleted)
        files = [f for f in result.stdout.strip().split("\n") if f]

        return {
            "success": True,
            "log_dir": log_dir,
            "days_old": days_old,
            "pattern": pattern,
            "dry_run": dry_run,
            "files_affected": len(files),
            "files": files[:100],  # Limit to first 100
        }
