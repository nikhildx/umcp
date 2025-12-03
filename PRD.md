# Product Requirements Document: Ubuntu OS MCP Server

## Executive Summary

### Overview
The Ubuntu OS MCP (Model Context Protocol) Server is a secure, modular system administration tool that exposes operating system capabilities through standardized MCP interfaces. It enables AI assistants and automation tools to safely interact with Ubuntu Linux systems through authenticated, whitelisted operations.

### Vision
Create a production-ready MCP server that bridges AI assistants with Linux system administration, enabling secure, automated operations while maintaining strict security controls and extensibility for future enhancements.

### Key Objectives
- **Security First**: Implement robust authentication and authorization with command/path whitelisting
- **Multi-Protocol Support**: Expose MCP APIs via stdio, SSE (Server-Sent Events), and HTTP/REST
- **Modular Architecture**: Clean separation of concerns for easy maintenance and extension
- **Standards Compliance**: Full MCP specification and OpenAPI 3.0 compliance
- **Future-Ready**: Extensible design to support Docker CLI and other Linux variants

---

## Product Context

### Target Users
1. **DevOps Engineers**: Automating routine system administration tasks
2. **SRE Teams**: Monitoring and managing production Linux servers
3. **AI Assistant Developers**: Building intelligent system administration tools
4. **System Administrators**: Streamlining repetitive operations

### Use Cases

#### UC-1: System Monitoring and Diagnostics
**Actor**: DevOps Engineer  
**Goal**: Monitor system health and diagnose issues  
**Flow**:
1. Query disk usage across mounted volumes
2. Check memory and CPU utilization
3. Review running processes and resource consumption
4. Examine network connections and listening ports
5. Analyze system logs for errors

**MCP Tools Used**: `get_disk_usage`, `get_memory_info`, `list_processes`, `get_network_stats`, `read_logs`

#### UC-2: User and Permission Management
**Actor**: System Administrator  
**Goal**: Manage users and file permissions securely  
**Flow**:
1. List current system users and groups
2. Modify file permissions on specific directories
3. Change ownership of application files
4. Verify permission changes

**MCP Tools Used**: `list_users`, `change_permissions`, `change_ownership`, `get_file_info`

#### UC-3: Application Deployment
**Actor**: SRE Team  
**Goal**: Deploy and configure applications  
**Flow**:
1. Update package repositories
2. Install required dependencies
3. Clone application repository via git
4. Set correct permissions and ownership
5. Manage systemd services
6. Verify deployment status

**MCP Tools Used**: `apt_update`, `apt_install`, `git_clone`, `change_ownership`, `systemctl_control`, `get_service_status`

#### UC-4: Log Management and Cleanup
**Actor**: DevOps Engineer  
**Goal**: Manage disk space by cleaning old logs  
**Flow**:
1. Check disk usage on log partitions
2. List files in whitelisted log directories
3. Remove old log files based on age
4. Verify disk space recovery

**MCP Tools Used**: `get_disk_usage`, `list_directory`, `cleanup_logs`, `get_disk_usage`

#### UC-5: Troubleshooting Network Issues
**Actor**: SRE Team  
**Goal**: Diagnose network connectivity problems  
**Flow**:
1. Check listening ports and services
2. Identify processes using specific ports
3. Review active network connections
4. Examine firewall rules
5. Test service connectivity

**MCP Tools Used**: `netstat_info`, `lsof_query`, `get_network_stats`, `systemctl_status`

#### UC-6: Git Repository Management
**Actor**: DevOps Engineer  
**Goal**: Manage code repositories on server  
**Flow**:
1. Clone repository to whitelisted directory
2. Pull latest changes
3. Check repository status
4. View commit history
5. Switch branches

**MCP Tools Used**: `git_clone`, `git_pull`, `git_status`, `git_log`, `git_checkout`

---

## Technical Requirements

### Functional Requirements

#### FR-1: MCP Protocol Support
- **FR-1.1**: Support stdio transport for local MCP clients
- **FR-1.2**: Support SSE transport for web-based clients
- **FR-1.3**: Support HTTP/REST transport with OpenAPI 3.0 specification
- **FR-1.4**: Implement all three MCP primitives: Tools, Resources, Prompts

#### FR-2: System Operations
- **FR-2.1**: Execute whitelisted shell commands with parameter validation
- **FR-2.2**: Retrieve disk usage for all mounted volumes
- **FR-2.3**: List directory contents with filtering options
- **FR-2.4**: Manage file permissions (chmod operations)
- **FR-2.5**: Manage file ownership (chown operations)
- **FR-2.6**: Execute git commands (clone, pull, status, log, checkout)
- **FR-2.7**: Retrieve process information (ps, top data)
- **FR-2.8**: Retrieve memory statistics
- **FR-2.9**: Clean up log directories based on age/size criteria
- **FR-2.10**: Execute apt package management (update, install)
- **FR-2.11**: Query network statistics (netstat)
- **FR-2.12**: Query open files and ports (lsof)
- **FR-2.13**: Manage systemd services (start, stop, status, restart)
- **FR-2.14**: Retrieve user and group information

