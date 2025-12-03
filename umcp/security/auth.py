"""Authentication handlers for different auth types."""

from pathlib import Path
from typing import Optional

from umcp.core.models import AuthContext, AuthType
from umcp.security.tokens import APIKeyManager, TokenManager
from umcp.utils.errors import AuthenticationError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class AuthenticationHandler:
    """Handles authentication for different auth types."""

    def __init__(
        self,
        auth_type: AuthType,
        jwt_secret: Optional[str] = None,
        jwt_algorithm: str = "HS256",
        jwt_expiration: int = 3600,
        api_keys_file: Optional[Path] = None,
    ) -> None:
        """Initialize authentication handler.

        Args:
            auth_type: Type of authentication to use
            jwt_secret: Secret key for JWT (required if auth_type is JWT)
            jwt_algorithm: JWT algorithm
            jwt_expiration: JWT expiration in seconds
            api_keys_file: Path to API keys config (required if auth_type is API_KEY)
        """
        self.auth_type = auth_type
        self.token_manager: Optional[TokenManager] = None
        self.api_key_manager: Optional[APIKeyManager] = None

        if auth_type == AuthType.JWT:
            if not jwt_secret:
                raise ValueError("jwt_secret required for JWT authentication")
            self.token_manager = TokenManager(
                secret_key=jwt_secret,
                algorithm=jwt_algorithm,
                expiration_seconds=jwt_expiration,
            )
            logger.info("Initialized JWT authentication")

        elif auth_type == AuthType.API_KEY:
            if not api_keys_file:
                raise ValueError("api_keys_file required for API key authentication")
            self.api_key_manager = APIKeyManager.from_yaml(str(api_keys_file))
            logger.info("Initialized API key authentication")

        elif auth_type == AuthType.NONE:
            logger.warning("Authentication disabled - NOT RECOMMENDED for production")

    def authenticate(
        self,
        token: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> Optional[AuthContext]:
        """Authenticate a request.

        Args:
            token: JWT token (for JWT auth)
            api_key: API key (for API key auth)

        Returns:
            AuthContext if authenticated, None if auth is disabled

        Raises:
            AuthenticationError: If authentication fails
        """
        if self.auth_type == AuthType.NONE:
            # No authentication - create anonymous context
            return None

        elif self.auth_type == AuthType.JWT:
            if not token:
                raise AuthenticationError("JWT token required")
            if not self.token_manager:
                raise AuthenticationError("Token manager not initialized")
            return self.token_manager.verify_token(token)

        elif self.auth_type == AuthType.API_KEY:
            if not api_key:
                raise AuthenticationError("API key required")
            if not self.api_key_manager:
                raise AuthenticationError("API key manager not initialized")
            return self.api_key_manager.verify_api_key(api_key)

        raise AuthenticationError(f"Unsupported auth type: {self.auth_type}")

    def create_token(
        self,
        user: str,
        roles: Optional[list[str]] = None,
        permissions: Optional[list[str]] = None,
    ) -> str:
        """Create a JWT token (only for JWT auth).

        Args:
            user: User identifier
            roles: User roles
            permissions: User permissions

        Returns:
            JWT token

        Raises:
            ValueError: If auth type is not JWT
        """
        if self.auth_type != AuthType.JWT:
            raise ValueError("Token creation only supported for JWT auth")

        if not self.token_manager:
            raise ValueError("Token manager not initialized")

        return self.token_manager.create_token(
            user=user,
            roles=roles,
            permissions=permissions,
        )

    def extract_token_from_header(self, authorization: Optional[str]) -> Optional[str]:
        """Extract JWT token from Authorization header.

        Args:
            authorization: Authorization header value (e.g., "Bearer <token>")

        Returns:
            Extracted token or None
        """
        if not authorization:
            return None

        parts = authorization.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return None

        return parts[1]
