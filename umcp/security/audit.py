"""Audit logging for security events and operations."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from umcp.core.models import AuditLog, AuthContext
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class AuditLogger:
    """Logs security events and operations for audit trail."""

    def __init__(
        self,
        audit_file: Optional[str | Path] = None,
        log_to_main: bool = True,
    ) -> None:
        """Initialize audit logger.

        Args:
            audit_file: Path to dedicated audit log file
            log_to_main: Whether to also log to main logger
        """
        self.audit_file = Path(audit_file) if audit_file else None
        self.log_to_main = log_to_main

        if self.audit_file:
            # Create audit log directory if needed
            self.audit_file.parent.mkdir(parents=True, exist_ok=True)
            logger.info(f"Audit logging to file: {self.audit_file}")

    def log_event(self, audit_log: AuditLog) -> None:
        """Log an audit event.

        Args:
            audit_log: Audit log entry
        """
        # Convert to JSON
        log_data = audit_log.model_dump()
        log_json = json.dumps(log_data, default=str)

        # Write to audit file
        if self.audit_file:
            try:
                with open(self.audit_file, "a") as f:
                    f.write(log_json + "\n")
            except Exception as e:
                logger.error(f"Failed to write audit log: {e}")

        # Log to main logger
        if self.log_to_main:
            logger.info(f"AUDIT: {log_json}")

    def log_tool_execution(
        self,
        request_id: str,
        auth_context: Optional[AuthContext],
        tool_name: str,
        parameters: dict[str, Any],
        result: str,
        error: Optional[str] = None,
        execution_time_ms: Optional[int] = None,
        ip_address: Optional[str] = None,
    ) -> None:
        """Log a tool execution event.

        Args:
            request_id: Unique request identifier
            auth_context: Authentication context
            tool_name: Name of executed tool
            parameters: Tool parameters
            result: Execution result ("success" or "failure")
            error: Error message if failed
            execution_time_ms: Execution time in milliseconds
            ip_address: Client IP address
        """
        audit_log = AuditLog(
            timestamp=datetime.utcnow(),
            request_id=request_id,
            user=auth_context.user if auth_context else "anonymous",
            tool=tool_name,
            parameters=parameters,
            result=result,
            error=error,
            execution_time_ms=execution_time_ms,
            ip_address=ip_address,
        )
        self.log_event(audit_log)

    def log_resource_access(
        self,
        request_id: str,
        auth_context: Optional[AuthContext],
        resource_uri: str,
        result: str,
        error: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> None:
        """Log a resource access event.

        Args:
            request_id: Unique request identifier
            auth_context: Authentication context
            resource_uri: Resource URI accessed
            result: Access result ("success" or "failure")
            error: Error message if failed
            ip_address: Client IP address
        """
        audit_log = AuditLog(
            timestamp=datetime.utcnow(),
            request_id=request_id,
            user=auth_context.user if auth_context else "anonymous",
            resource=resource_uri,
            parameters={},
            result=result,
            error=error,
            ip_address=ip_address,
        )
        self.log_event(audit_log)

    def log_prompt_access(
        self,
        request_id: str,
        auth_context: Optional[AuthContext],
        prompt_name: str,
        parameters: dict[str, Any],
        result: str,
        error: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> None:
        """Log a prompt access event.

        Args:
            request_id: Unique request identifier
            auth_context: Authentication context
            prompt_name: Name of prompt accessed
            parameters: Prompt parameters
            result: Access result ("success" or "failure")
            error: Error message if failed
            ip_address: Client IP address
        """
        audit_log = AuditLog(
            timestamp=datetime.utcnow(),
            request_id=request_id,
            user=auth_context.user if auth_context else "anonymous",
            prompt=prompt_name,
            parameters=parameters,
            result=result,
            error=error,
            ip_address=ip_address,
        )
        self.log_event(audit_log)

    def log_authentication(
        self,
        request_id: str,
        user: str,
        result: str,
        error: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> None:
        """Log an authentication event.

        Args:
            request_id: Unique request identifier
            user: Username attempting authentication
            result: Authentication result ("success" or "failure")
            error: Error message if failed
            ip_address: Client IP address
        """
        audit_log = AuditLog(
            timestamp=datetime.utcnow(),
            request_id=request_id,
            user=user,
            parameters={"event_type": "authentication"},
            result=result,
            error=error,
            ip_address=ip_address,
        )
        self.log_event(audit_log)

    def log_authorization_failure(
        self,
        request_id: str,
        auth_context: Optional[AuthContext],
        resource_type: str,
        resource_name: str,
        required_permission: str,
        ip_address: Optional[str] = None,
    ) -> None:
        """Log an authorization failure event.

        Args:
            request_id: Unique request identifier
            auth_context: Authentication context
            resource_type: Type of resource (tool, resource, prompt)
            resource_name: Name of resource
            required_permission: Required permission
            ip_address: Client IP address
        """
        audit_log = AuditLog(
            timestamp=datetime.utcnow(),
            request_id=request_id,
            user=auth_context.user if auth_context else "anonymous",
            parameters={
                "event_type": "authorization_failure",
                "resource_type": resource_type,
                "resource_name": resource_name,
                "required_permission": required_permission,
            },
            result="failure",
            error="Insufficient permissions",
            ip_address=ip_address,
        )
        self.log_event(audit_log)


# Global audit logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger(
    audit_file: Optional[Path] = None,
    log_to_main: bool = True,
) -> AuditLogger:
    """Get or create global audit logger instance.

    Args:
        audit_file: Path to audit log file
        log_to_main: Whether to log to main logger

    Returns:
        AuditLogger instance
    """
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger(audit_file=audit_file, log_to_main=log_to_main)
    return _audit_logger
