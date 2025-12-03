"""Base transport abstraction."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Optional

from umcp.core.models import AuthContext
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class TransportConfig:
    """Transport configuration."""
    
    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = False
    workers: int = 1


class BaseTransport(ABC):
    """Abstract base class for MCP transports."""

    def __init__(self, config: TransportConfig) -> None:
        """Initialize transport.

        Args:
            config: Transport configuration
        """
        self.config = config
        self.running = False
        self._request_handler: Optional[Callable] = None

    @abstractmethod
    async def start(self) -> None:
        """Start the transport."""
        pass

    @abstractmethod
    async def stop(self) -> None:
        """Stop the transport."""
        pass

    def set_request_handler(self, handler: Callable) -> None:
        """Set handler for incoming requests.

        Args:
            handler: Async function to handle requests
        """
        self._request_handler = handler

    async def handle_request(
        self,
        request: Any,
        auth_context: Optional[AuthContext] = None,
    ) -> Any:
        """Process an incoming request.

        Args:
            request: Request object
            auth_context: Authentication context

        Returns:
            Response object
        """
        if not self._request_handler:
            logger.error("No request handler set")
            raise RuntimeError("No request handler set")

        return await self._request_handler(request, auth_context)
