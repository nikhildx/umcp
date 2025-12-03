"""Tests for whitelist manager."""

from pathlib import Path

import pytest

from umcp.security.whitelist import WhitelistManager
from umcp.utils.errors import WhitelistError


@pytest.fixture
def whitelist_manager(tmp_path):
    """Create a whitelist manager with test config."""
    config_file = tmp_path / "whitelist.yaml"
    config_file.write_text("""
commands:
  - ls
  - git
  - apt

paths:
  allowed:
    - /tmp
    - /var/log/applications
  denied:
    - /etc/shadow
    - /root

users:
  - www-data
  - deploy

git_repositories:
  allowed_patterns:
    - "https://github.com/myorg/*"

apt_packages:
  allowed:
    - nginx
    - python3-*
  denied:
    - sudo

systemctl_services:
  allowed:
    - nginx
    - myapp
  denied:
    - ssh
""")
    return WhitelistManager(config_file)


def test_validate_command_allowed(whitelist_manager):
    """Test validating an allowed command."""
    assert whitelist_manager.validate_command("ls") is True
    assert whitelist_manager.validate_command("git") is True


def test_validate_command_not_allowed(whitelist_manager):
    """Test validating a disallowed command."""
    with pytest.raises(WhitelistError) as exc_info:
        whitelist_manager.validate_command("rm")

    assert "not whitelisted" in str(exc_info.value.message).lower()
    assert exc_info.value.details["whitelist_type"] == "command"


def test_validate_path_allowed(whitelist_manager):
    """Test validating an allowed path."""
    assert whitelist_manager.validate_path("/tmp/test.txt") is True
    assert whitelist_manager.validate_path("/var/log/applications/app.log") is True


def test_validate_path_denied(whitelist_manager):
    """Test validating a denied path."""
    with pytest.raises(WhitelistError) as exc_info:
        whitelist_manager.validate_path("/etc/shadow")

    assert "denied" in str(exc_info.value.message).lower()


def test_validate_path_not_allowed(whitelist_manager):
    """Test validating a path not in allowed list."""
    with pytest.raises(WhitelistError) as exc_info:
        whitelist_manager.validate_path("/home/user/file.txt")

    assert "not in allowed" in str(exc_info.value.message).lower()


def test_validate_user_allowed(whitelist_manager):
    """Test validating an allowed user."""
    assert whitelist_manager.validate_user("www-data") is True
    assert whitelist_manager.validate_user("deploy") is True


def test_validate_user_not_allowed(whitelist_manager):
    """Test validating a disallowed user."""
    with pytest.raises(WhitelistError) as exc_info:
        whitelist_manager.validate_user("root")

    assert "not whitelisted" in str(exc_info.value.message).lower()


def test_validate_git_repository_allowed(whitelist_manager):
    """Test validating an allowed git repository."""
    assert whitelist_manager.validate_git_repository("https://github.com/myorg/repo.git") is True


def test_validate_git_repository_not_allowed(whitelist_manager):
    """Test validating a disallowed git repository."""
    with pytest.raises(WhitelistError):
        whitelist_manager.validate_git_repository("https://github.com/other/repo.git")


def test_validate_apt_package_allowed(whitelist_manager):
    """Test validating an allowed package."""
    assert whitelist_manager.validate_apt_package("nginx") is True
    assert whitelist_manager.validate_apt_package("python3-pip") is True


def test_validate_apt_package_denied(whitelist_manager):
    """Test validating a denied package."""
    with pytest.raises(WhitelistError) as exc_info:
        whitelist_manager.validate_apt_package("sudo")

    assert "denied" in str(exc_info.value.message).lower()


def test_validate_systemctl_service_allowed(whitelist_manager):
    """Test validating an allowed service."""
    assert whitelist_manager.validate_systemctl_service("nginx") is True


def test_validate_systemctl_service_denied(whitelist_manager):
    """Test validating a denied service."""
    with pytest.raises(WhitelistError):
        whitelist_manager.validate_systemctl_service("ssh")


def test_reload_config(whitelist_manager, tmp_path):
    """Test reloading configuration."""
    # Modify config
    config_file = tmp_path / "whitelist.yaml"
    config_file.write_text("""
commands:
  - ls
  - cat
""")

    # Reload
    whitelist_manager.reload_config()

    # Verify new config is loaded
    assert whitelist_manager.validate_command("cat") is True
    with pytest.raises(WhitelistError):
        whitelist_manager.validate_command("git")
