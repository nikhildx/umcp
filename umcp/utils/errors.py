"""Custom exception classes for UMCP."""

from typing import Any, Optional


class UMCPError(Exception):
    """Base exception class for all UMCP errors."""

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        """Initialize UMCP error.

        Args:
            message: Human-readable error message
            error_code: Machine-readable error code
            details: Additional error context
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Convert error to dictionary format.

        Returns:
            Dictionary representation of the error
        """
        return {
            "error": self.error_code,
            "message": self.message,
            "details": self.details,
        }


class ValidationError(UMCPError):
    """Raised when input validation fails."""

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        """Initialize validation error.

        Args:
            message: Error message
            field: Field that failed validation
            details: Additional validation context
        """
        error_details = details or {}
        if field:
            error_details["field"] = field
        super().__init__(message, "VALIDATION_ERROR", error_details)


class AuthenticationError(UMCPError):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed") -> None:
        """Initialize authentication error.

        Args:
            message: Error message
        """
        super().__init__(message, "AUTHENTICATION_ERROR")


class AuthorizationError(UMCPError):
    """Raised when authorization fails."""

    def __init__(
        self,
        message: str = "Insufficient permissions",
        required_permission: Optional[str] = None,
    ) -> None:
        """Initialize authorization error.

        Args:
            message: Error message
            required_permission: Permission that was required
        """
        details = {}
        if required_permission:
            details["required_permission"] = required_permission
        super().__init__(message, "AUTHORIZATION_ERROR", details)


class ExecutionError(UMCPError):
    """Raised when command execution fails."""

    def __init__(
        self,
        message: str,
        command: Optional[str] = None,
        exit_code: Optional[int] = None,
        stderr: Optional[str] = None,
    ) -> None:
        """Initialize execution error.

        Args:
            message: Error message
            command: Command that failed
            exit_code: Process exit code
            stderr: Standard error output
        """
        details: dict[str, Any] = {}
        if command:
            details["command"] = command
        if exit_code is not None:
            details["exit_code"] = exit_code
        if stderr:
            details["stderr"] = stderr
        super().__init__(message, "EXECUTION_ERROR", details)


class ConfigurationError(UMCPError):
    """Raised when configuration is invalid."""

    def __init__(self, message: str, config_key: Optional[str] = None) -> None:
        """Initialize configuration error.

        Args:
            message: Error message
            config_key: Configuration key that is invalid
        """
        details = {}
        if config_key:
            details["config_key"] = config_key
        super().__init__(message, "CONFIGURATION_ERROR", details)


class WhitelistError(ValidationError):
    """Raised when whitelist validation fails."""

    def __init__(
        self,
        message: str,
        whitelist_type: str,
        value: str,
    ) -> None:
        """Initialize whitelist error.

        Args:
            message: Error message
            whitelist_type: Type of whitelist (command, path, user)
            value: Value that failed whitelist check
        """
        super().__init__(
            message,
            details={
                "whitelist_type": whitelist_type,
                "value": value,
            },
        )


class TimeoutError(ExecutionError):
    """Raised when command execution times out."""

    def __init__(self, message: str, timeout: int, command: Optional[str] = None) -> None:
        """Initialize timeout error.

        Args:
            message: Error message
            timeout: Timeout value in seconds
            command: Command that timed out
        """
        super().__init__(
            message,
            command=command,
            exit_code=-1,
        )
        self.details["timeout"] = timeout
        self.error_code = "TIMEOUT_ERROR"
