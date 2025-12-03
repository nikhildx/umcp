"""Tests for service layer."""

import pytest

from umcp.services.filesystem import FilesystemService
from umcp.services.process import ProcessService
from umcp.services.system import SystemService
from umcp.utils.executor import CommandExecutor
from umcp.security.whitelist import WhitelistManager


@pytest.fixture
def executor():
    """Create command executor."""
    return CommandExecutor(timeout=10)


@pytest.fixture
def whitelist_manager(tmp_path):
    """Create whitelist manager with test config."""
    config_file = tmp_path / "whitelist.yaml"
    config_file.write_text("""
commands:
  - ls
  - df
  - stat
  - chmod
  - chown
  - find
  - git
  - apt-get
  - dpkg
  - systemctl
  - getent

paths:
  allowed:
    - /tmp
    - /var/log
  denied:
    - /etc/shadow

users:
  - www-data
  - deploy

git_repositories:
  allowed_patterns:
    - "https://github.com/*"

apt_packages:
  allowed:
    - nginx
    - python3-*

systemctl_services:
  allowed:
    - nginx
    - test-service
""")
    return WhitelistManager(config_file)


@pytest.mark.asyncio
async def test_filesystem_get_disk_usage(executor, whitelist_manager):
    """Test getting disk usage."""
    service = FilesystemService(executor, whitelist_manager)
    result = await service.get_disk_usage(human_readable=True)

    assert "filesystems" in result
    assert isinstance(result["filesystems"], list)
    assert len(result["filesystems"]) > 0


@pytest.mark.asyncio
async def test_filesystem_list_directory(executor, whitelist_manager):
    """Test listing directory."""
    service = FilesystemService(executor, whitelist_manager)
    result = await service.list_directory("/tmp", show_hidden=False)

    assert "path" in result
    assert result["path"] == "/tmp"


@pytest.mark.asyncio
async def test_process_list_processes(executor):
    """Test listing processes."""
    service = ProcessService(executor)
    result = await service.list_processes()

    assert "process_count" in result
    assert "processes" in result
    assert result["process_count"] > 0


@pytest.mark.asyncio
async def test_system_get_memory_info(executor):
    """Test getting memory info."""
    service = SystemService(executor)
    result = await service.get_memory_info(human_readable=True)

    assert "memory" in result
    assert "swap" in result
    assert "total" in result["memory"]
    assert "percent" in result["memory"]


@pytest.mark.asyncio
async def test_system_get_system_info(executor):
    """Test getting system info."""
    service = SystemService(executor)
    result = await service.get_system_info()

    assert "platform" in result
    assert "cpu" in result
    assert "boot_time" in result
