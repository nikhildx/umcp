"""Git operations service."""

from pathlib import Path
from typing import Any, Optional

from umcp.security.whitelist import WhitelistManager
from umcp.utils.executor import CommandExecutor
from umcp.utils.errors import ExecutionError, ValidationError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class GitService:
    """Provides Git repository operations."""

    def __init__(
        self,
        executor: CommandExecutor,
        whitelist_manager: WhitelistManager,
    ) -> None:
        """Initialize git service.

        Args:
            executor: Command executor instance
            whitelist_manager: Whitelist manager for validation
        """
        self.executor = executor
        self.whitelist = whitelist_manager

    async def git_clone(
        self,
        repository_url: str,
        destination: str,
        branch: Optional[str] = None,
    ) -> dict[str, Any]:
        """Clone a git repository.

        Args:
            repository_url: Git repository URL
            destination: Destination directory path
            branch: Specific branch to clone (optional)

        Returns:
            Dictionary with clone results

        Raises:
            ValidationError: If repository or path is not whitelisted
        """
        # Validate repository URL
        self.whitelist.validate_git_repository(repository_url)

        # Validate destination path
        self.whitelist.validate_path(destination)

        logger.info(f"Cloning repository: {repository_url} to {destination}")

        # Build git clone command
        cmd = ["git", "clone"]
        if branch:
            cmd.extend(["-b", branch])
        cmd.extend([repository_url, destination])

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to clone repository: {repository_url}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        return {
            "success": True,
            "repository": repository_url,
            "destination": destination,
            "branch": branch,
            "output": result.stdout,
        }

    async def git_pull(
        self,
        repository_path: str,
        remote: str = "origin",
        branch: Optional[str] = None,
    ) -> dict[str, Any]:
        """Pull latest changes from git repository.

        Args:
            repository_path: Path to git repository
            remote: Remote name (default: origin)
            branch: Branch name (optional)

        Returns:
            Dictionary with pull results

        Raises:
            ValidationError: If path is not whitelisted
        """
        # Validate path
        self.whitelist.validate_path(repository_path)

        logger.info(f"Pulling changes in repository: {repository_path}")

        # Build git pull command
        cmd = ["git", "-C", repository_path, "pull", remote]
        if branch:
            cmd.append(branch)

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to pull repository: {repository_path}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        return {
            "success": True,
            "repository_path": repository_path,
            "remote": remote,
            "branch": branch,
            "output": result.stdout,
        }

    async def git_status(self, repository_path: str) -> dict[str, Any]:
        """Get git repository status.

        Args:
            repository_path: Path to git repository

        Returns:
            Dictionary with repository status

        Raises:
            ValidationError: If path is not whitelisted
        """
        # Validate path
        self.whitelist.validate_path(repository_path)

        logger.info(f"Getting git status: {repository_path}")

        cmd = ["git", "-C", repository_path, "status", "--porcelain"]

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to get git status: {repository_path}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse status output
        changes = []
        for line in result.stdout.strip().split("\n"):
            if line:
                status = line[:2]
                file_path = line[3:]
                changes.append({
                    "status": status.strip(),
                    "file": file_path,
                })

        return {
            "repository_path": repository_path,
            "clean": len(changes) == 0,
            "changes": changes,
        }

    async def git_log(
        self,
        repository_path: str,
        max_count: int = 10,
    ) -> dict[str, Any]:
        """Get git commit history.

        Args:
            repository_path: Path to git repository
            max_count: Maximum number of commits to return

        Returns:
            Dictionary with commit history

        Raises:
            ValidationError: If path is not whitelisted
        """
        # Validate path
        self.whitelist.validate_path(repository_path)

        logger.info(f"Getting git log: {repository_path}")

        cmd = [
            "git",
            "-C",
            repository_path,
            "log",
            f"-{max_count}",
            "--pretty=format:%H|%an|%ae|%at|%s",
        ]

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to get git log: {repository_path}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        # Parse log output
        commits = []
        for line in result.stdout.strip().split("\n"):
            if line:
                parts = line.split("|")
                if len(parts) >= 5:
                    commits.append({
                        "hash": parts[0],
                        "author_name": parts[1],
                        "author_email": parts[2],
                        "timestamp": int(parts[3]),
                        "message": parts[4],
                    })

        return {
            "repository_path": repository_path,
            "commit_count": len(commits),
            "commits": commits,
        }

    async def git_checkout(
        self,
        repository_path: str,
        branch: str,
    ) -> dict[str, Any]:
        """Checkout a git branch.

        Args:
            repository_path: Path to git repository
            branch: Branch name to checkout

        Returns:
            Dictionary with checkout results

        Raises:
            ValidationError: If path is not whitelisted
        """
        # Validate path
        self.whitelist.validate_path(repository_path)

        logger.info(f"Checking out branch: {branch} in {repository_path}")

        cmd = ["git", "-C", repository_path, "checkout", branch]

        result = await self.executor.execute(cmd)

        if not result.success:
            raise ExecutionError(
                f"Failed to checkout branch: {branch}",
                command=" ".join(cmd),
                exit_code=result.exit_code,
                stderr=result.stderr,
            )

        return {
            "success": True,
            "repository_path": repository_path,
            "branch": branch,
            "output": result.stdout,
        }
