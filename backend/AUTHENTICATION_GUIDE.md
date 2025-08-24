# FlowForge ETL Authentication System

## Overview

FlowForge ETL now includes a comprehensive authentication and user management system with admin approval workflow, user activity tracking, and complete admin dashboard for managing users and monitoring system activity.

## System Architecture

### Authentication Flow
1. **User Registration Request** - Users submit access requests with name, email, password, and reason
2. **Admin Approval** - Administrators review and approve/reject requests
3. **User Login** - Approved users can login with their credentials
4. **Session Management** - Active sessions are tracked and managed
5. **Activity Logging** - All user actions are logged for audit purposes

### User Roles
- **Admin** - Full system access, user management, system monitoring
- **User** - Access to BOM analysis tools and features

## Files Structure

```
backend/
├── index.html              # Redirect page to authentication
├── auth.html               # Authentication portal (login/registration)
├── admin.html              # Admin dashboard for user management
├── yazaki_homepage.html    # Main homepage (requires authentication)
├── complete_bom_system.html # BOM analysis system (requires authentication)
└── AUTHENTICATION_GUIDE.md # This documentation
```

## Default Admin Account

**Email:** admin@yazaki.com  
**Password:** admin123  
**Role:** Administrator

> **Important:** Change the default admin password immediately in production!

## User Management Features

### For Users:
- **Request Access** - Submit access request with credentials and reason
- **Login/Logout** - Secure authentication with session management
- **Profile Display** - User info displayed in system header
- **Activity Tracking** - All actions are logged automatically

### For Administrators:
- **User Management** - View, activate, deactivate, and delete users
- **Access Request Review** - Approve or reject user access requests
- **System Activity Monitoring** - View detailed activity logs
- **Dashboard Analytics** - Real-time statistics and metrics
- **System Maintenance** - Clear logs, export data, reset system

## Admin Dashboard Features

### 1. Dashboard Statistics
- **Total Users** - Count of active users in the system
- **Pending Requests** - Number of access requests awaiting approval
- **Active Sessions** - Users currently logged in
- **System Activity** - Actions performed today

### 2. User Management Tab
- View all users with status, last login, and creation date
- Activate/deactivate user accounts
- Delete users (with confirmation)
- Add new users manually
- Search and filter users

### 3. Access Requests Tab
- Review pending access requests
- View user details and reason for access
- Approve or reject requests
- Delete processed requests

### 4. System Activity Tab
- View detailed activity logs
- Filter and search activity
- Monitor user actions and system events
- Track login/logout events

### 5. System Settings Tab
- Configure security settings
- Manage session timeouts
- Set password requirements
- System maintenance tools

## Security Features

### Authentication Security
- **Session Management** - Automatic session validation
- **Account Status Checking** - Active/inactive account verification
- **Secure Logout** - Proper session cleanup
- **Access Control** - Role-based page access

### Data Protection
- **Local Storage** - Secure client-side data storage
- **Activity Logging** - Comprehensive audit trail
- **User Isolation** - Users can only access their authorized features
- **Admin Protection** - Admin functions require admin role

### System Monitoring
- **Real-time Activity Tracking** - All actions logged with timestamps
- **User Session Monitoring** - Track active users and login times
- **System Health Monitoring** - Dashboard statistics and metrics
- **Audit Trail** - Complete history of system activities

## Usage Instructions

### For New Users:
1. Navigate to the authentication portal
2. Click "Request Access"
3. Fill in your details and reason for access
4. Submit request and wait for admin approval
5. Once approved, login with your credentials

### For Administrators:
1. Login with admin credentials
2. Access the admin dashboard
3. Review pending access requests in the "Access Requests" tab
4. Approve or reject requests as needed
5. Monitor user activity in the "System Activity" tab
6. Manage users in the "User Management" tab

### For System Maintenance:
1. Access admin dashboard
2. Go to "System Settings" tab
3. Use maintenance tools:
   - Clear old logs to free up storage
   - Export system data for backup
   - Reset system if needed (caution!)

## Data Storage

The system uses browser localStorage for data persistence:

- **flowforge_users** - User accounts and profiles
- **flowforge_requests** - Access requests
- **flowforge_current_user** - Current session user
- **flowforge_logs** - System activity logs

> **Note:** In production, consider migrating to a proper database system for better security and scalability.

## Activity Logging

All user actions are automatically logged with:
- **User ID and Name** - Who performed the action
- **Action Type** - What was done
- **Details** - Additional context
- **Timestamp** - When it occurred
- **IP Address** - Where it came from (currently localhost)

### Logged Activities Include:
- User login/logout events
- Page navigation and access
- BOM system usage
- VLOOKUP executions
- File uploads and downloads
- Admin actions (user management, approvals)
- System maintenance activities

## Production Considerations

### Security Enhancements:
1. **Password Hashing** - Implement proper password hashing (bcrypt)
2. **HTTPS** - Use secure connections in production
3. **Database Migration** - Move from localStorage to secure database
4. **Session Tokens** - Implement JWT or similar token system
5. **Rate Limiting** - Add login attempt rate limiting
6. **Email Notifications** - Send approval/rejection emails

### Scalability Improvements:
1. **Backend API** - Implement proper REST API
2. **Database** - Use PostgreSQL, MySQL, or similar
3. **User Roles** - Expand role system for different access levels
4. **Audit System** - Enhanced logging and monitoring
5. **Backup System** - Automated data backup and recovery

## Troubleshooting

### Common Issues:

**Cannot Login:**
- Check if account is active
- Verify correct email/password
- Contact administrator if account is inactive

**Access Request Not Working:**
- Ensure all fields are filled
- Check if email is already registered
- Try refreshing the page

**Admin Dashboard Not Loading:**
- Verify admin role in user account
- Check browser console for errors
- Clear browser cache and try again

**Lost Admin Access:**
- Clear localStorage and reload page
- Default admin account will be recreated
- Login with admin@yazaki.com / admin123

### Support:
For technical support or questions about the authentication system, contact the system administrator or development team.

---

**FlowForge ETL Authentication System v1.0**  
*Secure, scalable, and user-friendly authentication for enterprise BOM analysis*
