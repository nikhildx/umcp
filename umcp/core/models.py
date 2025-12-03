"""Core data models for UMCP using Pydantic."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TransportType(str, Enum):
    """Supported transport types."""

    STDIO = "stdio"
    HTTP = "http"
    SSE = "sse"


class AuthType(str, Enum):
    """Supported authentication types."""

    NONE = "none"
    API_KEY = "api_key"
    JWT = "jwt"


class ToolRequest(BaseModel):
    """MCP tool request model."""

    tool_name: str = Field(..., description="Name of the tool to execute")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Tool parameters")
    request_id: Optional[str] = Field(None, description="Unique request identifier")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "tool_name": "get_disk_usage",
                "parameters": {"human_readable": True},
                "request_id": "req_123",
            }
        }
    )


class ToolResponse(BaseModel):
    """MCP tool response model."""

    success: bool = Field(..., description="Whether the operation succeeded")
    result: Optional[Any] = Field(None, description="Tool execution result")
    error: Optional[str] = Field(None, description="Error message if failed")
    error_code: Optional[str] = Field(None, description="Machine-readable error code")
    details: Optional[dict[str, Any]] = Field(None, description="Additional error details")
    request_id: Optional[str] = Field(None, description="Request identifier")
    execution_time_ms: Optional[int] = Field(None, description="Execution time in milliseconds")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "result": {"filesystems": [{"device": "/dev/sda1", "mount_point": "/"}]},
                "request_id": "req_123",
                "execution_time_ms": 45,
            }
        }
    )


class ResourceRequest(BaseModel):
    """MCP resource request model."""

    uri: str = Field(..., description="Resource URI")
    request_id: Optional[str] = Field(None, description="Unique request identifier")

    @field_validator("uri")
    @classmethod
    def validate_uri(cls, v: str) -> str:
        """Validate resource URI format.

        Args:
            v: URI to validate

        Returns:
            Validated URI

        Raises:
            ValueError: If URI format is invalid
        """
        if not v or "://" not in v:
            raise ValueError("URI must be in format 'scheme://path'")
        return v


class ResourceResponse(BaseModel):
    """MCP resource response model."""

    success: bool = Field(..., description="Whether the operation succeeded")
    content: Optional[str] = Field(None, description="Resource content")
    content_type: Optional[str] = Field(None, description="Content MIME type")
    error: Optional[str] = Field(None, description="Error message if failed")
    request_id: Optional[str] = Field(None, description="Request identifier")


class PromptRequest(BaseModel):
    """MCP prompt request model."""

    prompt_name: str = Field(..., description="Name of the prompt template")
    parameters: dict[str, Any] = Field(
        default_factory=dict, description="Prompt template parameters"
    )
    request_id: Optional[str] = Field(None, description="Unique request identifier")


class PromptResponse(BaseModel):
    """MCP prompt response model."""

    success: bool = Field(..., description="Whether the operation succeeded")
    prompt: Optional[str] = Field(None, description="Generated prompt text")
    error: Optional[str] = Field(None, description="Error message if failed")
    request_id: Optional[str] = Field(None, description="Request identifier")


class AuthContext(BaseModel):
    """Authentication context for requests."""

    user: str = Field(..., description="Authenticated user identifier")
    roles: list[str] = Field(default_factory=list, description="User roles")
    permissions: list[str] = Field(default_factory=list, description="User permissions")
    auth_type: AuthType = Field(..., description="Authentication type used")
    authenticated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Authentication timestamp"
    )


class AuditLog(BaseModel):
    """Audit log entry model."""

    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: str
    user: str
    tool: Optional[str] = None
    resource: Optional[str] = None
    prompt: Optional[str] = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    result: str  # "success" or "failure"
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None
    ip_address: Optional[str] = None

    model_config = ConfigDict(
        json_encoders={datetime: lambda v: v.isoformat()}
    )


class ToolMetadata(BaseModel):
    """Metadata for MCP tool registration."""

    name: str = Field(..., description="Tool name")
    description: str = Field(..., description="Tool description")
    parameters: dict[str, Any] = Field(..., description="JSON schema for parameters")
    required_permissions: list[str] = Field(
        default_factory=list, description="Required permissions"
    )
    timeout: int = Field(default=30, description="Execution timeout in seconds")


class ResourceMetadata(BaseModel):
    """Metadata for MCP resource registration."""

    uri_pattern: str = Field(..., description="URI pattern (e.g., 'system://{type}')")
    description: str = Field(..., description="Resource description")
    content_type: str = Field(default="text/plain", description="Content MIME type")


class PromptMetadata(BaseModel):
    """Metadata for MCP prompt registration."""

    name: str = Field(..., description="Prompt name")
    description: str = Field(..., description="Prompt description")
    parameters: dict[str, Any] = Field(
        default_factory=dict, description="Template parameters schema"
    )


class CommandResult(BaseModel):
    """Result of command execution."""

    success: bool
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    execution_time_ms: int = 0

    @property
    def output(self) -> str:
        """Get combined output.

        Returns:
            Combined stdout and stderr
        """
        return self.stdout + self.stderr
