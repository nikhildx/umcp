# Network Troubleshooting Guide

This prompt helps diagnose and resolve network connectivity issues.

## Step 1: Check Network Interfaces

1. **Get Network Statistics**:
   ```
   Use get_network_stats to view all interfaces
   ```

2. **Verify Interface Status**:
   - Check if interfaces are up
   - Review packet counts
   - Look for errors or drops

## Step 2: Check Active Connections

1. **List All Connections**:
   ```
   Use netstat_query with:
   - listening: false (all connections)
   - numeric: true
   ```

2. **Check Listening Ports**:
   ```
   Use netstat_query with:
   - listening: true
   ```

3. **Identify Port Usage**:
   ```
   Use lsof_query with specific port number
   ```

## Step 3: Diagnose Connectivity Issues

### Cannot Connect to Service

1. Verify service is running: `systemctl_status`
2. Check if service is listening: `lsof_query` with port
3. Review firewall rules
4. Check application logs

### Port Already in Use

1. Find process using port: `lsof_query` with port number
2. Identify the process: `get_process_info` with PID
3. Decide whether to stop conflicting process or change port

### High Network Traffic

1. Check network stats for unusual traffic
2. List processes sorted by network usage
3. Investigate suspicious processes

## Step 4: Service-Specific Checks

### Web Server (nginx/apache)

1. Check service status
2. Verify listening on port 80/443
3. Review access and error logs
4. Test with curl/wget

### Database Server

1. Check service status
2. Verify listening on correct port
3. Check connection limits
4. Review slow query logs

### Application Server

1. Verify process is running
2. Check application logs
3. Verify network bindings
4. Test internal connectivity

## Common Issues

### Connection Refused
- Service not running
- Firewall blocking
- Wrong port number

### Connection Timeout
- Network routing issues
- Firewall dropping packets
- Service overloaded

### DNS Resolution Failures
- Check /etc/resolv.conf
- Test with IP address
- Verify DNS server accessibility

## Resolution Steps

1. Identify the exact error message
2. Isolate the problem (client vs server)
3. Check service status and logs
4. Verify network configuration
5. Test connectivity step by step
6. Apply fixes and verify

## Prevention

- Monitor network statistics regularly
- Set up alerts for connection failures
- Keep services updated
- Document network architecture
- Maintain firewall rules
