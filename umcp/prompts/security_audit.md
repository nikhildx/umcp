# Security Audit Checklist

This prompt provides a comprehensive security audit checklist for Ubuntu servers.

## System Access Control

### User Accounts

- [ ] List all system users with `list_users`
- [ ] Verify no unnecessary user accounts exist
- [ ] Check for accounts with empty passwords
- [ ] Verify sudo access is properly configured
- [ ] Review SSH key access

### File Permissions

- [ ] Check permissions on sensitive files (/etc/shadow, /etc/passwd)
- [ ] Verify application file ownership
- [ ] Review world-writable files
- [ ] Check SUID/SGID binaries

## Network Security

### Open Ports

- [ ] List all listening ports with `netstat_query`
- [ ] Verify only necessary services are exposed
- [ ] Check for unexpected listening services
- [ ] Review firewall rules

### Active Connections

- [ ] Review active network connections
- [ ] Identify suspicious connections
- [ ] Check for unusual outbound traffic
- [ ] Verify connection sources

## Service Security

### Running Services

- [ ] List all running services with `systemctl_list_services`
- [ ] Verify only necessary services are enabled
- [ ] Check service configurations
- [ ] Review service user accounts

### Service Status

For each critical service:
- [ ] Verify service is running
- [ ] Check service logs for errors
- [ ] Review service configuration
- [ ] Verify proper permissions

## System Updates

### Package Status

- [ ] Run `apt_update` to refresh package lists
- [ ] Check for available security updates
- [ ] Review installed package versions
- [ ] Identify outdated packages

### Update Policy

- [ ] Verify automatic security updates are enabled
- [ ] Review update history
- [ ] Check for pending reboots
- [ ] Plan update schedule

## Log Analysis

### System Logs

- [ ] Review authentication logs for failed logins
- [ ] Check for privilege escalation attempts
- [ ] Look for suspicious sudo usage
- [ ] Review system error logs

### Application Logs

- [ ] Check application error rates
- [ ] Review access patterns
- [ ] Look for injection attempts
- [ ] Identify unusual activity

## Resource Usage

### System Resources

- [ ] Check memory usage with `get_memory_info`
- [ ] Review disk usage with `get_disk_usage`
- [ ] Monitor CPU usage with `get_system_info`
- [ ] Identify resource-heavy processes

### Unusual Activity

- [ ] Look for processes running as root
- [ ] Check for high CPU/memory usage
- [ ] Identify unexpected network activity
- [ ] Review process command lines

## Configuration Review

### SSH Configuration

- [ ] Verify PasswordAuthentication is disabled
- [ ] Check PermitRootLogin is set to no
- [ ] Review allowed users/groups
- [ ] Verify SSH key algorithms

### Firewall Configuration

- [ ] Review iptables/ufw rules
- [ ] Verify default deny policy
- [ ] Check for overly permissive rules
- [ ] Review port forwarding rules

## Compliance Checks

### File Integrity

- [ ] Verify critical system files haven't changed
- [ ] Check application file integrity
- [ ] Review configuration file changes
- [ ] Verify backup integrity

### Audit Trail

- [ ] Verify audit logging is enabled
- [ ] Check audit log retention
- [ ] Review audit log entries
- [ ] Verify log forwarding (if configured)

## Remediation Actions

Based on findings, common actions:

1. **Disable Unnecessary Services**:
   ```
   Use systemctl_control with action: "disable"
   ```

2. **Fix File Permissions**:
   ```
   Use change_permissions with appropriate mode
   ```

3. **Update Packages**:
   ```
   Use apt_install for security updates
   ```

4. **Clean Up Logs**:
   ```
   Use cleanup_logs to remove old logs
   ```

## Reporting

Document findings:
- Security issues identified
- Risk level (Critical, High, Medium, Low)
- Remediation actions taken
- Recommendations for improvement
- Follow-up items

## Schedule

Recommended audit frequency:
- **Daily**: Log review, failed login attempts
- **Weekly**: Service status, resource usage
- **Monthly**: Full security audit
- **Quarterly**: Compliance review
