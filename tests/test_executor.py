"""Tests for command executor."""

import asyncio
from pathlib import Path

import pytest

from umcp.utils.executor import CommandExecutor
from umcp.utils.errors import ExecutionError, TimeoutError as UMCPTimeoutError


@pytest.mark.asyncio
async def test_execute_simple_command():
    """Test executing a simple command."""
    executor = CommandExecutor(timeout=10)
    result = await executor.execute(["echo", "hello world"])

    assert result.success is True
    assert "hello world" in result.stdout
    assert result.exit_code == 0
    assert result.execution_time_ms > 0


@pytest.mark.asyncio
async def test_execute_command_with_error():
    """Test executing a command that fails."""
    executor = CommandExecutor(timeout=10)
    result = await executor.execute(["ls", "/nonexistent/path"])

    assert result.success is False
    assert result.exit_code != 0
    assert len(result.stderr) > 0


@pytest.mark.asyncio
async def test_execute_command_timeout():
    """Test command timeout."""
    executor = CommandExecutor(timeout=1)

    with pytest.raises(UMCPTimeoutError) as exc_info:
        await executor.execute(["sleep", "10"])

    assert "timed out" in str(exc_info.value.message).lower()


@pytest.mark.asyncio
async def test_execute_nonexistent_command():
    """Test executing a command that doesn't exist."""
    executor = CommandExecutor(timeout=10)

    with pytest.raises(ExecutionError) as exc_info:
        await executor.execute(["nonexistent_command_xyz"])

    assert "not found" in str(exc_info.value.message).lower()


@pytest.mark.asyncio
async def test_execute_shell_command():
    """Test executing a shell command string."""
    executor = CommandExecutor(timeout=10)
    result = await executor.execute_shell("echo 'test' && echo 'test2'")

    assert result.success is True
    assert "test" in result.stdout


@pytest.mark.asyncio
async def test_validate_command_allowed():
    """Test command validation with allowed command."""
    executor = CommandExecutor()
    allowed = ["ls", "echo", "cat"]

    # Should not raise
    assert executor.validate_command(["ls", "-la"], allowed) is True


@pytest.mark.asyncio
async def test_validate_command_not_allowed():
    """Test command validation with disallowed command."""
    executor = CommandExecutor()
    allowed = ["ls", "echo"]

    with pytest.raises(ExecutionError) as exc_info:
        executor.validate_command(["rm", "-rf", "/"], allowed)

    assert "not whitelisted" in str(exc_info.value.message).lower()


@pytest.mark.asyncio
async def test_output_size_limit():
    """Test output size limiting."""
    executor = CommandExecutor(timeout=10, max_output_size=100)

    # Generate large output
    result = await executor.execute(["python3", "-c", "print('x' * 1000)"])

    # Output should be truncated
    assert len(result.stdout) + len(result.stderr) <= 200  # Some buffer for truncation message
    assert "truncated" in result.stderr.lower() or len(result.stdout) < 1000
