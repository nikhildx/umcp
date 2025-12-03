# Testing Guide

This guide will walk you through testing the UMCP server on WSL2.

## Prerequisites

Ensure you're in the WSL2 environment and have activated the virtual environment:

```bash
cd /mnt/d/workspace/projects/agentic/umcp
source .venv/bin/activate
```

## Step 1: Run Unit Tests

Test individual components:

```bash
# Run all tests
pytest tests/ -v

# Run specific test files
pytest tests/test_executor.py -v
pytest tests/test_whitelist.py -v
pytest tests/test_security.py -v
pytest tests/test_services.py -v
```

## Step 2: Run Integration Tests

Test the full server integration:

```bash
pytest tests/test_integration.py -v
```

## Step 3: Run Demo Script

Test the server components manually:

```bash
python demo_wsl.py
```

Expected output:
- All 23 tools registered
- System info retrieved successfully
- Disk usage displayed
- Process list shown
- Network stats retrieved

## Step 4: Test HTTP Server (Optional)

If you want to test the HTTP transport:

### 4.1 Copy Example Config

```bash
cp config/server.example.yaml config/server.yaml
```

### 4.2 Start HTTP Server

```bash
python -m umcp.main --config config/server.yaml --http-port 8000
```

### 4.3 Test HTTP Endpoints (in another terminal)

```bash
# Health check
curl http://localhost:8000/health

# List tools (no auth required if auth_type is NONE)
curl http://localhost:8000/api/v1/tools

# Execute a tool
curl -X POST http://localhost:8000/api/v1/tools/get_system_info/execute \
  -H "Content-Type: application/json" \
  -d '{}'

# Get disk usage
curl -X POST http://localhost:8000/api/v1/tools/get_disk_usage/execute \
  -H "Content-Type: application/json" \
  -d '{"human_readable": true}'
```

## Step 5: Code Quality Checks

Run linting and type checking:

```bash
# Format code
black umcp/ tests/

# Lint code
ruff check umcp/ tests/

# Type check
mypy umcp/
```

## Expected Results

✅ **All unit tests pass**
✅ **Integration tests pass**
✅ **Demo script runs successfully**
✅ **23 tools registered**
✅ **HTTP server starts (if enabled)**
✅ **API endpoints respond correctly**

## Troubleshooting

### Import Errors
If you get import errors, ensure the package is installed in editable mode:
```bash
pip install -e .
```

### Permission Errors
Some tools may require elevated permissions. Run with sudo if needed:
```bash
sudo -E env PATH=$PATH python demo_wsl.py
```

### Missing Dependencies
Install missing dependencies:
```bash
pip install pytest pytest-asyncio psutil aiofiles
```
