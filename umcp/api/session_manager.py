"""Session manager for MCP streamable HTTP transport."""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from umcp.core.models import AuthContext
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class MCPSession:
    """Represents an MCP client session."""

    def __init__(self, session_id: str, auth_context: Optional[AuthContext] = None):
        """Initialize session.

        Args:
            session_id: Unique session identifier
            auth_context: Authentication context for this session
        """
        self.session_id = session_id
        self.auth_context = auth_context
        self.created_at = datetime.utcnow()
        self.last_activity = datetime.utcnow()
        self.event_queue: asyncio.Queue = asyncio.Queue()
        self.next_event_id = 1
        self.event_history: Dict[int, Dict[str, Any]] = {}
        self.max_history = 100  # Keep last 100 events for replay

    def update_activity(self) -> None:
        """Update last activity timestamp."""
        self.last_activity = datetime.utcnow()

    async def queue_event(self, event: Dict[str, Any]) -> int:
        """Queue an event for SSE streaming.

        Args:
            event: Event data to queue

        Returns:
            Event ID assigned to this event
        """
        event_id = self.next_event_id
        self.next_event_id += 1

        # Store in history for replay
        self.event_history[event_id] = event

        # Trim history if too large
        if len(self.event_history) > self.max_history:
            oldest_id = min(self.event_history.keys())
            del self.event_history[oldest_id]

        # Queue for streaming
        await self.event_queue.put((event_id, event))
        return event_id

    def get_events_since(self, last_event_id: int) -> list[tuple[int, Dict[str, Any]]]:
        """Get events since a specific event ID for resumability.

        Args:
            last_event_id: Last event ID received by client

        Returns:
            List of (event_id, event) tuples since last_event_id
        """
        return [
            (eid, event)
            for eid, event in sorted(self.event_history.items())
            if eid > last_event_id
        ]

    def is_expired(self, timeout_seconds: int = 3600) -> bool:
        """Check if session has expired.

        Args:
            timeout_seconds: Session timeout in seconds

        Returns:
            True if session has expired
        """
        expiry = self.last_activity + timedelta(seconds=timeout_seconds)
        return datetime.utcnow() > expiry


class SessionManager:
    """Manages MCP client sessions."""

    def __init__(self, session_timeout: int = 3600):
        """Initialize session manager.

        Args:
            session_timeout: Session timeout in seconds (default 1 hour)
        """
        self.sessions: Dict[str, MCPSession] = {}
        self.session_timeout = session_timeout
        self._cleanup_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start session manager and cleanup task."""
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("Session manager started")

    async def stop(self) -> None:
        """Stop session manager."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        logger.info("Session manager stopped")

    def create_session(
        self, auth_context: Optional[AuthContext] = None
    ) -> MCPSession:
        """Create a new session.

        Args:
            auth_context: Authentication context for session

        Returns:
            New MCPSession instance
        """
        session_id = str(uuid.uuid4())
        session = MCPSession(session_id, auth_context)
        self.sessions[session_id] = session
        logger.info(f"Created session: {session_id}")
        return session

    def get_session(self, session_id: str) -> Optional[MCPSession]:
        """Get session by ID.

        Args:
            session_id: Session identifier

        Returns:
            MCPSession if found, None otherwise
        """
        session = self.sessions.get(session_id)
        if session:
            session.update_activity()
        return session

    def terminate_session(self, session_id: str) -> bool:
        """Terminate a session.

        Args:
            session_id: Session identifier

        Returns:
            True if session was terminated, False if not found
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Terminated session: {session_id}")
            return True
        return False

    async def _cleanup_loop(self) -> None:
        """Periodically clean up expired sessions."""
        while True:
            try:
                await asyncio.sleep(300)  # Check every 5 minutes
                self._cleanup_expired_sessions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in session cleanup: {e}")

    def _cleanup_expired_sessions(self) -> None:
        """Remove expired sessions."""
        expired = [
            sid
            for sid, session in self.sessions.items()
            if session.is_expired(self.session_timeout)
        ]

        for session_id in expired:
            del self.sessions[session_id]
            logger.info(f"Cleaned up expired session: {session_id}")

        if expired:
            logger.info(f"Cleaned up {len(expired)} expired sessions")
