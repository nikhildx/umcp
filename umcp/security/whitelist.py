"""Whitelist management for command, path, user, and resource validation."""

import fnmatch
import re
from pathlib import Path
from typing import Any, Optional

import yaml

from umcp.utils.errors import WhitelistError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class WhitelistManager:
    """Manages whitelist validation for commands, paths, users, and resources."""

    def __init__(self, config_file: Path) -> None:
        """Initialize whitelist manager.

        Args:
            config_file: Path to whitelist YAML configuration
        """
        self.config_file = config_file
        self.config: dict[str, Any] = {}
        self.load_config()

    def load_config(self) -> None:
        """Load whitelist configuration from YAML file.

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If YAML is invalid
        """
        if not self.config_file.exists():
            raise FileNotFoundError(f"Whitelist config not found: {self.config_file}")

        try:
            with open(self.config_file) as f:
                self.config = yaml.safe_load(f) or {}
            logger.info(f"Loaded whitelist config from {self.config_file}")
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid whitelist YAML: {e}") from e

    def reload_config(self) -> None:
        """Reload whitelist configuration (for hot-reload support)."""
        logger.info("Reloading whitelist configuration")
        self.load_config()

    def validate_command(self, command: str) -> bool:
        """Validate command against whitelist.

        Args:
            command: Base command to validate (e.g., 'ls', 'git')

        Returns:
            True if command is whitelisted

        Raises:
            WhitelistError: If command is not whitelisted
        """
        allowed_commands = self.config.get("commands", [])

        if command not in allowed_commands:
            logger.warning(f"Command not whitelisted: {command}")
            raise WhitelistError(
                f"Command '{command}' is not whitelisted",
                whitelist_type="command",
                value=command,
            )

        logger.debug(f"Command validated: {command}")
        return True

    def validate_path(self, path: str) -> bool:
        """Validate path against whitelist.

        Args:
            path: Path to validate

        Returns:
            True if path is allowed

        Raises:
            WhitelistError: If path is not allowed
        """
        # Resolve to absolute path
        try:
            abs_path = Path(path).resolve()
        except Exception as e:
            raise WhitelistError(
                f"Invalid path: {path}",
                whitelist_type="path",
                value=path,
            ) from e

        path_str = str(abs_path)

        # Check denied paths first (takes precedence)
        denied_paths = self.config.get("paths", {}).get("denied", [])
        for denied_pattern in denied_paths:
            if self._match_path_pattern(path_str, denied_pattern):
                logger.warning(f"Path explicitly denied: {path_str}")
                raise WhitelistError(
                    f"Path '{path}' is explicitly denied",
                    whitelist_type="path",
                    value=path,
                )

        # Check allowed paths
        allowed_paths = self.config.get("paths", {}).get("allowed", [])
        for allowed_pattern in allowed_paths:
            if self._match_path_pattern(path_str, allowed_pattern):
                logger.debug(f"Path validated: {path_str}")
                return True

        logger.warning(f"Path not in allowed list: {path_str}")
        raise WhitelistError(
            f"Path '{path}' is not in allowed paths",
            whitelist_type="path",
            value=path,
        )

    def validate_user(self, user: str) -> bool:
        """Validate user against whitelist.

        Args:
            user: Username to validate

        Returns:
            True if user is whitelisted

        Raises:
            WhitelistError: If user is not whitelisted
        """
        allowed_users = self.config.get("users", [])

        if user not in allowed_users:
            logger.warning(f"User not whitelisted: {user}")
            raise WhitelistError(
                f"User '{user}' is not whitelisted",
                whitelist_type="user",
                value=user,
            )

        logger.debug(f"User validated: {user}")
        return True

    def validate_git_repository(self, repo_url: str) -> bool:
        """Validate git repository URL against whitelist.

        Args:
            repo_url: Git repository URL

        Returns:
            True if repository is allowed

        Raises:
            WhitelistError: If repository is not allowed
        """
        allowed_patterns = self.config.get("git_repositories", {}).get("allowed_patterns", [])

        for pattern in allowed_patterns:
            if fnmatch.fnmatch(repo_url, pattern):
                logger.debug(f"Git repository validated: {repo_url}")
                return True

        logger.warning(f"Git repository not whitelisted: {repo_url}")
        raise WhitelistError(
            f"Git repository '{repo_url}' is not whitelisted",
            whitelist_type="git_repository",
            value=repo_url,
        )

    def validate_apt_package(self, package: str) -> bool:
        """Validate APT package against whitelist.

        Args:
            package: Package name to validate

        Returns:
            True if package is allowed

        Raises:
            WhitelistError: If package is not allowed
        """
        # Check denied packages first
        denied_packages = self.config.get("apt_packages", {}).get("denied", [])
        for denied_pattern in denied_packages:
            if fnmatch.fnmatch(package, denied_pattern):
                logger.warning(f"APT package explicitly denied: {package}")
                raise WhitelistError(
                    f"Package '{package}' is explicitly denied",
                    whitelist_type="apt_package",
                    value=package,
                )

        # Check allowed packages
        allowed_packages = self.config.get("apt_packages", {}).get("allowed", [])
        for allowed_pattern in allowed_packages:
            if fnmatch.fnmatch(package, allowed_pattern):
                logger.debug(f"APT package validated: {package}")
                return True

        logger.warning(f"APT package not whitelisted: {package}")
        raise WhitelistError(
            f"Package '{package}' is not whitelisted",
            whitelist_type="apt_package",
            value=package,
        )

    def validate_systemctl_service(self, service: str) -> bool:
        """Validate systemctl service against whitelist.

        Args:
            service: Service name to validate

        Returns:
            True if service is allowed

        Raises:
            WhitelistError: If service is not allowed
        """
        # Check denied services first
        denied_services = self.config.get("systemctl_services", {}).get("denied", [])
        for denied_pattern in denied_services:
            if fnmatch.fnmatch(service, denied_pattern):
                logger.warning(f"Systemctl service explicitly denied: {service}")
                raise WhitelistError(
                    f"Service '{service}' is explicitly denied",
                    whitelist_type="systemctl_service",
                    value=service,
                )

        # Check allowed services
        allowed_services = self.config.get("systemctl_services", {}).get("allowed", [])
        for allowed_pattern in allowed_services:
            if fnmatch.fnmatch(service, allowed_pattern):
                logger.debug(f"Systemctl service validated: {service}")
                return True

        logger.warning(f"Systemctl service not whitelisted: {service}")
        raise WhitelistError(
            f"Service '{service}' is not whitelisted",
            whitelist_type="systemctl_service",
            value=service,
        )

    def _match_path_pattern(self, path: str, pattern: str) -> bool:
        """Match path against pattern with glob support.

        Args:
            path: Path to match
            pattern: Pattern to match against (supports * wildcards)

        Returns:
            True if path matches pattern
        """
        # Handle exact matches
        if path == pattern:
            return True

        # Handle prefix matches (e.g., /var/log matches /var/log/*)
        if pattern.endswith("/*"):
            prefix = pattern[:-2]
            if path.startswith(prefix):
                return True

        # Handle glob patterns
        if "*" in pattern:
            # Convert glob pattern to regex
            regex_pattern = fnmatch.translate(pattern)
            if re.match(regex_pattern, path):
                return True

        return False


# Global whitelist manager instance
_whitelist_manager: Optional[WhitelistManager] = None


def get_whitelist_manager(config_file: Optional[Path] = None) -> WhitelistManager:
    """Get or create global whitelist manager instance.

    Args:
        config_file: Path to whitelist config (required on first call)

    Returns:
        WhitelistManager instance

    Raises:
        ValueError: If config_file not provided on first call
    """
    global _whitelist_manager
    if _whitelist_manager is None:
        if config_file is None:
            raise ValueError("config_file required for first call to get_whitelist_manager")
        _whitelist_manager = WhitelistManager(config_file)
    return _whitelist_manager