#### FR-3: Security and Authentication
- **FR-3.1**: API key-based authentication for HTTP/SSE transports
- **FR-3.2**: Token-based authentication with expiration
- **FR-3.3**: Command whitelist validation before execution
- **FR-3.4**: Path whitelist validation for file operations
- **FR-3.5**: User whitelist for user-related operations
- **FR-3.6**: Audit logging of all operations
- **FR-3.7**: Rate limiting per client/token

#### FR-4: Configuration Management
- **FR-4.1**: YAML-based configuration file
- **FR-4.2**: Environment variable override support
- **FR-4.3**: Hot-reload of configuration without restart
- **FR-4.4**: Validation of configuration on startup
- **FR-4.5**: Default secure configuration

#### FR-5: MCP Resources
- **FR-5.1**: Expose system information as resources
- **FR-5.2**: Expose log files as readable resources
- **FR-5.3**: Expose configuration files as resources
- **FR-5.4**: Resource URI templating support

#### FR-6: MCP Prompts
- **FR-6.1**: Provide system diagnostics prompt templates
- **FR-6.2**: Provide deployment workflow prompts
- **FR-6.3**: Provide troubleshooting guide prompts

### Non-Functional Requirements

#### NFR-1: Performance
- **NFR-1.1**: Command execution response time < 5 seconds for 95th percentile
- **NFR-1.2**: Support concurrent requests (minimum 10 simultaneous operations)
- **NFR-1.3**: Memory footprint < 100MB under normal load

#### NFR-2: Security
- **NFR-2.1**: No command injection vulnerabilities
- **NFR-2.2**: No path traversal vulnerabilities
- **NFR-2.3**: Secure credential storage (no plaintext secrets)
- **NFR-2.4**: TLS support for HTTP/SSE transports

#### NFR-3: Reliability
- **NFR-3.1**: Graceful error handling with descriptive messages
- **NFR-3.2**: Automatic recovery from transient failures
- **NFR-3.3**: Comprehensive logging for debugging

#### NFR-4: Maintainability
- **NFR-4.1**: Modular architecture with clear interfaces
- **NFR-4.2**: Comprehensive unit test coverage (>80%)
- **NFR-4.3**: Integration tests for critical paths
- **NFR-4.4**: Clear documentation and code comments

#### NFR-5: Extensibility
- **NFR-5.1**: Plugin architecture for adding new commands
- **NFR-5.2**: Support for custom transport adapters
- **NFR-5.3**: Extensible authentication mechanisms

---

## Technology Stack

### Core Technologies

#### Python 3.11+
**Rationale**: 
- Modern async/await support for concurrent operations
- Rich ecosystem for system administration
- Excellent FastAPI and FastMCP integration
- Strong typing with type hints for maintainability

#### FastAPI
**Rationale**:
- High-performance async web framework
- Automatic OpenAPI 3.0 specification generation
- Built-in request validation with Pydantic
- Native SSE support
- Excellent documentation and community

#### FastMCP
**Rationale**:
- Purpose-built for MCP server implementation
- Handles MCP protocol complexities
- Supports multiple transports (stdio, SSE, HTTP)
- Active development and MCP spec compliance

### Supporting Libraries

#### Pydantic v2
- Configuration management with validation
- Request/response schema definition
- Type-safe settings management

#### PyYAML
- Configuration file parsing
- Human-readable configuration format

#### python-jose / PyJWT
- JWT token generation and validation
- Secure authentication implementation

#### psutil
- Cross-platform system and process utilities
- Memory, CPU, disk, network statistics

#### aiofiles
- Async file I/O operations
- Non-blocking file reading for logs

#### uvicorn
- ASGI server for FastAPI
- Production-ready with good performance

### Development Tools

#### pytest
- Unit and integration testing
- Async test support with pytest-asyncio

#### black + ruff
- Code formatting and linting
- Consistent code style

#### mypy
- Static type checking
- Catch type errors before runtime

#### httpx
- HTTP client for testing
- Async support for integration tests

---

## System Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        CLI[MCP CLI Client]
        WEB[Web Client]
        AI[AI Assistant]
    end
    
    subgraph "Transport Layer"
        STDIO[Stdio Transport]
        SSE[SSE Transport]
        HTTP[HTTP/REST Transport]
    end
    
    subgraph "Security Layer"
        AUTH[Authentication]
        AUTHZ[Authorization]
        VALID[Validation]
        AUDIT[Audit Logger]
    end
    
    subgraph "Core MCP Layer"
        ROUTER[MCP Router]
        TOOLS[Tools Handler]
        RESOURCES[Resources Handler]
        PROMPTS[Prompts Handler]
    end
    
    subgraph "Service Layer"
        SYSCMD[System Commands]
        FSMGR[Filesystem Manager]
        PROCMGR[Process Manager]
        NETMGR[Network Manager]
        PKGMGR[Package Manager]
        GITMGR[Git Manager]
    end
    
    subgraph "OS Layer"
        SHELL[Shell Executor]
        FS[Filesystem]
        PROC[Processes]
        NET[Network]
    end
    
    CLI --> STDIO
    WEB --> SSE
    AI --> HTTP
    
    STDIO --> AUTH
    SSE --> AUTH
    HTTP --> AUTH
    
    AUTH --> AUTHZ
    AUTHZ --> VALID
    VALID --> AUDIT
    
    AUDIT --> ROUTER
    
    ROUTER --> TOOLS
    ROUTER --> RESOURCES
    ROUTER --> PROMPTS
    
    TOOLS --> SYSCMD
    TOOLS --> FSMGR
    TOOLS --> PROCMGR
    TOOLS --> NETMGR
    TOOLS --> PKGMGR
    TOOLS --> GITMGR
    
    RESOURCES --> FSMGR
    RESOURCES --> SYSCMD
    
    SYSCMD --> SHELL
    FSMGR --> FS
    PROCMGR --> PROC
    NETMGR --> NET
    PKGMGR --> SHELL
    GITMGR --> SHELL
    
    SHELL --> FS
    SHELL --> PROC
    SHELL --> NET
