import React from 'react';
import { Card, Row, Col, Statistic, Progress, Typography, Space, Button, Badge } from 'antd';
import { motion } from 'framer-motion';
import { 
  FileText, 
  Database, 
  CheckCircle, 
  Clock,
  TrendingUp,
  TrendingDown,
  Users,
  Package,
  BarChart3,
  Settings,
  Upload,
  Download,
  Activity,
  Zap
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const { Title, Text } = Typography;

// Animation variants
const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1
    }
  }
};

const itemVariants = {
  hidden: { y: 20, opacity: 0 },
  visible: {
    y: 0,
    opacity: 1,
    transition: {
      type: "spring",
      stiffness: 100
    }
  }
};

const Dashboard: React.FC = () => {
  const navigate = useNavigate();

  const quickActions = [
    {
      title: 'Upload Master BOM',
      description: 'Import component specifications',
      icon: <Upload className="w-8 h-8" />,
      color: '#C41E3A',
      path: '/master-bom',
      gradient: 'from-red-500 to-red-600'
    },
    {
      title: 'BOM Analytics',
      description: 'Comprehensive component analysis',
      icon: <BarChart3 className="w-8 h-8" />,
      color: '#1B365D',
      path: '/bom-analytics',
      gradient: 'from-blue-500 to-blue-600'
    },
    {
      title: 'Process Data',
      description: 'Enrich component data automatically',
      icon: <Zap className="w-8 h-8" />,
      color: '#28a745',
      path: '/file-processing',
      gradient: 'from-green-500 to-green-600'
    },
    {
      title: 'Document Library',
      description: 'Manage and share documents',
      icon: <FileText className="w-8 h-8" />,
      color: '#ffc107',
      path: '/documents',
      gradient: 'from-yellow-500 to-yellow-600'
    },
    {
      title: 'User Management',
      description: 'Manage users and access requests',
      icon: <Users className="w-8 h-8" />,
      color: '#17a2b8',
      path: '/users',
      gradient: 'from-cyan-500 to-cyan-600'
    },
    {
      title: 'System Settings',
      description: 'Configure system preferences',
      icon: <Settings className="w-8 h-8" />,
      color: '#6f42c1',
      path: '/settings',
      gradient: 'from-purple-500 to-purple-600'
    }
  ];

  const metrics = [
    {
      title: 'Total Components',
      value: 5494,
      suffix: '',
      trend: 'up',
      change: '+12.5%',
      icon: <Package className="w-6 h-6" />,
      color: '#C41E3A'
    },
    {
      title: 'Active Suppliers',
      value: 23,
      suffix: '',
      trend: 'up',
      change: '+2',
      icon: <Users className="w-6 h-6" />,
      color: '#1B365D'
    },
    {
      title: 'Processing Jobs',
      value: 156,
      suffix: '',
      trend: 'down',
      change: '-8.2%',
      icon: <Activity className="w-6 h-6" />,
      color: '#28a745'
    },
    {
      title: 'Quality Score',
      value: 98.2,
      suffix: '%',
      trend: 'up',
      change: '+0.5%',
      icon: <CheckCircle className="w-6 h-6" />,
      color: '#ffc107'
    }
  ];

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="p-6 bg-gradient-to-br from-gray-50 to-gray-100 min-h-screen"
    >
      {/* Header */}
      <motion.div variants={itemVariants} className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <Title level={2} className="!mb-2 bg-gradient-to-r from-red-600 to-blue-600 bg-clip-text text-transparent">
              FlowForge ETL Dashboard
            </Title>
            <Text className="text-gray-600 text-lg">
              Welcome back! Here's what's happening with your manufacturing data.
            </Text>
          </div>
          <div className="flex items-center space-x-4">
            <Badge count={5} size="small">
              <Button type="primary" icon={<Activity className="w-4 h-4" />}>
                Live Monitoring
              </Button>
            </Badge>
          </div>
        </div>
      </motion.div>

      {/* Metrics Cards */}
      <motion.div variants={itemVariants} className="mb-8">
        <Row gutter={[24, 24]}>
          {metrics.map((metric, index) => (
            <Col xs={24} sm={12} lg={6} key={index}>
              <motion.div
                whileHover={{ scale: 1.02, y: -4 }}
                transition={{ type: "spring", stiffness: 300 }}
              >
                <Card 
                  className="h-full border-0 shadow-lg hover:shadow-xl transition-all duration-300"
                  bodyStyle={{ padding: '24px' }}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="flex items-center space-x-3 mb-2">
                        <div 
                          className="p-2 rounded-lg"
                          style={{ backgroundColor: `${metric.color}15`, color: metric.color }}
                        >
                          {metric.icon}
                        </div>
                        <Text className="text-gray-500 font-medium">{metric.title}</Text>
                      </div>
                      <div className="flex items-end space-x-2">
                        <span className="text-2xl font-bold text-gray-800">
                          {metric.value.toLocaleString()}{metric.suffix}
                        </span>
                        <div className={`flex items-center text-sm ${
                          metric.trend === 'up' ? 'text-green-600' : 'text-red-600'
                        }`}>
                          {metric.trend === 'up' ? 
                            <TrendingUp className="w-4 h-4 mr-1" /> : 
                            <TrendingDown className="w-4 h-4 mr-1" />
                          }
                          {metric.change}
                        </div>
                      </div>
                    </div>
                  </div>
                </Card>
              </motion.div>
            </Col>
          ))}
        </Row>
      </motion.div>

      {/* Quick Actions */}
      <motion.div variants={itemVariants} className="mb-8">
        <Title level={3} className="!mb-6 text-gray-800">Quick Actions</Title>
        <Row gutter={[24, 24]}>
          {quickActions.map((action, index) => (
            <Col xs={24} sm={12} lg={8} key={index}>
              <motion.div
                whileHover={{ scale: 1.03, y: -8 }}
                whileTap={{ scale: 0.98 }}
                transition={{ type: "spring", stiffness: 300 }}
              >
                <Card 
                  className="h-full border-0 shadow-lg hover:shadow-2xl transition-all duration-300 cursor-pointer overflow-hidden"
                  onClick={() => navigate(action.path)}
                  bodyStyle={{ padding: 0 }}
                >
                  <div className={`h-2 bg-gradient-to-r ${action.gradient}`} />
                  <div className="p-6">
                    <div className="flex items-start space-x-4">
                      <div 
                        className="p-3 rounded-xl flex-shrink-0"
                        style={{ backgroundColor: `${action.color}15`, color: action.color }}
                      >
                        {action.icon}
                      </div>
                      <div className="flex-1">
                        <Title level={4} className="!mb-2 !text-gray-800">
                          {action.title}
                        </Title>
                        <Text className="text-gray-600">
                          {action.description}
                        </Text>
                      </div>
                    </div>
                  </div>
                </Card>
              </motion.div>
            </Col>
          ))}
        </Row>
      </motion.div>

      {/* Recent Activity & System Status */}
      <motion.div variants={itemVariants}>
        <Row gutter={[24, 24]}>
          <Col xs={24} lg={12}>
            <Card 
              title={
                <div className="flex items-center space-x-2">
                  <Clock className="w-5 h-5 text-blue-600" />
                  <span>Recent Activity</span>
                </div>
              }
              className="h-full shadow-lg"
            >
              <Space direction="vertical" className="w-full" size="middle">
                {[
                  { action: 'BOM file uploaded', time: '2 minutes ago', status: 'success' },
                  { action: 'Data processing completed', time: '15 minutes ago', status: 'success' },
                  { action: 'User access request', time: '1 hour ago', status: 'pending' },
                  { action: 'Quality report generated', time: '2 hours ago', status: 'success' }
                ].map((item, index) => (
                  <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                    <div className="flex items-center space-x-3">
                      <div className={`w-2 h-2 rounded-full ${
                        item.status === 'success' ? 'bg-green-500' : 'bg-yellow-500'
                      }`} />
                      <Text>{item.action}</Text>
                    </div>
                    <Text className="text-gray-500 text-sm">{item.time}</Text>
                  </div>
                ))}
              </Space>
            </Card>
          </Col>
          
          <Col xs={24} lg={12}>
            <Card 
              title={
                <div className="flex items-center space-x-2">
                  <Database className="w-5 h-5 text-green-600" />
                  <span>System Status</span>
                </div>
              }
              className="h-full shadow-lg"
            >
              <Space direction="vertical" className="w-full" size="large">
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <Text>Database Performance</Text>
                    <Text className="text-green-600 font-semibold">98%</Text>
                  </div>
                  <Progress percent={98} strokeColor="#28a745" showInfo={false} />
                </div>
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <Text>Processing Queue</Text>
                    <Text className="text-blue-600 font-semibold">76%</Text>
                  </div>
                  <Progress percent={76} strokeColor="#1B365D" showInfo={false} />
                </div>
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <Text>Storage Usage</Text>
                    <Text className="text-yellow-600 font-semibold">64%</Text>
                  </div>
                  <Progress percent={64} strokeColor="#ffc107" showInfo={false} />
                </div>
              </Space>
            </Card>
          </Col>
        </Row>
      </motion.div>
    </motion.div>
  );
};

export default Dashboard;
