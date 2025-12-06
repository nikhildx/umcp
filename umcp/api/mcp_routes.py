"""MCP streamable HTTP transport implementation."""

import asyncio
import json
from typing import Any, Dict, List, Optional, Union

from fastapi import Header, HTTPException, Request
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

from umcp.api.jsonrpc import (
    JSONRPCBatch,
    JSONRPCError,
    JSONRPCErrorCode,
    JSONRPCParser,
    JSONRPCRequest,
    JSONRPCResponse,
)
from umcp.api.session_manager import MCPSession, SessionManager
from umcp.core.models import (
    AuthContext,
    PromptRequest,
    ResourceRequest,
    ToolRequest,
)
from umcp.handlers.prompts import PromptsHandler
from umcp.handlers.resources import ResourcesHandler
from umcp.handlers.tools import ToolsHandler
from umcp.security.auth import AuthenticationHandler
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class MCPStreamableHTTP:
    """MCP streamable HTTP transport handler."""

    def __init__(
        self,
        auth_handler: AuthenticationHandler,
        tools_handler: ToolsHandler,
        resources_handler: ResourcesHandler,
        prompts_handler: PromptsHandler,
    ):
        """Initialize MCP streamable HTTP handler.

        Args:
            auth_handler: Authentication handler
            tools_handler: Tools handler
            resources_handler: Resources handler
            prompts_handler: Prompts handler
        """
        self.auth = auth_handler
        self.tools = tools_handler
        self.resources = resources_handler
        self.prompts = prompts_handler
        self.session_manager = SessionManager()

    async def start(self) -> None:
        """Start the MCP handler."""
        await self.session_manager.start()
        logger.info("MCP streamable HTTP handler started")

    async def stop(self) -> None:
        """Stop the MCP handler."""
        await self.session_manager.stop()
        logger.info("MCP streamable HTTP handler stopped")

    async def handle_post(
        self,
        request: Request,
        session_id: Optional[str] = None,
        api_key: Optional[str] = None,
        bearer_token: Optional[str] = None,
    ) -> JSONResponse:
        """Handle HTTP POST request with JSON-RPC message(s).

        Args:
            request: FastAPI request
            session_id: Optional existing session ID
            api_key: Optional API key for authentication
            bearer_token: Optional bearer token for authentication

        Returns:
            JSON response with result(s)
        """
        try:
            # Parse request body
            body = await request.json()

            # Parse JSON-RPC message(s)
            parsed = JSONRPCParser.parse_request(body)

            # Get or create session
            session = await self._get_or_create_session(
                session_id, api_key, bearer_token
            )

            # Process request(s)
            if isinstance(parsed, JSONRPCBatch):
                responses = await self._process_batch(parsed.requests, session)
                response_data = JSONRPCParser.format_response(responses)
            else:
                response = await self._process_request(parsed, session)
                # Don't return response for notifications
                if parsed.is_notification():
                    return JSONResponse(content=None, status_code=204)
                response_data = JSONRPCParser.format_response(response)

            # Add session ID header
            headers = {"Mcp-Session-Id": session.session_id}

            return JSONResponse(content=response_data, headers=headers)

        except JSONRPCError as e:
            # JSON-RPC protocol error
            error_response = JSONRPCResponse.create_error(None, e.code, e.message, e.data)
            return JSONResponse(
                content=JSONRPCParser.format_response(error_response),
                status_code=200,  # JSON-RPC errors use 200 status
            )
        except Exception as e:
            logger.error(f"Unexpected error in MCP POST handler: {e}", exc_info=True)
            error_response = JSONRPCResponse.create_error(
                None,
                JSONRPCErrorCode.INTERNAL_ERROR.value,
                "Internal server error",
                str(e),
            )
            return JSONResponse(
                content=JSONRPCParser.format_response(error_response),
                status_code=500,
            )

    async def handle_get(
        self,
        session_id: Optional[str] = None,
        last_event_id: Optional[str] = None,
    ) -> EventSourceResponse:
        """Handle HTTP GET request for SSE streaming.

        Args:
            session_id: Session ID (required for SSE)
            last_event_id: Last event ID received (for resumability)

        Returns:
            SSE event stream
        """
        if not session_id:
            raise HTTPException(
                status_code=400,
                detail="Mcp-Session-Id header required for SSE connection",
            )

        session = self.session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        return EventSourceResponse(
            self._event_stream(session, last_event_id),
            headers={"X-Accel-Buffering": "no"},  # Disable nginx buffering
        )

    async def _get_or_create_session(
        self,
        session_id: Optional[str],
        api_key: Optional[str],
        bearer_token: Optional[str],
    ) -> MCPSession:
        """Get existing session or create new one.

        Args:
            session_id: Optional existing session ID
            api_key: Optional API key
            bearer_token: Optional bearer token

        Returns:
            MCPSession instance
        """
        # Try to get existing session
        if session_id:
            session = self.session_manager.get_session(session_id)
            if session:
                return session
            # Session not found, but ID was provided - this is an error
            raise JSONRPCError(
                JSONRPCErrorCode.INVALID_REQUEST.value,
                f"Session not found: {session_id}",
            )

        # Authenticate and create new session
        auth_context = None
        try:
            auth_context = self.auth.authenticate(
                token=bearer_token, api_key=api_key
            )
        except Exception as e:
            logger.warning(f"Authentication failed: {e}")
            # For MCP, we might allow unauthenticated sessions depending on config
            # For now, raise error
            raise JSONRPCError(
                JSONRPCErrorCode.INVALID_REQUEST.value,
                f"Authentication failed: {str(e)}",
            )

        return self.session_manager.create_session(auth_context)

    async def _process_batch(
        self, requests: List[JSONRPCRequest], session: MCPSession
    ) -> List[JSONRPCResponse]:
        """Process batch of JSON-RPC requests.

        Args:
            requests: List of requests
            session: MCP session

        Returns:
            List of responses (excluding notifications)
        """
        responses = []

        for req in requests:
            try:
                response = await self._process_request(req, session)
                # Only include response if not a notification
                if not req.is_notification():
                    responses.append(response)
            except Exception as e:
                logger.error(f"Error processing batch request {req.id}: {e}")
                responses.append(
                    JSONRPCParser.create_error_response(req.id, e)
                )

        return responses

    async def _process_request(
        self, request: JSONRPCRequest, session: MCPSession
    ) -> JSONRPCResponse:
        """Process single JSON-RPC request.

        Args:
            request: JSON-RPC request
            session: MCP session

        Returns:
            JSON-RPC response
        """
        try:
            method = request.method
            params = request.params or {}

            # Route to appropriate handler
            if method == "initialize":
                result = await self._handle_initialize(params, session)
            elif method == "ping":
                result = {"status": "pong"}
            elif method == "tools/list":
                result = await self._handle_tools_list(session)
            elif method == "tools/call":
                result = await self._handle_tool_call(params, session)
            elif method == "resources/list":
                result = await self._handle_resources_list(session)
            elif method == "resources/read":
                result = await self._handle_resource_read(params, session)
            elif method == "prompts/list":
                result = await self._handle_prompts_list(session)
            elif method == "prompts/get":
                result = await self._handle_prompt_get(params, session)
            else:
                raise JSONRPCError(
                    JSONRPCErrorCode.METHOD_NOT_FOUND.value,
                    f"Method not found: {method}",
                )

            return JSONRPCResponse.create_success(request.id, result)

        except JSONRPCError:
            raise
        except Exception as e:
            logger.error(f"Error processing request {request.id}: {e}", exc_info=True)
            raise JSONRPCError(
                JSONRPCErrorCode.INTERNAL_ERROR.value,
                str(e),
            )

    async def _handle_initialize(
        self, params: Dict[str, Any], session: MCPSession
    ) -> Dict[str, Any]:
        """Handle initialize method.

        Args:
            params: Initialize parameters
            session: MCP session

        Returns:
            Server capabilities and info
        """
        return {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {"streaming": True},
                "resources": {"subscribe": False},
                "prompts": {},
                "logging": {},
            },
            "serverInfo": {
                "name": "UMCP",
                "version": "0.1.0",
            },
        }

    async def _handle_tools_list(self, session: MCPSession) -> Dict[str, Any]:
        """Handle tools/list method.

        Args:
            session: MCP session

        Returns:
            List of available tools
        """
        tools = self.tools.registry.list_tools()
        return {
            "tools": [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "inputSchema": tool.parameters,
                }
                for tool in tools
            ]
        }

    async def _handle_tool_call(
        self, params: Dict[str, Any], session: MCPSession
    ) -> Dict[str, Any]:
        """Handle tools/call method.

        Args:
            params: Tool call parameters
            session: MCP session

        Returns:
            Tool execution result
        """
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        if not tool_name:
            raise JSONRPCError(
                JSONRPCErrorCode.INVALID_PARAMS.value,
                "Missing required parameter: name",
            )

        # Filter out 'name' and 'tool_name' from arguments if present
        # (they're metadata, not tool parameters)
        filtered_arguments = {
            k: v for k, v in arguments.items() 
            if k not in ("name", "tool_name")
        }

        request = ToolRequest(tool_name=tool_name, parameters=filtered_arguments)
        response = await self.tools.execute_tool(request, session.auth_context)

        if not response.success:
            raise JSONRPCError(
                JSONRPCErrorCode.INTERNAL_ERROR.value,
                response.error or "Tool execution failed",
            )

        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(response.result, indent=2),
                }
            ]
        }

    async def _handle_resources_list(self, session: MCPSession) -> Dict[str, Any]:
        """Handle resources/list method.

        Args:
            session: MCP session

        Returns:
            List of available resources
        """
        resources = self.resources.list_resources()
        return {"resources": resources}

    async def _handle_resource_read(
        self, params: Dict[str, Any], session: MCPSession
    ) -> Dict[str, Any]:
        """Handle resources/read method.

        Args:
            params: Resource read parameters
            session: MCP session

        Returns:
            Resource content
        """
        uri = params.get("uri")
        if not uri:
            raise JSONRPCError(
                JSONRPCErrorCode.INVALID_PARAMS.value,
                "Missing required parameter: uri",
            )

        request = ResourceRequest(uri=uri)
        response = await self.resources.get_resource(request, session.auth_context)

        if not response.success:
            raise JSONRPCError(
                JSONRPCErrorCode.INTERNAL_ERROR.value,
                response.error or "Resource read failed",
            )

        return {
            "contents": [
                {
                    "uri": uri,
                    "mimeType": response.content_type or "text/plain",
                    "text": response.content,
                }
            ]
        }

    async def _handle_prompts_list(self, session: MCPSession) -> Dict[str, Any]:
        """Handle prompts/list method.

        Args:
            session: MCP session

        Returns:
            List of available prompts
        """
        prompts = self.prompts.list_prompts()
        return {"prompts": prompts}

    async def _handle_prompt_get(
        self, params: Dict[str, Any], session: MCPSession
    ) -> Dict[str, Any]:
        """Handle prompts/get method.

        Args:
            params: Prompt get parameters
            session: MCP session

        Returns:
            Prompt content
        """
        name = params.get("name")
        arguments = params.get("arguments", {})

        if not name:
            raise JSONRPCError(
                JSONRPCErrorCode.INVALID_PARAMS.value,
                "Missing required parameter: name",
            )

        request = PromptRequest(prompt_name=name, parameters=arguments)
        response = await self.prompts.get_prompt(request, session.auth_context)

        if not response.success:
            raise JSONRPCError(
                JSONRPCErrorCode.INTERNAL_ERROR.value,
                response.error or "Prompt get failed",
            )

        return {
            "description": f"Prompt: {name}",
            "messages": [
                {
                    "role": "user",
                    "content": {
                        "type": "text",
                        "text": response.prompt,
                    },
                }
            ],
        }

    async def _event_stream(
        self, session: MCPSession, last_event_id: Optional[str]
    ):
        """Generate SSE event stream for a session.

        Args:
            session: MCP session
            last_event_id: Last event ID received by client (for resumability)

        Yields:
            SSE events
        """
        try:
            # Replay missed events if resuming
            if last_event_id:
                try:
                    last_id = int(last_event_id)
                    missed_events = session.get_events_since(last_id)
                    for event_id, event in missed_events:
                        yield {
                            "id": str(event_id),
                            "event": "message",
                            "data": json.dumps(event),
                        }
                    logger.info(f"Replayed {len(missed_events)} missed events")
                except ValueError:
                    logger.warning(f"Invalid Last-Event-ID: {last_event_id}")

            # Stream new events
            while True:
                try:
                    # Wait for next event with timeout
                    event_id, event = await asyncio.wait_for(
                        session.event_queue.get(), timeout=30.0
                    )

                    yield {
                        "id": str(event_id),
                        "event": "message",
                        "data": json.dumps(event),
                    }

                except asyncio.TimeoutError:
                    # Send keepalive comment
                    yield {"comment": "keepalive"}

        except asyncio.CancelledError:
            logger.info(f"SSE stream cancelled for session {session.session_id}")
        except Exception as e:
            logger.error(f"Error in SSE stream: {e}", exc_info=True)