```

### Component Architecture

```mermaid
graph LR
    subgraph "umcp Package Structure"
        subgraph "core/"
            SERVER[server.py]
            CONFIG[config.py]
            MODELS[models.py]
        end
        
        subgraph "transports/"
            T_STDIO[stdio.py]
            T_SSE[sse.py]
            T_HTTP[http.py]
            T_BASE[base.py]
        end
        
        subgraph "security/"
            S_AUTH[auth.py]
            S_AUTHZ[authorization.py]
            S_VALID[validator.py]
            S_AUDIT[audit.py]
        end
        
        subgraph "handlers/"
            H_TOOLS[tools.py]
            H_RES[resources.py]
            H_PROMPT[prompts.py]
        end
        
        subgraph "services/"
            SV_CMD[command.py]
            SV_FS[filesystem.py]
            SV_PROC[process.py]
            SV_NET[network.py]
            SV_PKG[package.py]
            SV_GIT[git.py]
        end
        
        subgraph "utils/"
            U_EXEC[executor.py]
            U_LOG[logger.py]
            U_ERR[errors.py]
        end
    end
    
    SERVER --> T_BASE
    T_BASE --> T_STDIO
    T_BASE --> T_SSE
    T_BASE --> T_HTTP
    
    SERVER --> S_AUTH
    S_AUTH --> S_AUTHZ
    S_AUTHZ --> S_VALID
    S_VALID --> S_AUDIT
    
    SERVER --> H_TOOLS
    SERVER --> H_RES
    SERVER --> H_PROMPT
    
    H_TOOLS --> SV_CMD
    H_TOOLS --> SV_FS
    H_TOOLS --> SV_PROC
    H_TOOLS --> SV_NET
    H_TOOLS --> SV_PKG
    H_TOOLS --> SV_GIT
    
    SV_CMD --> U_EXEC
    SV_FS --> U_EXEC
    SV_GIT --> U_EXEC
    SV_PKG --> U_EXEC
```

### Security Architecture

```mermaid
graph TD
    REQUEST[Incoming Request]
    
    REQUEST --> AUTH_CHECK{Authenticated?}
    AUTH_CHECK -->|No| REJECT_AUTH[401 Unauthorized]
    AUTH_CHECK -->|Yes| EXTRACT[Extract User Context]
    
    EXTRACT --> AUTHZ_CHECK{Authorized for Tool?}
    AUTHZ_CHECK -->|No| REJECT_AUTHZ[403 Forbidden]
    AUTHZ_CHECK -->|Yes| VALIDATE
    
    VALIDATE[Validate Parameters]
    VALIDATE --> CMD_CHECK{Command Whitelisted?}
    CMD_CHECK -->|No| REJECT_CMD[400 Invalid Command]
    CMD_CHECK -->|Yes| PATH_CHECK
    
    PATH_CHECK{Path Whitelisted?}
    PATH_CHECK -->|No| REJECT_PATH[400 Invalid Path]
    PATH_CHECK -->|Yes| USER_CHECK
    
    USER_CHECK{User Whitelisted?}
    USER_CHECK -->|No| REJECT_USER[400 Invalid User]
    USER_CHECK -->|Yes| SANITIZE
    
    SANITIZE[Sanitize Input]
    SANITIZE --> AUDIT_LOG[Log Request]
    AUDIT_LOG --> EXECUTE[Execute Operation]
    EXECUTE --> AUDIT_RESULT[Log Result]
    AUDIT_RESULT --> RESPONSE[Return Response]
```

### Data Flow - Tool Execution

```mermaid
sequenceDiagram
    participant Client
    participant Transport
    participant Auth
    participant Validator
    participant ToolHandler
    participant Service
    participant Executor
    participant OS
    
    Client->>Transport: MCP Tool Request
    Transport->>Auth: Authenticate
    Auth-->>Transport: Auth Context
    Transport->>Validator: Validate Request
    Validator->>Validator: Check Whitelists
    Validator-->>Transport: Validation Result
    Transport->>ToolHandler: Route to Tool
    ToolHandler->>Service: Call Service Method
    Service->>Executor: Execute Command
    Executor->>OS: Run Shell Command
    OS-->>Executor: Command Output
    Executor-->>Service: Parsed Result
    Service-->>ToolHandler: Service Response
    ToolHandler-->>Transport: MCP Response
    Transport-->>Client: JSON Response
