"""JSON-RPC message handling for MCP protocol."""

from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, ValidationError

from umcp.utils.errors import UMCPError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class JSONRPCError(UMCPError):
    """JSON-RPC protocol error."""

    def __init__(self, code: int, message: str, data: Optional[Any] = None):
        """Initialize JSON-RPC error.

        Args:
            code: Error code
            message: Error message
            data: Optional error data
        """
        super().__init__(message)
        self.code = code
        self.data = data


class JSONRPCErrorCode(Enum):
    """Standard JSON-RPC error codes."""

    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603


class JSONRPCRequest(BaseModel):
    """JSON-RPC 2.0 request message."""

    jsonrpc: str = Field(default="2.0", pattern="^2\\.0$")
    method: str
    params: Optional[Dict[str, Any]] = Field(default_factory=dict)
    id: Optional[Union[str, int]] = None

    def is_notification(self) -> bool:
        """Check if this is a notification (no id)."""
        return self.id is None


class JSONRPCResponse(BaseModel):
    """JSON-RPC 2.0 response message."""

    jsonrpc: str = Field(default="2.0", pattern="^2\\.0$")
    id: Optional[Union[str, int]]
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None

    @classmethod
    def create_success(cls, id: Union[str, int, None], result: Any) -> "JSONRPCResponse":
        """Create success response.

        Args:
            id: Request ID
            result: Result data

        Returns:
            JSONRPCResponse with result
        """
        return cls(id=id, result=result)

    @classmethod
    def create_error(
        cls,
        id: Optional[Union[str, int]],
        code: int,
        message: str,
        data: Optional[Any] = None,
    ) -> "JSONRPCResponse":
        """Create error response.

        Args:
            id: Request ID (can be None for parse errors)
            code: Error code
            message: Error message
            data: Optional error data

        Returns:
            JSONRPCResponse with error
        """
        error_obj = {"code": code, "message": message}
        if data is not None:
            error_obj["data"] = data

        return cls(id=id, error=error_obj)


class JSONRPCBatch(BaseModel):
    """Batch of JSON-RPC requests."""

    requests: List[JSONRPCRequest]


class JSONRPCParser:
    """Parser for JSON-RPC messages."""

    @staticmethod
    def parse_request(
        data: Union[Dict, List]
    ) -> Union[JSONRPCRequest, JSONRPCBatch]:
        """Parse JSON-RPC request(s).

        Args:
            data: Raw JSON data (dict or list)

        Returns:
            JSONRPCRequest or JSONRPCBatch

        Raises:
            JSONRPCError: If parsing fails
        """
        try:
            if isinstance(data, list):
                # Batch request
                if not data:
                    raise JSONRPCError(
                        JSONRPCErrorCode.INVALID_REQUEST.value,
                        "Batch request cannot be empty",
                    )

                requests = [JSONRPCRequest(**item) for item in data]
                return JSONRPCBatch(requests=requests)
            else:
                # Single request
                return JSONRPCRequest(**data)

        except ValidationError as e:
            logger.error(f"JSON-RPC validation error: {e}")
            raise JSONRPCError(
                JSONRPCErrorCode.INVALID_REQUEST.value,
                "Invalid JSON-RPC request",
                data=str(e),
            )
        except Exception as e:
            logger.error(f"JSON-RPC parse error: {e}")
            raise JSONRPCError(
                JSONRPCErrorCode.PARSE_ERROR.value,
                "Parse error",
                data=str(e),
            )

    @staticmethod
    def format_response(
        response: Union[JSONRPCResponse, List[JSONRPCResponse]]
    ) -> Union[Dict, List[Dict]]:
        """Format JSON-RPC response(s) for transmission.

        Args:
            response: Single response or list of responses

        Returns:
            Dict or list of dicts
        """
        if isinstance(response, list):
            return [r.model_dump(exclude_none=True) for r in response]
        else:
            return response.model_dump(exclude_none=True)

    @staticmethod
    def create_error_response(
        request_id: Optional[Union[str, int]],
        error: Exception,
    ) -> JSONRPCResponse:
        """Create error response from exception.

        Args:
            request_id: Request ID
            error: Exception that occurred

        Returns:
            JSONRPCResponse with error
        """
        if isinstance(error, JSONRPCError):
            return JSONRPCResponse.create_error(
                request_id, error.code, error.message, error.data
            )
        else:
            return JSONRPCResponse.create_error(
                request_id,
                JSONRPCErrorCode.INTERNAL_ERROR.value,
                str(error),
            )
