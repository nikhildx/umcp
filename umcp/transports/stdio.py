"""Stdio transport implementation."""

import asyncio
import json
import sys
from typing import Any, Optional

from umcp.core.models import AuthContext, ToolRequest
from umcp.transports.base import BaseTransport, TransportConfig
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class StdioTransport(BaseTransport):
    """Transport for JSON-RPC over stdio."""

    def __init__(self, config: TransportConfig) -> None:
        """Initialize stdio transport.

        Args:
            config: Transport configuration
        """
        super().__init__(config)
        self._server_task: Optional[asyncio.Task] = None
        self._tools_handler = None
        self._resources_handler = None
        self._prompts_handler = None

    def set_handlers(self, tools_handler, resources_handler, prompts_handler) -> None:
        """Set MCP handlers for processing requests.
        
        Args:
            tools_handler: Tools handler instance
            resources_handler: Resources handler instance
            prompts_handler: Prompts handler instance
        """
        self._tools_handler = tools_handler
        self._resources_handler = resources_handler
        self._prompts_handler = prompts_handler

    async def start(self) -> None:
        """Start stdio transport."""
        logger.info("Starting Stdio transport")
        self.running = True
        
        # Stdio transport runs in the main event loop
        # The actual message processing happens in run_loop()
        pass

    async def stop(self) -> None:
        """Stop stdio transport."""
        logger.info("Stopping Stdio transport")
        self.running = False
        if self._server_task:
            self._server_task.cancel()
            try:
                await self._server_task
            except asyncio.CancelledError:
                pass

    async def run_loop(self) -> None:
        """Run the stdio server loop.
        
        Reads JSON-RPC requests from stdin and writes responses to stdout.
        """
        logger.info("Running Stdio server loop")
        
        try:
            while self.running:
                # Read a line from stdin
                line = await asyncio.get_event_loop().run_in_executor(
                    None, sys.stdin.readline
                )
                
                if not line:
                    # EOF reached
                    break
                
                try:
                    # Parse JSON-RPC request
                    request = json.loads(line.strip())
                    
                    # Process request
                    response = await self._process_request(request)
                    
                    # Write response to stdout
                    sys.stdout.write(json.dumps(response) + "\n")
                    sys.stdout.flush()
                    
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON: {e}")
                    error_response = {
                        "jsonrpc": "2.0",
                        "error": {"code": -32700, "message": "Parse error"},
                        "id": None,
                    }
                    sys.stdout.write(json.dumps(error_response) + "\n")
                    sys.stdout.flush()
                except Exception as e:
                    logger.error(f"Error processing request: {e}")
                    
        except Exception as e:
            logger.error(f"Stdio transport error: {e}")
            raise

    async def _process_request(self, request: dict) -> dict:
        """Process a JSON-RPC request.
        
        Args:
            request: JSON-RPC request object
            
        Returns:
            JSON-RPC response object
        """
        request_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})
        
        try:
            # Route to appropriate handler based on method
            if method == "tools/list":
                result = [t.model_dump() for t in self._tools_handler.registry.list_tools()]
            elif method == "tools/execute":
                tool_name = params.get("name")
                tool_params = params.get("parameters", {})
                tool_request = ToolRequest(tool_name=tool_name, parameters=tool_params)
                response = await self._tools_handler.execute_tool(tool_request, auth_context=None)
                result = response.model_dump()
            elif method == "resources/list":
                result = self._resources_handler.list_resources()
            elif method == "resources/get":
                uri = params.get("uri")
                content = await self._resources_handler.get_resource(uri, auth_context=None)
                result = {"uri": uri, "content": content}
            elif method == "prompts/list":
                result = self._prompts_handler.list_prompts()
            elif method == "prompts/get":
                name = params.get("name")
                result = self._prompts_handler.get_prompt(name)
            else:
                return {
                    "jsonrpc": "2.0",
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                    "id": request_id,
                }
            
            return {
                "jsonrpc": "2.0",
                "result": result,
                "id": request_id,
            }
            
        except Exception as e:
            logger.error(f"Error executing method {method}: {e}")
            return {
                "jsonrpc": "2.0",
                "error": {"code": -32603, "message": str(e)},
                "id": request_id,
            }

