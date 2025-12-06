"""Test script for MCP streamable HTTP endpoint."""

import asyncio
import json
import httpx


async def test_mcp_endpoint():
    """Test the MCP streamable HTTP endpoint."""
    base_url = "http://localhost:8089"
    
    print("=" * 60)
    print("Testing MCP Streamable HTTP Endpoint")
    print("=" * 60)
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Test 1: Initialize
        print("\n1. Testing initialize method...")
        response = await client.post(
            f"{base_url}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "test-client",
                        "version": "1.0.0"
                    }
                }
            },
            headers={"Content-Type": "application/json"}
        )
        print(f"Status: {response.status_code}")
        
        # Handle non-JSON responses
        try:
            result = response.json()
        except Exception as e:
            print(f"ERROR parsing JSON: {e}")
            print(f"Response content: {response.text}")
            print(f"Response headers: {dict(response.headers)}")
            return
        
        print(f"Response: {json.dumps(result, indent=2)}")
        
        # Extract session ID from headers
        session_id = response.headers.get("Mcp-Session-Id")
        print(f"Session ID: {session_id}")
        
        if not session_id:
            print("ERROR: No session ID returned!")
            return
        
        # Test 2: List tools
        print("\n2. Testing tools/list method...")
        response = await client.post(
            f"{base_url}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/list",
                "params": {}
            },
            headers={
                "Content-Type": "application/json",
                "Mcp-Session-Id": session_id
            }
        )
        print(f"Status: {response.status_code}")
        result = response.json()
        print(f"Number of tools: {len(result.get('result', {}).get('tools', []))}")
        if result.get('result', {}).get('tools'):
            print(f"First tool: {result['result']['tools'][0]['name']}")
        
        # Test 3: Call a tool
        print("\n3. Testing tools/call method (get_system_info)...")
        response = await client.post(
            f"{base_url}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "get_system_info",
                    "arguments": {}
                }
            },
            headers={
                "Content-Type": "application/json",
                "Mcp-Session-Id": session_id
            }
        )
        print(f"Status: {response.status_code}")
        result = response.json()
        if result.get('result'):
            print("Tool execution successful!")
            content = result['result'].get('content', [])
            if content:
                # Truncate output for readability
                text = content[0].get('text', '')
                print(f"Result preview: {text[:200]}...")
        elif result.get('error'):
            print(f"Error: {result['error']}")
        
        # Test 4: Batch request
        print("\n4. Testing batch request...")
        response = await client.post(
            f"{base_url}/mcp",
            json=[
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/list",
                    "params": {}
                },
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "resources/list",
                    "params": {}
                }
            ],
            headers={
                "Content-Type": "application/json",
                "Mcp-Session-Id": session_id
            }
        )
        print(f"Status: {response.status_code}")
        results = response.json()
        print(f"Batch responses received: {len(results)}")
        for i, res in enumerate(results):
            print(f"  Response {i+1} - ID: {res.get('id')}, Has result: {bool(res.get('result'))}")
        
        # Test 5: Resources list
        print("\n5. Testing resources/list method...")
        response = await client.post(
            f"{base_url}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 6,
                "method": "resources/list",
                "params": {}
            },
            headers={
                "Content-Type": "application/json",
                "Mcp-Session-Id": session_id
            }
        )
        print(f"Status: {response.status_code}")
        result = response.json()
        if result.get('result'):
            resources = result['result'].get('resources', [])
            print(f"Number of resources: {len(resources)}")
            if resources:
                print(f"First resource: {resources[0].get('uri', 'N/A')}")
        
        # Test 6: Prompts list
        print("\n6. Testing prompts/list method...")
        response = await client.post(
            f"{base_url}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 7,
                "method": "prompts/list",
                "params": {}
            },
            headers={
                "Content-Type": "application/json",
                "Mcp-Session-Id": session_id
            }
        )
        print(f"Status: {response.status_code}")
        result = response.json()
        if result.get('result'):
            prompts = result['result'].get('prompts', [])
            print(f"Number of prompts: {len(prompts)}")
            if prompts:
                print(f"First prompt: {prompts[0].get('name', 'N/A')}")
        
        # Test 7: Ping
        print("\n7. Testing ping method...")
        response = await client.post(
            f"{base_url}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 8,
                "method": "ping",
                "params": {}
            },
            headers={
                "Content-Type": "application/json",
                "Mcp-Session-Id": session_id
            }
        )
        print(f"Status: {response.status_code}")
        result = response.json()
        print(f"Ping result: {result.get('result')}")
        
        print("\n" + "=" * 60)
        print("All tests completed!")
        print("=" * 60)


async def test_sse_stream():
    """Test SSE streaming (requires session)."""
    base_url = "http://localhost:8000"
    
    print("\n" + "=" * 60)
    print("Testing SSE Streaming")
    print("=" * 60)
    
    # First create a session
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{base_url}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {}
            }
        )
        session_id = response.headers.get("Mcp-Session-Id")
        print(f"Created session: {session_id}")
    
    if not session_id:
        print("ERROR: Could not create session for SSE test")
        return
    
    print("\nConnecting to SSE stream...")
    print("(This would stream events in real-time)")
    print("Note: SSE streaming requires events to be queued by server")
    print("In production, long-running operations would queue progress events")


if __name__ == "__main__":
    print("\n🧪 MCP Streamable HTTP Test Suite\n")
    print("Make sure the UMCP server is running:")
    print("  python -m umcp --transport http --port 8000\n")
    
    try:
        asyncio.run(test_mcp_endpoint())
        # Uncomment to test SSE:
        # asyncio.run(test_sse_stream())
    except httpx.ConnectError:
        print("\n❌ ERROR: Could not connect to server at http://localhost:8000")
        print("Please start the server first:")
        print("  python -m umcp --transport http --port 8000")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
