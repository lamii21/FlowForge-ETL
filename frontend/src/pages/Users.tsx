import React from 'react';
import { Typography, Card } from 'antd';

const { Title } = Typography;

const Users: React.FC = () => {
  return (
    <div className="fade-in">
      <Title level={2}>User Management</Title>
      <Card className="flowforge-card">
        <p>User management interface will be implemented here.</p>
        <p>Features will include:</p>
        <ul>
          <li>View all users</li>
          <li>Create new users</li>
          <li>Edit user roles and permissions</li>
          <li>Deactivate users</li>
          <li>View user activity logs</li>
        </ul>
      </Card>
    </div>
  );
};

export default Users;