```

---

## Security Design

### Authentication Mechanisms

#### 1. API Key Authentication (HTTP/SSE)
```yaml
# Configuration
auth:
  type: api_key
  header_name: X-API-Key
  keys:
    - key: "sk_prod_abc123..."
      name: "production-client"
      permissions: ["read", "write"]
      expires: "2025-12-31"
```

**Flow**:
1. Client includes API key in request header
2. Server validates key against configured keys
3. Server checks key expiration and permissions
4. Server creates auth context for request

#### 2. JWT Token Authentication (HTTP/SSE)
```yaml
# Configuration
auth:
  type: jwt
  secret_key: "${JWT_SECRET}"
  algorithm: HS256
  expiration: 3600  # 1 hour
```

**Flow**:
1. Client authenticates via `/auth/token` endpoint
2. Server issues JWT with claims (user, permissions, expiry)
3. Client includes JWT in Authorization header
4. Server validates JWT signature and expiration
5. Server extracts claims for authorization

#### 3. No Authentication (stdio - local only)
- Stdio transport assumes local trust
- Relies on OS-level permissions
- Suitable for single-user development

### Authorization Model

#### Role-Based Access Control (RBAC)

**Roles**:
- **admin**: Full access to all tools and operations
- **operator**: Read/write access, no destructive operations
- **reader**: Read-only access to system information
- **deployer**: Application deployment operations only

**Permission Matrix**:

| Tool Category | admin | operator | reader | deployer |
|--------------|-------|----------|--------|----------|
| Disk Usage | ✓ | ✓ | ✓ | ✓ |
| Directory List | ✓ | ✓ | ✓ | ✓ |
| Process Info | ✓ | ✓ | ✓ | ✓ |
| Memory Info | ✓ | ✓ | ✓ | ✓ |
| Network Stats | ✓ | ✓ | ✓ | ✓ |
| Change Permissions | ✓ | ✓ | ✗ | ✓ |
| Change Ownership | ✓ | ✓ | ✗ | ✓ |
| Git Operations | ✓ | ✓ | ✗ | ✓ |
| Package Install | ✓ | ✗ | ✗ | ✓ |
| Service Control | ✓ | ✗ | ✗ | ✗ |
| Log Cleanup | ✓ | ✓ | ✗ | ✗ |

### Whitelisting Configuration

```yaml
# config/whitelist.yaml
whitelists:
  commands:
    # Allowed base commands (without arguments)
    - df
    - ls
    - du
    - ps
    - free
    - netstat
    - lsof
    - git
    - apt
    - systemctl
    - chmod
    - chown
    - cat
    - tail
    - head
    
  paths:
    # Allowed directories for file operations
    - /var/log/applications
    - /opt/applications
    - /home/deploy
    - /tmp/deploy
    # Deny patterns
    deny:
      - /etc/shadow
      - /etc/passwd
      - /root
      - /home/*/.ssh
      
  users:
    # Allowed users for chown operations
    - www-data
    - deploy
    - application
    - ubuntu
    
  git_repositories:
    # Allowed git repository URLs
    - https://github.com/myorg/*
    - git@github.com:myorg/*
    
  apt_packages:
    # Allowed packages for installation
    - nginx
    - postgresql
    - redis-server
    - python3-*
    - nodejs
```

### Input Validation and Sanitization

**Command Injection Prevention**:
```python
# Use subprocess with list arguments (not shell=True)
# Validate against whitelist
# Escape special characters
# Use absolute paths
```

**Path Traversal Prevention**:
```python
# Resolve to absolute path
# Check against whitelist
# Prevent .. sequences
# Validate path exists within allowed directories
```

### Audit Logging

**Log Format**:
```json
{
  "timestamp": "2025-12-02T17:15:30Z",
  "request_id": "req_abc123",
  "user": "api_key:production-client",
  "tool": "change_permissions",
  "parameters": {
    "path": "/opt/applications/myapp",
    "mode": "755"
  },
  "result": "success",
  "execution_time_ms": 45,
  "ip_address": "192.168.1.100"
}
```

**Audit Events**:
- Authentication attempts (success/failure)
- Authorization failures
- Tool executions
- Configuration changes
- Security violations
- Errors and exceptions

---

## Configuration Management

### Configuration File Structure

```yaml
# config/server.yaml

server:
  name: "Ubuntu OS MCP Server"
  version: "1.0.0"
  environment: "production"  # development, staging, production
  
transports:
  stdio:
    enabled: true
    
  sse:
    enabled: true
    host: "0.0.0.0"
    port: 8000
    path: "/sse"
    
  http:
    enabled: true
    host: "0.0.0.0"
    port: 8000
    openapi_path: "/openapi.json"
    docs_path: "/docs"
    
security:
  auth:
    type: "jwt"  # api_key, jwt, none
    jwt_secret: "${JWT_SECRET}"
    jwt_algorithm: "HS256"
    jwt_expiration: 3600
    api_keys_file: "config/api_keys.yaml"
    
  rate_limiting:
    enabled: true
    requests_per_minute: 60
    
  tls:
    enabled: false
    cert_file: "certs/server.crt"
    key_file: "certs/server.key"
    
whitelists:
  config_file: "config/whitelist.yaml"
  reload_interval: 300  # seconds
  
logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  format: "json"  # json, text
  output: "file"  # file, stdout, both
  file_path: "/var/log/umcp/server.log"
  audit_file: "/var/log/umcp/audit.log"
  max_size_mb: 100
  backup_count: 5
  
performance:
  max_concurrent_requests: 20
  command_timeout: 30  # seconds
  max_output_size: 1048576  # 1MB
  
features:
  hot_reload: true
  metrics: true
  health_check: true
```

### Environment Variable Overrides

```bash
# .env file
UMCP_JWT_SECRET=your-secret-key-here
UMCP_ENVIRONMENT=production
UMCP_LOG_LEVEL=INFO
UMCP_HTTP_PORT=8000
UMCP_ENABLE_TLS=true
```

### Configuration Validation

- Schema validation on startup
- Type checking for all values
- Required field verification
- Range validation for numeric values
- Path existence validation
- Fail-fast on invalid configuration

---

## Implementation Plan

### Phase 1: Foundation (Weeks 1-2)

#### Milestone 1.1: Project Setup
**Deliverables**:
- [x] Project structure and directory layout
- [x] Python package configuration (pyproject.toml)
- [x] Development environment setup
- [x] CI/CD pipeline configuration
- [x] Documentation structure

**Tasks**:
1. Initialize Python project with Poetry/pip
2. Set up pre-commit hooks (black, ruff, mypy)
3. Configure pytest and coverage
4. Create README and CONTRIBUTING guides
5. Set up GitHub Actions for CI

#### Milestone 1.2: Core Models and Configuration
**Deliverables**:
- Configuration management system
- Core data models (Pydantic)
- Error handling framework
- Logging infrastructure

**Files to Create**:
- `umcp/core/config.py` - Configuration loader and validator
- `umcp/core/models.py` - Pydantic models for requests/responses
- `umcp/utils/errors.py` - Custom exception classes
- `umcp/utils/logger.py` - Logging setup and utilities
- `config/server.yaml` - Default configuration
- `config/whitelist.yaml` - Default whitelists

#### Milestone 1.3: Command Executor
**Deliverables**:
- Safe shell command execution
- Output parsing and formatting
- Timeout handling
- Error capture and reporting

**Files to Create**:
- `umcp/utils/executor.py` - Shell command executor
- `tests/test_executor.py` - Executor unit tests

### Phase 2: Security Layer (Weeks 3-4)

#### Milestone 2.1: Authentication
**Deliverables**:
- API key authentication
- JWT token authentication
- Token generation and validation
- Authentication middleware

**Files to Create**:
- `umcp/security/auth.py` - Authentication handlers
- `umcp/security/tokens.py` - JWT utilities
- `tests/test_auth.py` - Authentication tests

#### Milestone 2.2: Authorization and Validation
**Deliverables**:
- RBAC implementation
- Whitelist validation
- Input sanitization
- Path traversal prevention

**Files to Create**:
- `umcp/security/authorization.py` - RBAC logic
- `umcp/security/validator.py` - Input validation
- `umcp/security/whitelist.py` - Whitelist manager
- `tests/test_authorization.py` - Authorization tests
- `tests/test_validator.py` - Validation tests

#### Milestone 2.3: Audit Logging
**Deliverables**:
- Audit event logging
- Structured log format
- Log rotation
- Security event tracking

**Files to Create**:
- `umcp/security/audit.py` - Audit logger
- `tests/test_audit.py` - Audit tests

### Phase 3: Service Layer (Weeks 5-6)

#### Milestone 3.1: Filesystem Services
**Deliverables**:
- Directory listing
- File permissions management
- Ownership management
- Disk usage queries

**Files to Create**:
- `umcp/services/filesystem.py` - Filesystem operations
- `tests/test_filesystem.py` - Filesystem tests

#### Milestone 3.2: Process and System Services
**Deliverables**:
- Process information retrieval
- Memory statistics
- System information
- User management queries

**Files to Create**:
- `umcp/services/process.py` - Process operations
- `umcp/services/system.py` - System information
- `tests/test_process.py` - Process tests
- `tests/test_system.py` - System tests

#### Milestone 3.3: Network Services
**Deliverables**:
- Network statistics
- Port information (netstat)
- Open files and connections (lsof)

**Files to Create**:
- `umcp/services/network.py` - Network operations
- `tests/test_network.py` - Network tests

#### Milestone 3.4: Package and Git Services
**Deliverables**:
- APT package management
- Git repository operations
- Service management (systemctl)

**Files to Create**:
- `umcp/services/package.py` - Package management
- `umcp/services/git.py` - Git operations
- `umcp/services/service.py` - Systemd service management
- `tests/test_package.py` - Package tests
- `tests/test_git.py` - Git tests
- `tests/test_service.py` - Service tests

### Phase 4: MCP Layer (Weeks 7-8)

#### Milestone 4.1: MCP Tools Handler
**Deliverables**:
- Tool registration system
- Tool parameter validation
- Tool execution routing
- Error handling and responses

**Files to Create**:
- `umcp/handlers/tools.py` - MCP tools handler
- `umcp/handlers/registry.py` - Tool registry
- `tests/test_tools.py` - Tools handler tests

**Tools to Implement**:
1. `get_disk_usage` - Disk usage information
2. `list_directory` - Directory contents
3. `get_file_info` - File metadata
4. `change_permissions` - Modify file permissions
5. `change_ownership` - Modify file ownership
6. `list_processes` - Running processes
7. `get_memory_info` - Memory statistics
8. `get_system_info` - System information
9. `list_users` - User accounts
10. `get_network_stats` - Network statistics
11. `netstat_query` - Netstat information
12. `lsof_query` - Open files and ports
13. `git_clone` - Clone repository
14. `git_pull` - Pull changes
15. `git_status` - Repository status
16. `git_log` - Commit history
17. `git_checkout` - Switch branches
18. `apt_update` - Update package lists
19. `apt_install` - Install packages
20. `systemctl_control` - Control services
21. `systemctl_status` - Service status
22. `cleanup_logs` - Clean log directories
23. `execute_command` - Execute whitelisted command

#### Milestone 4.2: MCP Resources Handler
**Deliverables**:
- Resource registration
- Resource URI templating
- Resource content retrieval
- Resource listing

**Files to Create**:
- `umcp/handlers/resources.py` - MCP resources handler
- `tests/test_resources.py` - Resources handler tests

**Resources to Implement**:
1. `system://info` - System information
2. `system://disk` - Disk usage
3. `system://memory` - Memory statistics
4. `logs://{path}` - Log file contents
5. `config://server` - Server configuration
6. `config://whitelist` - Whitelist configuration

#### Milestone 4.3: MCP Prompts Handler
**Deliverables**:
- Prompt templates
- Prompt parameter substitution
- Prompt listing and retrieval

**Files to Create**:
- `umcp/handlers/prompts.py` - MCP prompts handler
- `umcp/prompts/` - Prompt template directory
- `tests/test_prompts.py` - Prompts handler tests

**Prompts to Implement**:
1. `diagnose_system` - System health diagnostics
2. `deploy_application` - Application deployment workflow
3. `troubleshoot_network` - Network troubleshooting guide
4. `manage_logs` - Log management workflow
5. `security_audit` - Security audit checklist

### Phase 5: Transport Layer (Weeks 9-10)

#### Milestone 5.1: Base Transport
**Deliverables**:
- Abstract transport interface
- Common transport utilities
- Request/response handling

**Files to Create**:
- `umcp/transports/base.py` - Base transport class
- `tests/test_transport_base.py` - Base transport tests

#### Milestone 5.2: Stdio Transport
**Deliverables**:
- Stdio MCP server
- JSON-RPC over stdio
- Local client support

**Files to Create**:
- `umcp/transports/stdio.py` - Stdio transport
- `tests/test_stdio.py` - Stdio transport tests

#### Milestone 5.3: HTTP/REST Transport
**Deliverables**:
- FastAPI application
- OpenAPI 3.0 specification
- RESTful endpoints
- Authentication middleware

**Files to Create**:
- `umcp/transports/http.py` - HTTP transport
- `umcp/api/routes.py` - API route definitions
- `tests/test_http.py` - HTTP transport tests

#### Milestone 5.4: SSE Transport
**Deliverables**:
- Server-Sent Events endpoint
- Event streaming
- Connection management

**Files to Create**:
- `umcp/transports/sse.py` - SSE transport
- `tests/test_sse.py` - SSE transport tests

### Phase 6: Integration and Testing (Weeks 11-12)

#### Milestone 6.1: Core Server
**Deliverables**:
- Main server application
- Transport orchestration
- Graceful shutdown
- Health checks

**Files to Create**:
- `umcp/core/server.py` - Main server class
- `umcp/main.py` - Entry point
- `tests/test_server.py` - Server integration tests

#### Milestone 6.2: Integration Tests
**Deliverables**:
- End-to-end test scenarios
- Multi-transport tests
- Security tests
- Performance tests

**Files to Create**:
- `tests/integration/test_e2e.py` - End-to-end tests
- `tests/integration/test_security.py` - Security integration tests
- `tests/integration/test_performance.py` - Performance tests

#### Milestone 6.3: Documentation
**Deliverables**:
- API documentation
- User guide
- Administrator guide
- Security guide
- Development guide

**Files to Create**:
- `docs/api.md` - API reference
- `docs/user-guide.md` - User documentation
- `docs/admin-guide.md` - Administration guide
- `docs/security.md` - Security documentation
- `docs/development.md` - Developer guide

### Phase 7: Deployment and Operations (Week 13)

#### Milestone 7.1: Deployment Artifacts
**Deliverables**:
- Docker container
- Systemd service file
- Installation script
- Configuration templates

**Files to Create**:
- `Dockerfile` - Container image
- `docker-compose.yaml` - Docker Compose configuration
- `deploy/systemd/umcp.service` - Systemd unit file
- `deploy/install.sh` - Installation script
- `deploy/config/` - Configuration templates

#### Milestone 7.2: Monitoring and Observability
**Deliverables**:
- Prometheus metrics
- Health check endpoint
- Readiness probe
- Logging integration

**Files to Create**:
- `umcp/monitoring/metrics.py` - Prometheus metrics
- `umcp/monitoring/health.py` - Health checks

### Phase 8: Future Enhancements (Post-MVP)

#### Docker Extension (Weeks 14-16)
**Deliverables**:
- Docker CLI integration
- Container management tools
- Image operations
- Docker Compose support

**Files to Create**:
- `umcp/services/docker.py` - Docker operations
- `umcp/extensions/docker/` - Docker extension module

#### Multi-Distribution Support (Weeks 17-18)
**Deliverables**:
- RHEL/CentOS support (yum/dnf)
- Debian variant detection
- Distribution-specific commands
- Package manager abstraction

**Files to Create**:
- `umcp/services/package_manager.py` - Abstract package manager
- `umcp/services/yum.py` - YUM package manager
- `umcp/services/dnf.py` - DNF package manager

---

## Testing Strategy

### Unit Tests
**Coverage Target**: >80%

**Scope**:
- Individual service methods
- Validation logic
- Authentication/authorization
- Configuration parsing
- Command execution

**Tools**: pytest, pytest-cov, pytest-asyncio

### Integration Tests
**Scope**:
- End-to-end tool execution
- Multi-component workflows
- Transport layer integration
- Security layer integration

**Tools**: pytest, httpx, Docker (for isolated testing)

### Security Tests
**Scope**:
- Command injection attempts
- Path traversal attempts
- Authentication bypass attempts
- Authorization violations
- Rate limiting

**Tools**: pytest, custom security test suite

### Performance Tests
**Scope**:
- Concurrent request handling
- Response time benchmarks
- Memory usage profiling
- Command execution timeouts

**Tools**: pytest-benchmark, locust, memory_profiler

### Manual Testing
**Scope**:
- Real Ubuntu system testing
- MCP client integration
- User acceptance testing
- Security audit

---

## Deployment Architecture

### Deployment Options

#### Option 1: Systemd Service (Recommended for Production)
```bash
# Install as system service
sudo cp deploy/systemd/umcp.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable umcp
sudo systemctl start umcp
```

**Pros**:
- Native Linux integration
- Automatic startup on boot
- Log management via journald
- Resource limits via systemd

#### Option 2: Docker Container
```bash
# Run as container
docker-compose up -d
```

**Pros**:
- Isolated environment
- Easy deployment
- Portable across systems
- Version management

#### Option 3: Standalone Process
```bash
# Run directly
python -m umcp --config config/server.yaml
```

**Pros**:
- Simple development
- Easy debugging
- No system dependencies

### Network Architecture

```mermaid
graph TB
    subgraph "External Network"
        CLIENT[MCP Clients]
        AI[AI Assistants]
    end
    
    subgraph "DMZ / Edge"
        LB[Load Balancer]
        FW[Firewall]
    end
    
    subgraph "Application Tier"
        UMCP1[UMCP Server 1]
        UMCP2[UMCP Server 2]
        UMCP3[UMCP Server 3]
    end
    
    subgraph "Monitoring"
        PROM[Prometheus]
        GRAF[Grafana]
        LOG[Log Aggregator]
    end
    
    CLIENT --> FW
    AI --> FW
    FW --> LB
    LB --> UMCP1
    LB --> UMCP2
    LB --> UMCP3
    
    UMCP1 --> PROM
    UMCP2 --> PROM
    UMCP3 --> PROM
    
    UMCP1 --> LOG
    UMCP2 --> LOG
    UMCP3 --> LOG
    
    PROM --> GRAF
```

---

## Risk Assessment and Mitigation

### Risk Matrix

| Risk | Likelihood | Impact | Severity | Mitigation |
|------|-----------|--------|----------|------------|
| Command injection vulnerability | Medium | Critical | High | Input validation, whitelist enforcement, no shell=True |
| Unauthorized access | Medium | Critical | High | Strong authentication, RBAC, audit logging |
| Path traversal attack | Medium | High | High | Path validation, whitelist enforcement |
| Resource exhaustion (DoS) | Medium | Medium | Medium | Rate limiting, timeouts, resource limits |
| Configuration errors | High | Medium | Medium | Schema validation, safe defaults, documentation |
| Privilege escalation | Low | Critical | Medium | Principle of least privilege, user whitelisting |
| Dependency vulnerabilities | Medium | Medium | Medium | Regular updates, security scanning, pinned versions |
| Log file exposure | Low | Medium | Low | Proper file permissions, whitelist validation |

### Security Hardening Checklist

- [ ] Run server with non-root user
- [ ] Use virtual environment for Python dependencies
- [ ] Enable TLS for HTTP/SSE transports
- [ ] Implement rate limiting
- [ ] Set command execution timeouts
- [ ] Limit output size to prevent memory exhaustion
- [ ] Use secure random for token generation
- [ ] Store secrets in environment variables, not config files
- [ ] Implement audit logging for all operations
- [ ] Regular security updates for dependencies
- [ ] Firewall rules to restrict access
- [ ] SELinux/AppArmor policies (future)

---

## Success Metrics

### Functional Metrics
- **Tool Coverage**: 23+ MCP tools implemented
- **Resource Coverage**: 6+ MCP resources available
- **Prompt Coverage**: 5+ prompt templates
- **Transport Support**: 3 transports (stdio, HTTP, SSE)

### Quality Metrics
- **Test Coverage**: >80% code coverage
- **Security**: Zero critical vulnerabilities
- **Documentation**: 100% public API documented
- **Code Quality**: Passes all linting and type checks

### Performance Metrics
- **Response Time**: <5s for 95th percentile
- **Throughput**: >10 concurrent requests
- **Uptime**: >99.9% availability
- **Memory**: <100MB under normal load

### Adoption Metrics
- **GitHub Stars**: Target 100+ in first 6 months
- **Contributors**: 5+ external contributors
- **Issues Resolved**: >90% within 30 days
- **Documentation Views**: Track usage patterns

---

## Appendices

### Appendix A: MCP Tool Specifications

#### Tool: get_disk_usage
**Description**: Retrieve disk usage information for all mounted filesystems

**Parameters**:
```json
{
  "human_readable": {
    "type": "boolean",
    "description": "Format sizes in human-readable format (GB, MB)",
    "default": true
  }
}
```

**Returns**:
```json
{
  "filesystems": [
    {
      "device": "/dev/sda1",
      "mount_point": "/",
      "total": "100GB",
      "used": "45GB",
      "available": "55GB",
      "use_percent": 45
    }
  ]
}
```

#### Tool: change_permissions
**Description**: Change file or directory permissions

**Parameters**:
```json
{
  "path": {
    "type": "string",
    "description": "Absolute path to file or directory",
    "required": true
  },
  "mode": {
    "type": "string",
    "description": "Permission mode (e.g., '755', '644')",
    "required": true,
    "pattern": "^[0-7]{3,4}$"
  },
  "recursive": {
    "type": "boolean",
    "description": "Apply recursively to directories",
    "default": false
  }
}
```

**Returns**:
```json
{
  "success": true,
  "path": "/opt/applications/myapp",
  "old_mode": "644",
  "new_mode": "755"
}
```

### Appendix B: Configuration Examples

#### Development Configuration
```yaml
server:
  environment: development
  
transports:
  stdio:
    enabled: true
  http:
    enabled: true
    port: 8000
    
security:
  auth:
    type: none
  rate_limiting:
    enabled: false
    
logging:
  level: DEBUG
  output: stdout
```

#### Production Configuration
```yaml
server:
  environment: production
  
transports:
  stdio:
    enabled: false
  http:
    enabled: true
    host: 127.0.0.1
    port: 8000
  sse:
    enabled: true
    
security:
  auth:
    type: jwt
    jwt_secret: "${JWT_SECRET}"
  rate_limiting:
    enabled: true
    requests_per_minute: 60
  tls:
    enabled: true
    cert_file: "/etc/umcp/certs/server.crt"
    key_file: "/etc/umcp/certs/server.key"
    
logging:
  level: INFO
  format: json
  output: file
  file_path: "/var/log/umcp/server.log"
```

### Appendix C: API Examples

#### HTTP REST API
```bash
# Authenticate
curl -X POST http://localhost:8000/auth/token \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "secret"}'

# Response: {"access_token": "eyJ0eXAi...", "token_type": "bearer"}

# Call tool
curl -X POST http://localhost:8000/tools/get_disk_usage \
  -H "Authorization: Bearer eyJ0eXAi..." \
  -H "Content-Type: application/json" \
  -d '{"human_readable": true}'
```

#### SSE API
```javascript
const eventSource = new EventSource('http://localhost:8000/sse?token=eyJ0eXAi...');

eventSource.addEventListener('tool_response', (event) => {
  const data = JSON.parse(event.data);
  console.log('Tool result:', data);
});

// Send tool request
fetch('http://localhost:8000/sse/tools/get_disk_usage', {
  method: 'POST',
  headers: {
    'Authorization': 'Bearer eyJ0eXAi...',
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({human_readable: true})
});
```

### Appendix D: Glossary

- **MCP**: Model Context Protocol - A standard for AI-system integration
- **FastMCP**: Python library for building MCP servers
- **SSE**: Server-Sent Events - HTTP-based event streaming
- **RBAC**: Role-Based Access Control
- **JWT**: JSON Web Token - Authentication token standard
- **OpenAPI**: API specification standard (formerly Swagger)
- **ASGI**: Asynchronous Server Gateway Interface
- **Stdio**: Standard input/output communication
- **Whitelist**: Approved list of allowed commands/paths/users

---

## Document Control

**Version**: 1.0  
**Date**: 2025-12-02  
**Author**: Product Team  
**Status**: Draft for Review  
**Next Review**: After stakeholder feedback

**Change Log**:
- 2025-12-02: Initial PRD creation
