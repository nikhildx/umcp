"""Safe shell command executor with timeout and output limits."""

import asyncio
import shlex
import time
from pathlib import Path
from typing import Optional

from umcp.core.models import CommandResult
from umcp.utils.errors import ExecutionError, TimeoutError as UMCPTimeoutError
from umcp.utils.logger import get_logger

logger = get_logger(__name__)


class CommandExecutor:
    """Secure command executor with safety controls."""

    def __init__(
        self,
        timeout: int = 30,
        max_output_size: int = 1048576,  # 1MB
    ) -> None:
        """Initialize command executor.

        Args:
            timeout: Command execution timeout in seconds
            max_output_size: Maximum output size in bytes
        """
        self.timeout = timeout
        self.max_output_size = max_output_size

    async def execute(
        self,
        command: list[str],
        cwd: Optional[Path] = None,
        env: Optional[dict[str, str]] = None,
    ) -> CommandResult:
        """Execute a command safely.

        Args:
            command: Command and arguments as list (e.g., ['ls', '-la', '/tmp'])
            cwd: Working directory for command execution
            env: Environment variables

        Returns:
            CommandResult with output and status

        Raises:
            ExecutionError: If command execution fails
            TimeoutError: If command exceeds timeout
        """
        start_time = time.time()
        command_str = " ".join(command)

        logger.info(f"Executing command: {command_str}")

        try:
            # Create subprocess
            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(cwd) if cwd else None,
                env=env,
            )

            # Wait for completion with timeout
            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    process.communicate(), timeout=self.timeout
                )
            except asyncio.TimeoutError:
                # Kill the process if it times out
                process.kill()
                await process.wait()
                execution_time = int((time.time() - start_time) * 1000)
                logger.error(f"Command timed out after {self.timeout}s: {command_str}")
                raise UMCPTimeoutError(
                    f"Command execution timed out after {self.timeout} seconds",
                    timeout=self.timeout,
                    command=command_str,
                )

            # Decode output
            stdout = stdout_bytes.decode("utf-8", errors="replace")
            stderr = stderr_bytes.decode("utf-8", errors="replace")

            # Check output size
            total_output_size = len(stdout_bytes) + len(stderr_bytes)
            if total_output_size > self.max_output_size:
                logger.warning(
                    f"Command output exceeded limit: {total_output_size} > {self.max_output_size}"
                )
                stdout = stdout[: self.max_output_size // 2]
                stderr = stderr[: self.max_output_size // 2]
                stderr += f"\n[Output truncated - exceeded {self.max_output_size} bytes]"

            execution_time = int((time.time() - start_time) * 1000)
            exit_code = process.returncode or 0

            result = CommandResult(
                success=exit_code == 0,
                stdout=stdout,
                stderr=stderr,
                exit_code=exit_code,
                execution_time_ms=execution_time,
            )

            if exit_code != 0:
                logger.warning(
                    f"Command failed with exit code {exit_code}: {command_str}\n"
                    f"stderr: {stderr[:200]}"
                )
            else:
                logger.info(f"Command completed successfully in {execution_time}ms: {command_str}")

            return result

        except FileNotFoundError as e:
            logger.error(f"Command not found: {command[0]}")
            raise ExecutionError(
                f"Command not found: {command[0]}",
                command=command_str,
                exit_code=-1,
            ) from e
        except Exception as e:
            logger.error(f"Command execution error: {e}")
            raise ExecutionError(
                f"Command execution failed: {str(e)}",
                command=command_str,
                exit_code=-1,
            ) from e

    async def execute_shell(
        self,
        command: str,
        cwd: Optional[Path] = None,
        env: Optional[dict[str, str]] = None,
    ) -> CommandResult:
        """Execute a shell command string (use with caution).

        This method should only be used with trusted, validated input.
        Prefer execute() with a command list when possible.

        Args:
            command: Shell command string
            cwd: Working directory
            env: Environment variables

        Returns:
            CommandResult with output and status

        Raises:
            ExecutionError: If command execution fails
        """
        # Parse command string into list
        try:
            command_list = shlex.split(command)
        except ValueError as e:
            raise ExecutionError(
                f"Invalid command syntax: {str(e)}",
                command=command,
                exit_code=-1,
            ) from e

        return await self.execute(command_list, cwd=cwd, env=env)

    def validate_command(self, command: list[str], allowed_commands: list[str]) -> bool:
        """Validate command against whitelist.

        Args:
            command: Command to validate
            allowed_commands: List of allowed base commands

        Returns:
            True if command is allowed

        Raises:
            ExecutionError: If command is not whitelisted
        """
        if not command:
            raise ExecutionError("Empty command", command="", exit_code=-1)

        base_command = command[0]

        # Check if base command is in whitelist
        if base_command not in allowed_commands:
            raise ExecutionError(
                f"Command not whitelisted: {base_command}",
                command=" ".join(command),
                exit_code=-1,
            )

        return True


# Global executor instance
_executor: Optional[CommandExecutor] = None


def get_executor(timeout: int = 30, max_output_size: int = 1048576) -> CommandExecutor:
    """Get or create global command executor instance.

    Args:
        timeout: Command execution timeout
        max_output_size: Maximum output size

    Returns:
        CommandExecutor instance
    """
    global _executor
    if _executor is None:
        _executor = CommandExecutor(timeout=timeout, max_output_size=max_output_size)
    return _executor
