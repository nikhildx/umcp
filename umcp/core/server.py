"""Core MCP Server orchestrator."""

import asyncio
import signal
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Header

from umcp.api.routes import ApiRoutes
from umcp.core.config import Settings
from umcp.handlers.prompts import PromptsHandler
from umcp.handlers.resources import ResourcesHandler
from umcp.handlers.tools import ToolsHandler
from umcp.security.audit import AuditLogger
from umcp.security.auth import AuthenticationHandler
from umcp.security.authorization import AuthorizationManager
from umcp.security.whitelist import WhitelistManager
from umcp.services.filesystem import FilesystemService
from umcp.services.git import GitService
from umcp.services.network import NetworkService
from umcp.services.package import PackageService
from umcp.services.process import ProcessService
from umcp.services.service import ServiceManager
from umcp.services.system import SystemService
from umcp.transports.http import HttpTransport
from umcp.transports.stdio import StdioTransport
from umcp.utils.executor import CommandExecutor
from umcp.utils.logger import get_logger, setup_logging

logger = get_logger(__name__)


class MCPServer:
    """Main MCP Server orchestrator."""

    def __init__(self, config: Settings) -> None:
        """Initialize MCP server.

        Args:
            config: Server configuration
        """
        self.config = config
        self.running = False

        # Initialize components
        self._init_logging()
        self._init_security()
        self._init_services()
        self._init_handlers()
        self._init_transports()

    def _init_logging(self) -> None:
        """Initialize logging."""
        setup_logging(
            level=self.config.logging.level,
            format_type=self.config.logging.format,
            output=self.config.logging.output,
            file_path=self.config.logging.file_path,
        )
        logger.info("Logging initialized")

    def _init_security(self) -> None:
        """Initialize security components."""
        # Whitelist manager
        whitelist_path = self.config.whitelist.config_file
        self.whitelist_manager = WhitelistManager(whitelist_path)

        # Authentication handler
        self.auth_handler = AuthenticationHandler(
            auth_type=self.config.security.auth_type,
            jwt_secret=self.config.security.jwt_secret,
            jwt_algorithm=self.config.security.jwt_algorithm,
            jwt_expiration=self.config.security.jwt_expiration,
            api_keys_file=Path(self.config.security.api_keys_file)
            if self.config.security.api_keys_file
            else None,
        )

        # Authorization manager
        self.authz_manager = AuthorizationManager()

        # Audit logger
        audit_file = self.config.logging.audit_file or "logs/audit.log"
        self.audit_logger = AuditLogger(
            audit_file=audit_file,
            log_to_main=True,
        )

        logger.info("Security components initialized")

    def _init_services(self) -> None:
        """Initialize service layer."""
        # Command executor
        self.executor = CommandExecutor(
            timeout=self.config.performance.command_timeout,
            max_output_size=self.config.performance.max_output_size,
        )

        # Services
        self.fs_service = FilesystemService(self.executor, self.whitelist_manager)
        self.process_service = ProcessService(self.executor)
        self.system_service = SystemService(self.executor)
        self.network_service = NetworkService(self.executor)
        self.package_service = PackageService(self.executor, self.whitelist_manager)
        self.git_service = GitService(self.executor, self.whitelist_manager)
        self.service_manager = ServiceManager(self.executor, self.whitelist_manager)

        logger.info("Services initialized")

    def _init_handlers(self) -> None:
        """Initialize MCP handlers."""
        # Tools handler
        self.tools_handler = ToolsHandler(
            filesystem_service=self.fs_service,
            process_service=self.process_service,
            system_service=self.system_service,
            network_service=self.network_service,
            package_service=self.package_service,
            git_service=self.git_service,
            service_manager=self.service_manager,
            authorization_manager=self.authz_manager,
            audit_logger=self.audit_logger,
        )

        # Resources handler
        config_dir = Path("config")
        self.resources_handler = ResourcesHandler(
            filesystem_service=self.fs_service,
            system_service=self.system_service,
            whitelist_manager=self.whitelist_manager,
            authorization_manager=self.authz_manager,
            audit_logger=self.audit_logger,
            config_dir=config_dir,
        )

        # Prompts handler
        prompts_dir = Path("umcp/prompts")
        self.prompts_handler = PromptsHandler(
            prompts_dir=prompts_dir,
            audit_logger=self.audit_logger,
        )

        logger.info("Handlers initialized")

    def _init_transports(self) -> None:
        """Initialize transports."""
        self.transports = []

        # Stdio transport
        if self.config.transport.stdio_enabled:
            from umcp.transports.base import TransportConfig

            stdio_config = TransportConfig()
            self.stdio_transport = StdioTransport(stdio_config)
            # Wire up handlers for stdio transport
            self.stdio_transport.set_handlers(
                self.tools_handler,
                self.resources_handler,
                self.prompts_handler,
            )
            self.transports.append(("stdio", self.stdio_transport))
            logger.info("Stdio transport configured")

        # HTTP transport
        if self.config.transport.http_enabled:
            from umcp.transports.base import TransportConfig

            http_config = TransportConfig(
                host=self.config.transport.http_host,
                port=self.config.transport.http_port,
            )

            # Create FastAPI app
            self.app = FastAPI(
                title="Ubuntu OS MCP Server",
                description="Model Context Protocol server for Ubuntu system operations",
                version="0.1.0",
            )

            # Add rate limiting if enabled
            if self.config.security.rate_limiting_enabled:
                from slowapi import Limiter, _rate_limit_exceeded_handler
                from slowapi.util import get_remote_address
                from slowapi.errors import RateLimitExceeded
                
                limiter = Limiter(key_func=get_remote_address)
                self.app.state.limiter = limiter
                self.app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
                logger.info("Rate limiting enabled")

            # Register API routes
            from fastapi import APIRouter

            api_router = APIRouter(prefix="/api/v1")
            api_routes = ApiRoutes(
                auth_handler=self.auth_handler,
                tools_handler=self.tools_handler,
                resources_handler=self.resources_handler,
                prompts_handler=self.prompts_handler,
            )
            api_routes.register_routes(api_router)
            self.app.include_router(api_router)

            # Register MCP streamable HTTP endpoint
            from umcp.api.mcp_routes import MCPStreamableHTTP
            from fastapi.security import HTTPBearer, APIKeyHeader

            self.mcp_handler = MCPStreamableHTTP(
                auth_handler=self.auth_handler,
                tools_handler=self.tools_handler,
                resources_handler=self.resources_handler,
                prompts_handler=self.prompts_handler,
            )

            # MCP endpoint - POST for JSON-RPC, GET for SSE
            @self.app.post("/mcp")
            async def mcp_post(
                request: Request,
                session_id: str | None = Header(None, alias="Mcp-Session-Id"),
                api_key: str | None = Header(None, alias="X-API-Key"),
                authorization: str | None = Header(None),
            ):
                """MCP streamable HTTP endpoint (JSON-RPC over POST)."""
                bearer_token = None
                if authorization and authorization.startswith("Bearer "):
                    bearer_token = authorization[7:]

                return await self.mcp_handler.handle_post(
                    request, session_id, api_key, bearer_token
                )

            @self.app.get("/mcp")
            async def mcp_get(
                session_id: str | None = Header(None, alias="Mcp-Session-Id"),
                last_event_id: str | None = Header(None, alias="Last-Event-ID"),
            ):
                """MCP streamable HTTP endpoint (SSE over GET)."""
                return await self.mcp_handler.handle_get(session_id, last_event_id)

            logger.info("MCP streamable HTTP endpoint registered at /mcp")

            # Health check
            @self.app.get("/health")
            async def health():
                return {"status": "healthy", "version": "0.1.0"}

            # Metrics endpoint (if metrics enabled)
            if self.config.features.metrics:
                @self.app.get("/metrics")
                async def metrics():
                    """Get Prometheus metrics."""
                    from fastapi.responses import Response
                    from umcp.monitoring import get_metrics, get_content_type
                    
                    return Response(
                        content=get_metrics(),
                        media_type=get_content_type(),
                    )
                logger.info("Metrics endpoint enabled at /metrics")

            self.http_transport = HttpTransport(http_config, self.app)
            self.transports.append(("http", self.http_transport))
            logger.info(f"HTTP transport configured on {http_config.host}:{http_config.port}")

        # SSE transport
        if self.config.transport.sse_enabled:
            from umcp.transports.base import TransportConfig
            from umcp.transports.sse import SseTransport

            sse_config = TransportConfig(
                host=self.config.transport.http_host,
                port=self.config.transport.http_port,
            )
            self.sse_transport = SseTransport(sse_config)
            # Wire up handlers for SSE transport
            self.sse_transport.set_handlers(
                self.tools_handler,
                self.resources_handler,
                self.prompts_handler,
            )
            self.transports.append(("sse", self.sse_transport))
            logger.info("SSE transport configured")

    async def start(self) -> None:
        """Start the MCP server."""
        logger.info("Starting MCP Server")
        self.running = True

        # Start MCP handler if HTTP is enabled
        if hasattr(self, 'mcp_handler'):
            await self.mcp_handler.start()

        # Start all transports
        for name, transport in self.transports:
            await transport.start()
            logger.info(f"Started {name} transport")

        # If HTTP transport is enabled, run it
        if self.config.transport.http_enabled:
            await self.http_transport.serve()

    async def stop(self) -> None:
        """Stop the MCP server."""
        logger.info("Stopping MCP Server")
        self.running = False

        # Stop MCP handler if exists
        if hasattr(self, 'mcp_handler'):
            await self.mcp_handler.stop()

        # Stop all transports
        for name, transport in self.transports:
            await transport.stop()
            logger.info(f"Stopped {name} transport")

    def run(self) -> None:
        """Run the server (blocking)."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # Handle shutdown signals
        def signal_handler(sig, frame):
            logger.info(f"Received signal {sig}, shutting down...")
            loop.create_task(self.stop())

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        try:
            loop.run_until_complete(self.start())
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
        finally:
            loop.run_until_complete(self.stop())
            loop.close()
