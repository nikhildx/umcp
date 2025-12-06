"""Configuration management for UMCP using Pydantic Settings."""

from pathlib import Path
from typing import Literal, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from umcp.core.models import AuthType, TransportType


class TransportSettings(BaseSettings):
    """Transport configuration."""

    stdio_enabled: bool = Field(default=True, description="Enable stdio transport")
    http_enabled: bool = Field(default=False, description="Enable HTTP transport")
    http_host: str = Field(default="127.0.0.1", description="HTTP server host")
    http_port: int = Field(default=8000, description="HTTP server port", ge=1, le=65535)
    sse_enabled: bool = Field(default=False, description="Enable SSE transport")
    sse_path: str = Field(default="/sse", description="SSE endpoint path")
    openapi_path: str = Field(default="/openapi.json", description="OpenAPI spec path")
    docs_path: str = Field(default="/docs", description="API documentation path")


class SecuritySettings(BaseSettings):
    """Security configuration."""

    auth_type: AuthType = Field(default=AuthType.NONE, description="Authentication type")
    jwt_secret: Optional[str] = Field(default=None, description="JWT secret key")
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_expiration: int = Field(default=3600, description="JWT expiration in seconds", ge=60)
    api_keys_file: Optional[Path] = Field(
        default=None, description="Path to API keys configuration"
    )
    rate_limiting_enabled: bool = Field(default=False, description="Enable rate limiting")
    rate_limit_per_minute: int = Field(
        default=60, description="Requests per minute limit", ge=1
    )
    tls_enabled: bool = Field(default=False, description="Enable TLS")
    tls_cert_file: Optional[Path] = Field(default=None, description="TLS certificate file")
    tls_key_file: Optional[Path] = Field(default=None, description="TLS private key file")

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, v: Optional[str], info) -> Optional[str]:  # type: ignore
        """Validate JWT secret is provided when using JWT auth.

        Args:
            v: JWT secret value
            info: Validation info

        Returns:
            Validated secret

        Raises:
            ValueError: If JWT auth is enabled but secret is missing
        """
        if info.data.get("auth_type") == AuthType.JWT and not v:
            raise ValueError("jwt_secret is required when auth_type is 'jwt'")
        return v


class WhitelistSettings(BaseSettings):
    """Whitelist configuration."""

    config_file: Path = Field(
        default=Path("config/whitelist.yaml"), description="Whitelist config file path"
    )
    reload_interval: int = Field(
        default=300, description="Config reload interval in seconds", ge=0
    )


class LoggingSettings(BaseSettings):
    """Logging configuration."""

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO", description="Log level"
    )
    format: Literal["json", "text"] = Field(default="text", description="Log format")
    output: Literal["stdout", "file", "both"] = Field(default="stdout", description="Log output")
    file_path: Optional[Path] = Field(default=None, description="Log file path")
    audit_file: Optional[Path] = Field(default=None, description="Audit log file path")
    max_size_mb: int = Field(default=100, description="Max log file size in MB", ge=1)
    backup_count: int = Field(default=5, description="Number of backup files", ge=0)

    @field_validator("file_path")
    @classmethod
    def validate_file_path(cls, v: Optional[Path], info) -> Optional[Path]:  # type: ignore
        """Validate file path is provided when logging to file.

        Args:
            v: File path value
            info: Validation info

        Returns:
            Validated path

        Raises:
            ValueError: If file output is enabled but path is missing
        """
        output = info.data.get("output")
        if output in ("file", "both") and not v:
            raise ValueError("file_path is required when output includes 'file'")
        return v


class PerformanceSettings(BaseSettings):
    """Performance configuration."""

    max_concurrent_requests: int = Field(
        default=20, description="Maximum concurrent requests", ge=1
    )
    command_timeout: int = Field(
        default=30, description="Command execution timeout in seconds", ge=1
    )
    max_output_size: int = Field(
        default=1048576, description="Maximum command output size in bytes", ge=1024
    )


class FeatureSettings(BaseSettings):
    """Feature flags configuration."""

    hot_reload: bool = Field(default=False, description="Enable hot config reload")
    metrics: bool = Field(default=False, description="Enable metrics collection")
    health_check: bool = Field(default=True, description="Enable health check endpoint")


