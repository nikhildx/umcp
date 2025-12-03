# Log Management Workflow

This prompt guides you through managing system and application logs.

## Step 1: Assess Disk Usage

1. **Check Disk Space**:
   ```
   Use get_disk_usage to identify filesystems
   ```

2. **Identify Log Directories**:
   - /var/log (system logs)
   - /var/log/applications (application logs)
   - Custom log locations

## Step 2: Review Log Sizes

1. **List Log Directory**:
   ```
   Use list_directory with long_format: true
   ```

2. **Identify Large Logs**:
   - Look for files > 100MB
   - Check for rotated logs (.gz files)
   - Identify growing log files

## Step 3: Analyze Log Content

1. **Read Recent Logs**:
   ```
   Use logs:// resource to read last 1000 lines
   ```

2. **Look for Patterns**:
   - Repeated errors
   - Warning messages
   - Unusual activity

## Step 4: Clean Up Old Logs

### Dry Run First

```
Use cleanup_logs with:
- log_dir: "/var/log/applications"
- days_old: 30
- pattern: "*.log"
- dry_run: true
```

Review the list of files that would be deleted.

### Execute Cleanup

```
Use cleanup_logs with:
- log_dir: "/var/log/applications"
- days_old: 30
- pattern: "*.log"
- dry_run: false
```

## Step 5: Configure Log Rotation

For applications without log rotation:

1. Set up logrotate configuration
2. Define rotation frequency
3. Set compression options
4. Configure retention period

Example logrotate config:
```
/var/log/myapp/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
}
```

## Step 6: Monitor Log Growth

1. **Set Up Monitoring**:
   - Check disk usage regularly
   - Alert on rapid log growth
   - Track log file sizes

2. **Investigate Excessive Logging**:
   - Review application log levels
   - Check for debug logging in production
   - Identify chatty components

## Best Practices

### Log Retention

- **System Logs**: 30-90 days
- **Application Logs**: 7-30 days
- **Access Logs**: 14-30 days
- **Error Logs**: 30-90 days

### Log Levels

- **Production**: INFO or WARNING
- **Staging**: DEBUG (short retention)
- **Development**: DEBUG

### Compression

- Compress logs older than 1 day
- Use gzip for compatibility
- Consider compression ratio vs CPU

## Automation

Set up automated log management:

1. Daily cleanup of old logs
2. Weekly disk usage reports
3. Alerts for disk space < 20%
4. Automated log rotation

## Troubleshooting

### Logs Not Rotating

- Check logrotate configuration
- Verify cron job is running
- Review logrotate status

### Disk Still Full After Cleanup

- Check for large non-log files
- Review database sizes
- Check for core dumps
- Investigate temp files

### Application Not Writing Logs

- Check file permissions
- Verify log directory exists
- Review application configuration
- Check disk space availability
