"""HTTP transport implementation."""

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from umcp.transports.base import BaseTransport, TransportConfig
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class HttpTransport(BaseTransport):
    """Transport for HTTP/REST."""

    def __init__(self, config: TransportConfig, app: FastAPI) -> None:
        """Initialize HTTP transport.

        Args:
            config: Transport configuration
            app: FastAPI application instance
        """
        super().__init__(config)
        self.app = app
        self._server: uvicorn.Server | None = None

    async def start(self) -> None:
        """Start HTTP transport."""
        logger.info(f"Starting HTTP transport on {self.config.host}:{self.config.port}")
        self.running = True

        config = uvicorn.Config(
            app=self.app,
            host=self.config.host,
            port=self.config.port,
            log_level="info" if self.config.debug else "warning",
            workers=self.config.workers,
        )
        self._server = uvicorn.Server(config)
        
        # Run server in background task if needed, or caller awaits serve()
        # For this architecture, we'll assume run() is called by the orchestrator
        # But here we provide the setup.

    async def serve(self) -> None:
        """Run the uvicorn server (blocking)."""
        if self._server:
            await self._server.serve()

    async def stop(self) -> None:
        """Stop HTTP transport."""
        logger.info("Stopping HTTP transport")
        self.running = False
        if self._server:
            self._server.should_exit = True
