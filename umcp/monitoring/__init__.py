"""Monitoring and metrics collection for UMCP."""

from typing import Optional

from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client import CollectorRegistry

# Create a custom registry
registry = CollectorRegistry()

# Request metrics
http_requests_total = Counter(
    'umcp_http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status'],
    registry=registry
)

http_request_duration_seconds = Histogram(
    'umcp_http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint'],
    registry=registry
)

# Tool execution metrics
tool_executions_total = Counter(
    'umcp_tool_executions_total',
    'Total tool executions',
    ['tool_name', 'status'],
    registry=registry
)

tool_execution_duration_seconds = Histogram(
    'umcp_tool_execution_duration_seconds',
    'Tool execution duration in seconds',
    ['tool_name'],
    registry=registry
)

# Resource access metrics
resource_accesses_total = Counter(
    'umcp_resource_accesses_total',
    'Total resource accesses',
    ['resource_type', 'status'],
    registry=registry
)

# Authentication metrics
auth_attempts_total = Counter(
    'umcp_auth_attempts_total',
    'Total authentication attempts',
    ['auth_type', 'status'],
    registry=registry
)

# System metrics
active_connections = Gauge(
    'umcp_active_connections',
    'Number of active connections',
    ['transport'],
    registry=registry
)

# Error metrics
errors_total = Counter(
    'umcp_errors_total',
    'Total errors',
    ['error_type', 'component'],
    registry=registry
)


def get_metrics() -> bytes:
    """Get Prometheus metrics in text format.
    
    Returns:
        Metrics in Prometheus text format
    """
    return generate_latest(registry)


def get_content_type() -> str:
    """Get the content type for Prometheus metrics.
    
    Returns:
        Content type string
    """
    return CONTENT_TYPE_LATEST
