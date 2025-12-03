"""Test configuration."""

import pytest


@pytest.fixture
def sample_config_data():
    """Sample configuration data for testing."""
    return {
        "name": "Test Server",
        "version": "0.1.0",
        "environment": "development",
        "transport": {
            "stdio_enabled": True,
            "http_enabled": False,
        },
        "security": {
            "auth_type": "none",
        },
        "logging": {
            "level": "DEBUG",
            "output": "stdout",
        },
    }
