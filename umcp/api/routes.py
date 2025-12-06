"""API routes configuration."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Request, Security
from fastapi.security import APIKeyHeader, HTTPBearer

from umcp.core.models import (
    AuthContext,
    ToolRequest,
    ResourceRequest,
    PromptRequest,
)
from umcp.handlers.tools import ToolsHandler
from umcp.handlers.resources import ResourcesHandler
from umcp.handlers.prompts import PromptsHandler
from umcp.security.auth import AuthenticationHandler
from umcp.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()

# Auth schemes
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
http_bearer = HTTPBearer(auto_error=False)


class ApiRoutes:
    """API Routes handler."""

    def __init__(
        self,
        auth_handler: AuthenticationHandler,
        tools_handler: ToolsHandler,
        resources_handler: ResourcesHandler,
        prompts_handler: PromptsHandler,
    ) -> None:
        self.auth = auth_handler
        self.tools = tools_handler
        self.resources = resources_handler
        self.prompts = prompts_handler

    async def get_current_user(
        self,
        api_key: str | None = Security(api_key_header),
        bearer: Any | None = Security(http_bearer),
    ) -> AuthContext | None:
        """Dependency to get current authenticated user."""
        token = None
        if bearer:
            token = bearer.credentials

        try:
            return self.auth.authenticate(token=token, api_key=api_key)
        except Exception as e:
            logger.warning(f"Authentication failed: {e}")
            raise HTTPException(status_code=401, detail=str(e))

    def register_routes(self, app_router: APIRouter) -> None:
        """Register routes with the router."""
        
        @app_router.get("/tools")
        async def list_tools(
            user: AuthContext | None = Depends(self.get_current_user)
        ) -> List[Dict[str, Any]]:
            """List available tools."""
            return [t.model_dump() for t in self.tools.registry.list_tools()]

        @app_router.post("/tools/{tool_name}/execute")
        async def execute_tool(
            tool_name: str,
            params: Dict[str, Any],
            user: AuthContext | None = Depends(self.get_current_user),
        ) -> Dict[str, Any]:
            """Execute a tool."""
            # Remove tool_name from params if client accidentally included it
            # (it's already in the URL path)
            filtered_params = {k: v for k, v in params.items() if k != "tool_name"}
            
            request = ToolRequest(tool_name=tool_name, parameters=filtered_params)
            response = await self.tools.execute_tool(request, auth_context=user)
            return response.model_dump()

        @app_router.get("/resources")
        async def list_resources(
            user: AuthContext | None = Depends(self.get_current_user)
        ) -> List[Dict[str, Any]]:
            """List available resources."""
            return self.resources.list_resources()

        @app_router.get("/resources/{resource_uri:path}")
        async def get_resource(
            resource_uri: str,
            user: AuthContext | None = Depends(self.get_current_user),
        ) -> Dict[str, Any]:
            """Get a specific resource by URI."""
            try:
                # Create proper ResourceRequest
                request = ResourceRequest(uri=resource_uri)
                response = await self.resources.get_resource(request, auth_context=user)
                
                if response.success:
                    return {
                        "uri": resource_uri,
                        "content": response.content,
                        "content_type": response.content_type,
                    }
                else:
                    raise HTTPException(status_code=404, detail=response.error)
            except Exception as e:
                logger.error(f"Failed to get resource {resource_uri}: {e}")
                raise HTTPException(status_code=404, detail=str(e))

        @app_router.get("/prompts")
        async def list_prompts(
            user: AuthContext | None = Depends(self.get_current_user)
        ) -> List[Dict[str, Any]]:
            """List available prompts."""
            return self.prompts.list_prompts()

        @app_router.get("/prompts/{prompt_name}")
        async def get_prompt(
            prompt_name: str,
            user: AuthContext | None = Depends(self.get_current_user),
        ) -> Dict[str, Any]:
            """Get a specific prompt by name."""
            try:
                # Create proper PromptRequest
                request = PromptRequest(prompt_name=prompt_name, parameters={})
                response = await self.prompts.get_prompt(request, auth_context=user)
                
                if response.success:
                    return {
                        "name": prompt_name,
                        "prompt": response.prompt,
                    }
                else:
                    raise HTTPException(status_code=404, detail=response.error)
            except Exception as e:
                logger.error(f"Failed to get prompt {prompt_name}: {e}")
                raise HTTPException(status_code=404, detail=str(e))

        @app_router.post("/prompts/{prompt_name}/execute")
        async def execute_prompt(
            prompt_name: str,
            params: Dict[str, Any] = {},
            user: AuthContext | None = Depends(self.get_current_user),
        ) -> Dict[str, Any]:
            """Execute a prompt with parameters."""
            try:
                # Create proper PromptRequest
                request = PromptRequest(prompt_name=prompt_name, parameters=params)
                response = await self.prompts.get_prompt(request, auth_context=user)
                
                if response.success:
                    return {
                        "name": prompt_name,
                        "prompt": response.prompt,
                        "parameters": params,
                    }
                else:
                    raise HTTPException(status_code=400, detail=response.error)
            except Exception as e:
                logger.error(f"Failed to execute prompt {prompt_name}: {e}")
                raise HTTPException(status_code=400, detail=str(e))

        @app_router.post("/auth/token")
        async def create_token(
            username: str,
            password: str = None,
            roles: List[str] = None,
            permissions: List[str] = None,
        ) -> Dict[str, Any]:
            """Create a JWT token (only available with JWT auth)."""
            try:
                # This is a simplified token creation endpoint
                # In production, you'd validate username/password against a user database
                token = self.auth.create_token(
                    user=username,
                    roles=roles or ["reader"],
                    permissions=permissions,
                )
                return {
                    "access_token": token,
                    "token_type": "bearer",
                    "expires_in": 3600,
                }
            except Exception as e:
                logger.error(f"Failed to create token: {e}")
                raise HTTPException(status_code=400, detail=str(e))
