"""Tests for authentication and authorization."""

import pytest
from datetime import datetime, timedelta

from umcp.core.models import AuthContext, AuthType
from umcp.security.auth import AuthenticationHandler
from umcp.security.authorization import AuthorizationManager, Role, Permission
from umcp.security.tokens import TokenManager, APIKeyManager
from umcp.utils.errors import AuthenticationError, AuthorizationError


def test_token_manager_create_and_verify():
    """Test JWT token creation and verification."""
    manager = TokenManager(secret_key="test-secret", expiration_seconds=3600)

    # Create token
    token = manager.create_token(
        user="testuser",
        roles=["admin"],
        permissions=["read:system_info"],
    )

    assert isinstance(token, str)
    assert len(token) > 0

    # Verify token
    auth_context = manager.verify_token(token)
    assert auth_context.user == "testuser"
    assert "admin" in auth_context.roles
    assert "read:system_info" in auth_context.permissions
    assert auth_context.auth_type == AuthType.JWT


def test_token_manager_invalid_token():
    """Test verification of invalid token."""
    manager = TokenManager(secret_key="test-secret")

    with pytest.raises(AuthenticationError):
        manager.verify_token("invalid.token.here")


def test_api_key_manager_valid_key():
    """Test API key validation."""
    api_keys = {
        "test-key-123": {
            "name": "test-user",
            "roles": ["operator"],
            "permissions": ["read:system_info", "write:files"],
        }
    }
    manager = APIKeyManager(api_keys)

    auth_context = manager.verify_api_key("test-key-123")
    assert auth_context.user == "test-user"
    assert "operator" in auth_context.roles
    assert auth_context.auth_type == AuthType.API_KEY


def test_api_key_manager_invalid_key():
    """Test invalid API key."""
    manager = APIKeyManager({})

    with pytest.raises(AuthenticationError):
        manager.verify_api_key("invalid-key")


def test_api_key_manager_expired_key():
    """Test expired API key."""
    yesterday = (datetime.utcnow() - timedelta(days=1)).isoformat()
    api_keys = {
        "expired-key": {
            "name": "test-user",
            "roles": ["reader"],
            "expires": yesterday,
        }
    }
    manager = APIKeyManager(api_keys)

    with pytest.raises(AuthenticationError) as exc_info:
        manager.verify_api_key("expired-key")

    assert "expired" in str(exc_info.value.message).lower()


def test_authentication_handler_jwt():
    """Test authentication handler with JWT."""
    handler = AuthenticationHandler(
        auth_type=AuthType.JWT,
        jwt_secret="test-secret",
    )

    # Create token
    token = handler.create_token(user="testuser", roles=["admin"])

    # Authenticate
    auth_context = handler.authenticate(token=token)
    assert auth_context is not None
    assert auth_context.user == "testuser"


def test_authentication_handler_no_auth():
    """Test authentication handler with no auth."""
    handler = AuthenticationHandler(auth_type=AuthType.NONE)

    # Should return None (no auth required)
    auth_context = handler.authenticate()
    assert auth_context is None


def test_authorization_manager_role_permissions():
    """Test getting permissions for roles."""
    manager = AuthorizationManager()

    # Admin should have all permissions
    admin_perms = manager.get_permissions_for_role("admin")
    assert Permission.READ_SYSTEM_INFO in admin_perms
    assert Permission.EXECUTE_SYSTEMCTL in admin_perms

    # Reader should only have read permissions
    reader_perms = manager.get_permissions_for_role("reader")
    assert Permission.READ_SYSTEM_INFO in reader_perms
    assert Permission.EXECUTE_SYSTEMCTL not in reader_perms


def test_authorization_manager_authorize_tool():
    """Test tool authorization."""
    manager = AuthorizationManager()

    # Create admin context
    admin_context = AuthContext(
        user="admin",
        roles=["admin"],
        permissions=[],
        auth_type=AuthType.JWT,
    )

    # Admin should be authorized for systemctl
    assert manager.authorize_tool(admin_context, "systemctl_control") is True

    # Create reader context
    reader_context = AuthContext(
        user="reader",
        roles=["reader"],
        permissions=[],
        auth_type=AuthType.JWT,
    )

    # Reader should NOT be authorized for systemctl
    with pytest.raises(AuthorizationError) as exc_info:
        manager.authorize_tool(reader_context, "systemctl_control")

    assert "insufficient permissions" in str(exc_info.value.message).lower()


def test_authorization_manager_authorize_resource():
    """Test resource authorization."""
    manager = AuthorizationManager()

    # Create reader context
    reader_context = AuthContext(
        user="reader",
        roles=["reader"],
        permissions=[],
        auth_type=AuthType.JWT,
    )

    # Reader should be authorized for system resources
    assert manager.authorize_resource(reader_context, "system://info") is True
    assert manager.authorize_resource(reader_context, "logs://app.log") is True


def test_authorization_manager_no_auth():
    """Test authorization with no auth (should allow everything)."""
    manager = AuthorizationManager()

    # No auth context should allow everything
    assert manager.authorize_tool(None, "systemctl_control") is True
    assert manager.authorize_resource(None, "system://info") is True
