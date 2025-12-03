"""JWT token generation and validation utilities."""

from datetime import datetime, timedelta
from typing import Any, Optional

from jose import JWTError, jwt

from umcp.core.models import AuthContext, AuthType
from umcp.utils.errors import AuthenticationError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class TokenManager:
    """Manages JWT token generation and validation."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        expiration_seconds: int = 3600,
    ) -> None:
        """Initialize token manager.

        Args:
            secret_key: Secret key for JWT signing
            algorithm: JWT algorithm (default: HS256)
            expiration_seconds: Token expiration time in seconds
        """
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.expiration_seconds = expiration_seconds

    def create_token(
        self,
        user: str,
        roles: Optional[list[str]] = None,
        permissions: Optional[list[str]] = None,
        extra_claims: Optional[dict[str, Any]] = None,
    ) -> str:
        """Create a JWT token.

        Args:
            user: User identifier
            roles: User roles
            permissions: User permissions
            extra_claims: Additional claims to include

        Returns:
            Encoded JWT token
        """
        now = datetime.utcnow()
        expires = now + timedelta(seconds=self.expiration_seconds)

        claims = {
            "sub": user,
            "iat": now,
            "exp": expires,
            "roles": roles or [],
            "permissions": permissions or [],
        }

        if extra_claims:
            claims.update(extra_claims)

        token = jwt.encode(claims, self.secret_key, algorithm=self.algorithm)
        logger.debug(f"Created token for user: {user}")
        return token

    def verify_token(self, token: str) -> AuthContext:
        """Verify and decode a JWT token.

        Args:
            token: JWT token to verify

        Returns:
            AuthContext with user information

        Raises:
            AuthenticationError: If token is invalid or expired
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])

            user = payload.get("sub")
            if not user:
                raise AuthenticationError("Token missing 'sub' claim")

            roles = payload.get("roles", [])
            permissions = payload.get("permissions", [])

            auth_context = AuthContext(
                user=user,
                roles=roles,
                permissions=permissions,
                auth_type=AuthType.JWT,
                authenticated_at=datetime.utcnow(),
            )

            logger.debug(f"Verified token for user: {user}")
            return auth_context

        except JWTError as e:
            logger.warning(f"Token verification failed: {e}")
            raise AuthenticationError(f"Invalid or expired token: {str(e)}") from e


class APIKeyManager:
    """Manages API key authentication."""

    def __init__(self, api_keys: dict[str, dict[str, Any]]) -> None:
        """Initialize API key manager.

        Args:
            api_keys: Dictionary mapping API keys to user info
                Format: {
                    "key": {
                        "name": "user-name",
                        "roles": ["admin"],
                        "permissions": ["read", "write"],
                        "expires": "2025-12-31" (optional)
                    }
                }
        """
        self.api_keys = api_keys

    def verify_api_key(self, api_key: str) -> AuthContext:
        """Verify an API key.

        Args:
            api_key: API key to verify

        Returns:
            AuthContext with user information

        Raises:
            AuthenticationError: If API key is invalid or expired
        """
        if api_key not in self.api_keys:
            logger.warning("Invalid API key attempted")
            raise AuthenticationError("Invalid API key")

        key_info = self.api_keys[api_key]

        # Check expiration if present
        if "expires" in key_info:
            try:
                expires = datetime.fromisoformat(key_info["expires"])
                if datetime.utcnow() > expires:
                    logger.warning(f"Expired API key used: {key_info.get('name')}")
                    raise AuthenticationError("API key has expired")
            except ValueError:
                logger.error(f"Invalid expiration date format: {key_info['expires']}")

        user = key_info.get("name", "unknown")
        roles = key_info.get("roles", [])
        permissions = key_info.get("permissions", [])

        auth_context = AuthContext(
            user=user,
            roles=roles,
            permissions=permissions,
            auth_type=AuthType.API_KEY,
            authenticated_at=datetime.utcnow(),
        )

        logger.debug(f"Verified API key for user: {user}")
        return auth_context

    @classmethod
    def from_yaml(cls, config_file: str) -> "APIKeyManager":
        """Load API keys from YAML file.

        Args:
            config_file: Path to YAML config file

        Returns:
            APIKeyManager instance
        """
        import yaml
        from pathlib import Path

        config_path = Path(config_file)
        if not config_path.exists():
            raise FileNotFoundError(f"API keys config not found: {config_file}")

        with open(config_path) as f:
            config = yaml.safe_load(f)

        api_keys = config.get("api_keys", {})
        return cls(api_keys)