class Settings(BaseSettings):
    """Main application settings."""

    model_config = SettingsConfigDict(
        env_prefix="UMCP_",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore",
        env_file=".env",  # Load from .env file
        env_file_encoding="utf-8",
    )

    # Server settings
    name: str = Field(default="Ubuntu OS MCP Server", description="Server name")
    version: str = Field(default="0.1.0", description="Server version")
    environment: Literal["development", "staging", "production"] = Field(
        default="development", description="Environment"
    )

    # Nested settings
    transport: TransportSettings = Field(default_factory=TransportSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    whitelist: WhitelistSettings = Field(default_factory=WhitelistSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    performance: PerformanceSettings = Field(default_factory=PerformanceSettings)
    features: FeatureSettings = Field(default_factory=FeatureSettings)

    @classmethod
    def from_yaml(cls, config_file: Path) -> "Settings":
        """Load settings from YAML file and merge with environment variables.
        
        Priority (highest to lowest):
        1. Environment variables
        2. YAML configuration
        3. Default values

        Args:
            config_file: Path to YAML configuration file

        Returns:
            Settings instance with merged configuration

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If YAML is invalid
        """
        import yaml
        import os

        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_file}")

        with open(config_file) as f:
            config_data = yaml.safe_load(f) or {}

        # First, create Settings from environment variables only
        # This loads all env vars with the UMCP_ prefix
        settings = cls()
        
        # Now overlay YAML values ONLY where env vars are not set
        # Check each nested setting and only apply YAML if env var doesn't exist
        
        # Server metadata
        if "server" in config_data:
            server_data = config_data["server"]
            if "name" in server_data and not os.getenv("UMCP_NAME"):
                settings.name = server_data["name"]
            if "version" in server_data and not os.getenv("UMCP_VERSION"):
                settings.version = server_data["version"]
            if "environment" in server_data and not os.getenv("UMCP_ENVIRONMENT"):
                settings.environment = server_data["environment"]
        
        # Transport settings
        transport_data = config_data.get("transports") or config_data.get("transport")
        if transport_data:
            if "stdio_enabled" in transport_data and not os.getenv("UMCP_TRANSPORT__STDIO_ENABLED"):
                settings.transport.stdio_enabled = transport_data["stdio_enabled"]
            if "http_enabled" in transport_data and not os.getenv("UMCP_TRANSPORT__HTTP_ENABLED"):
                settings.transport.http_enabled = transport_data["http_enabled"]
            if "http_host" in transport_data and not os.getenv("UMCP_TRANSPORT__HTTP_HOST"):
                settings.transport.http_host = transport_data["http_host"]
            if "http_port" in transport_data and not os.getenv("UMCP_TRANSPORT__HTTP_PORT"):
                settings.transport.http_port = transport_data["http_port"]
            if "sse_enabled" in transport_data and not os.getenv("UMCP_TRANSPORT__SSE_ENABLED"):
                settings.transport.sse_enabled = transport_data["sse_enabled"]
            if "sse_path" in transport_data and not os.getenv("UMCP_TRANSPORT__SSE_PATH"):
                settings.transport.sse_path = transport_data["sse_path"]
            if "openapi_path" in transport_data and not os.getenv("UMCP_TRANSPORT__OPENAPI_PATH"):
                settings.transport.openapi_path = transport_data["openapi_path"]
            if "docs_path" in transport_data and not os.getenv("UMCP_TRANSPORT__DOCS_PATH"):
                settings.transport.docs_path = transport_data["docs_path"]
        
        # Apply other sections similarly (security, whitelist, logging, etc.)
        # Need to handle Path conversion properly
        from pathlib import Path as PathType
        
        if "security" in config_data:
            sec_data = config_data["security"]
            for key, value in sec_data.items():
                env_key = f"UMCP_SECURITY__{key.upper()}"
                if not os.getenv(env_key):
                    # Convert paths
                    if key in ["api_keys_file", "tls_cert_file", "tls_key_file"] and value is not None:
                        value = PathType(value)
                    setattr(settings.security, key, value)
        
        if "whitelist" in config_data:
            wl_data = config_data["whitelist"]
            for key, value in wl_data.items():
                env_key = f"UMCP_WHITELIST__{key.upper()}"
                if not os.getenv(env_key):
                    # Convert paths
                    if key == "config_file" and value is not None:
                        value = PathType(value)
                    setattr(settings.whitelist, key, value)
        
        if "logging" in config_data:
            log_data = config_data["logging"]
            for key, value in log_data.items():
                env_key = f"UMCP_LOGGING__{key.upper()}"
                if not os.getenv(env_key):
                    # Convert paths
                    if key in ["file_path", "audit_file"] and value is not None:
                        value = PathType(value)
                    setattr(settings.logging, key, value)
        
        if "performance" in config_data:
            perf_data = config_data["performance"]
            for key, value in perf_data.items():
                env_key = f"UMCP_PERFORMANCE__{key.upper()}"
                if not os.getenv(env_key):
                    setattr(settings.performance, key, value)
        
        if "features" in config_data:
            feat_data = config_data["features"]
            for key, value in feat_data.items():
                env_key = f"UMCP_FEATURES__{key.upper()}"
                if not os.getenv(env_key):
                    setattr(settings.features, key, value)
        
        return settings

    def validate_config(self) -> None:
        """Validate configuration consistency.

        Raises:
            ValueError: If configuration is invalid
        """
        # Validate TLS settings
        if self.security.tls_enabled:
            if not self.security.tls_cert_file or not self.security.tls_key_file:
                raise ValueError("TLS cert and key files required when TLS is enabled")
            if not self.security.tls_cert_file.exists():
                raise ValueError(f"TLS cert file not found: {self.security.tls_cert_file}")
            if not self.security.tls_key_file.exists():
                raise ValueError(f"TLS key file not found: {self.security.tls_key_file}")

        # Validate whitelist config exists
        if not self.whitelist.config_file.exists():
            raise ValueError(f"Whitelist config file not found: {self.whitelist.config_file}")

        # Validate at least one transport is enabled
        if not any(
            [
                self.transport.stdio_enabled,
                self.transport.http_enabled,
                self.transport.sse_enabled,
            ]
        ):
            raise ValueError("At least one transport must be enabled")
