"""Main entry point for UMCP server."""

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Optional

from umcp.core.config import Settings
from umcp.utils.errors import ConfigurationError
from umcp.utils.logger import get_logger, setup_logging

logger = get_logger(__name__)


async def start_server(settings: Settings) -> None:
    """Start the UMCP server with configured transports.

    Args:
        settings: Server configuration
    """
    from umcp.core.server import MCPServer
    
    # Create and run the MCP server
    # The MCPServer class handles all initialization, transport setup, and orchestration
    server = MCPServer(settings)
    
    # Run the server (this is blocking and handles graceful shutdown)
    await server.start()


def main() -> int:
    """Main entry point.

    Returns:
        Exit code
    """
    parser = argparse.ArgumentParser(
        description="Ubuntu OS MCP Server - Secure system administration via MCP"
    )
    parser.add_argument(
        "--config",
        "-c",
        type=Path,
        default=Path("config/server.example.yaml"),
        help="Path to configuration file (default: config/server.example.yaml)",
    )
    parser.add_argument(
        "--transport",
        "-t",
        choices=["stdio", "http", "sse", "all"],
        help="Override transport mode (overrides config file)",
    )
    parser.add_argument(
        "--port",
        "-p",
        type=int,
        help="Override HTTP port (overrides config file)",
    )
    parser.add_argument(
        "--log-level",
        "-l",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Override log level (overrides config file)",
    )

    args = parser.parse_args()

    try:
        # Load configuration
        if args.config.exists():
            settings = Settings.from_yaml(args.config)
        else:
            logger.warning(f"Config file not found: {args.config}, using defaults")
            settings = Settings()

        # Apply command-line overrides
        if args.transport:
            if args.transport == "stdio":
                settings.transport.stdio_enabled = True
                settings.transport.http_enabled = False
                settings.transport.sse_enabled = False
            elif args.transport == "http":
                settings.transport.stdio_enabled = False
                settings.transport.http_enabled = True
                settings.transport.sse_enabled = False
            elif args.transport == "sse":
                settings.transport.stdio_enabled = False
                settings.transport.http_enabled = False
                settings.transport.sse_enabled = True
            elif args.transport == "all":
                settings.transport.stdio_enabled = True
                settings.transport.http_enabled = True
                settings.transport.sse_enabled = True

        if args.port:
            settings.transport.http_port = args.port

        if args.log_level:
            settings.logging.level = args.log_level  # type: ignore

        # Setup logging
        setup_logging(
            level=settings.logging.level,
            format_type=settings.logging.format,
            output=settings.logging.output,
            file_path=str(settings.logging.file_path) if settings.logging.file_path else None,
            max_size_mb=settings.logging.max_size_mb,
            backup_count=settings.logging.backup_count,
        )

        # Start server
        asyncio.run(start_server(settings))
        return 0

    except ConfigurationError as e:
        print(f"Configuration error: {e.message}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
        return 0
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
