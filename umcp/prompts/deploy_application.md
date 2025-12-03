# Application Deployment Workflow

This prompt guides you through deploying an application to an Ubuntu server.

## Prerequisites

Before starting deployment:
- Repository URL: {repository_url}
- Deployment path: {deploy_path}
- Application user: {app_user}

## Step 1: Prepare Environment

1. **Update System Packages**:
   ```
   Use apt_update to refresh package lists
   ```

2. **Install Dependencies**:
   ```
   Use apt_install with required packages
   Example: ["nginx", "python3-pip", "git"]
   ```

## Step 2: Clone Application

1. **Clone Repository**:
   ```
   Use git_clone with:
   - repository_url: {repository_url}
   - destination: {deploy_path}
   - branch: main (or specified branch)
   ```

2. **Verify Clone**:
   ```
   Use git_status to confirm successful clone
   ```

## Step 3: Set Permissions

1. **Change Ownership**:
   ```
   Use change_ownership to set owner to {app_user}
   - path: {deploy_path}
   - owner: {app_user}
   - recursive: true
   ```

2. **Set Permissions**:
   ```
   Use change_permissions for executable files
   - mode: "755" for directories
   - mode: "644" for files
   ```

## Step 4: Configure Application

1. **Review Configuration**:
   - Check application config files
   - Update environment-specific settings
   - Verify database connections

2. **Install Application Dependencies**:
   - For Python: pip install -r requirements.txt
   - For Node.js: npm install

## Step 5: Start Services

1. **Enable Service**:
   ```
   Use systemctl_control with action: "enable"
   ```

2. **Start Service**:
   ```
   Use systemctl_control with action: "start"
   ```

3. **Verify Status**:
   ```
   Use systemctl_status to confirm service is running
   ```

## Step 6: Verify Deployment

1. **Check Process**:
   ```
   Use list_processes to find application process
   ```

2. **Check Network**:
   ```
   Use lsof_query to verify application is listening on expected port
   ```

3. **Review Logs**:
   ```
   Check application logs for startup errors
   ```

## Rollback Procedure

If deployment fails:

1. Stop the service
2. Restore previous version using git_checkout
3. Restart service
4. Investigate errors in logs

## Post-Deployment

- Monitor application logs
- Check system resources
- Verify application functionality
- Document any configuration changes
