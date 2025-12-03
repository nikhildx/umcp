# System Diagnostics Workflow

This prompt guides you through diagnosing system health issues on an Ubuntu server.

## Step 1: Check System Resources

First, let's check the overall system health:

1. **Memory Usage**: Use `get_memory_info` to check if memory is running low
2. **Disk Usage**: Use `get_disk_usage` to identify full filesystems
3. **CPU Load**: Use `get_system_info` to check CPU usage and load average

## Step 2: Identify Resource-Heavy Processes

If resources are constrained:

1. Use `list_processes` sorted by CPU or memory
2. Investigate suspicious processes with `get_process_info`
3. Check if any processes are consuming excessive resources

## Step 3: Check Network Connectivity

For network-related issues:

1. Use `get_network_stats` to check interface status
2. Use `netstat_query` to see active connections
3. Use `lsof_query` to identify processes using specific ports

## Step 4: Review System Logs

Check for errors in system logs:

1. Use `list_directory` on `/var/log` to find relevant log files
2. Use the `logs://` resource to read recent log entries
3. Look for error patterns or repeated failures

## Step 5: Check Service Status

For application issues:

1. Use `systemctl_status` to check if services are running
2. Review service logs for errors
3. Restart services if needed with `systemctl_control`

## Common Issues and Solutions

### High Memory Usage
- Identify memory-heavy processes
- Consider restarting services
- Check for memory leaks

### Disk Space Full
- Use `cleanup_logs` to remove old log files
- Identify large files with `list_directory`
- Consider expanding storage

### Service Failures
- Check service status and logs
- Verify configuration files
- Restart services after fixes

## Next Steps

Based on your findings, you may need to:
- Clean up resources
- Restart services
- Update configurations
- Scale infrastructure
