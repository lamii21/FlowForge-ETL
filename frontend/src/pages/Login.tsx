import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Form,
  Input,
  Button,
  Card,
  Typography,
  Space,
  Alert,
  Divider,
} from 'antd';
import { motion } from 'framer-motion';
import {
  Mail,
  Lock,
  LogIn,
  Factory,
  Shield,
  Zap,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

const { Title, Text } = Typography;

interface LoginForm {
  email: string;
  password: string;
}

const Login: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (values: LoginForm) => {
    setLoading(true);
    setError(null);

    try {
      const success = await login(values.email, values.password);
      if (success) {
        navigate('/dashboard');
      }
    } catch (err: any) {
      setError(err.message || 'Login failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-800 flex items-center justify-center p-4">
      {/* Background Pattern */}
      <div className="absolute inset-0 bg-[url('data:image/svg+xml,%3Csvg width="60" height="60" viewBox="0 0 60 60" xmlns="http://www.w3.org/2000/svg"%3E%3Cg fill="none" fill-rule="evenodd"%3E%3Cg fill="%23ffffff" fill-opacity="0.03"%3E%3Ccircle cx="30" cy="30" r="2"/%3E%3C/g%3E%3C/g%3E%3C/svg%3E')] opacity-20" />

      <div className="relative w-full max-w-6xl mx-auto grid lg:grid-cols-2 gap-8 items-center">
        {/* Left Side - Branding */}
        <motion.div
          initial={{ opacity: 0, x: -50 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.8 }}
          className="hidden lg:block text-white space-y-8"
        >
          <div className="space-y-4">
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ delay: 0.3, type: "spring", stiffness: 200 }}
              className="w-20 h-20 bg-gradient-to-br from-red-500 to-red-600 rounded-2xl flex items-center justify-center shadow-2xl"
            >
              <span className="text-white font-bold text-3xl">Y</span>
            </motion.div>

            <div>
              <h1 className="text-5xl font-bold bg-gradient-to-r from-white to-gray-300 bg-clip-text text-transparent">
                FlowForge ETL
              </h1>
              <p className="text-xl text-gray-300 mt-2">
                Enterprise Manufacturing Data Platform
              </p>
            </div>
          </div>

          <div className="space-y-6">
            {[
              {
                icon: <Factory className="w-6 h-6" />,
                title: "Manufacturing Excellence",
                description: "Streamline your component data management"
              },
              {
                icon: <Shield className="w-6 h-6" />,
                title: "Enterprise Security",
                description: "Role-based access control and audit trails"
              },
              {
                icon: <Zap className="w-6 h-6" />,
                title: "Real-time Processing",
                description: "Instant data enrichment and validation"
              }
            ].map((feature, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.5 + index * 0.1 }}
                className="flex items-start space-x-4"
              >
                <div className="p-2 bg-white/10 rounded-lg backdrop-blur-sm">
                  {feature.icon}
                </div>
                <div>
                  <h3 className="font-semibold text-lg">{feature.title}</h3>
                  <p className="text-gray-300">{feature.description}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>

        {/* Right Side - Login Form */}
        <motion.div
          initial={{ opacity: 0, x: 50 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.8 }}
          className="w-full max-w-md mx-auto"
        >
          <Card className="backdrop-blur-xl bg-white/95 border-0 shadow-2xl">
            <div className="text-center mb-8">
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: 0.3, type: "spring", stiffness: 200 }}
                className="w-16 h-16 bg-gradient-to-br from-red-500 to-red-600 rounded-xl flex items-center justify-center mx-auto mb-4 shadow-lg lg:hidden"
              >
                <span className="text-white font-bold text-xl">Y</span>
              </motion.div>

              <Title level={2} className="!mb-2 bg-gradient-to-r from-gray-800 to-gray-600 bg-clip-text text-transparent">
                Welcome Back
              </Title>
              <Text className="text-gray-600">
                Sign in to access your manufacturing dashboard
              </Text>
            </div>

            <Form
              name="login"
              onFinish={handleSubmit}
              layout="vertical"
              size="large"
              className="space-y-4"
            >
              {error && (
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                >
                  <Alert
                    message={error}
                    type="error"
                    showIcon
                    className="mb-4 rounded-lg"
                  />
                </motion.div>
              )}

              <Form.Item
                name="email"
                label="Email Address"
                rules={[
                  { required: true, message: 'Please input your email!' },
                  { type: 'email', message: 'Please enter a valid email!' },
                ]}
              >
                <Input
                  prefix={<Mail className="w-4 h-4 text-gray-400" />}
                  placeholder="Enter your email"
                  autoComplete="email"
                  className="rounded-lg h-12"
                />
              </Form.Item>

              <Form.Item
                name="password"
                label="Password"
                rules={[
                  { required: true, message: 'Please input your password!' },
                ]}
              >
                <Input.Password
                  prefix={<Lock className="w-4 h-4 text-gray-400" />}
                  placeholder="Enter your password"
                  autoComplete="current-password"
                  className="rounded-lg h-12"
                />
              </Form.Item>

              <Form.Item className="!mb-6">
                <motion.div
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                >
                  <Button
                    type="primary"
                    htmlType="submit"
                    loading={loading}
                    icon={<LogIn className="w-4 h-4" />}
                    block
                    className="h-12 rounded-lg bg-gradient-to-r from-red-500 to-red-600 border-0 shadow-lg hover:shadow-xl transition-all duration-300"
                  >
                    Sign In
                  </Button>
                </motion.div>
              </Form.Item>
            </Form>

            <Divider className="!my-6">
              <Text className="text-gray-400 text-sm">Demo Access</Text>
            </Divider>

            <div className="bg-gray-50 rounded-lg p-4">
              <div className="text-center space-y-3">
                <Text type="secondary" className="block font-medium">
                  Demo Credentials:
                </Text>
                <div className="space-y-2">
                  <div className="bg-white rounded-md p-2 border">
                    <Text code className="text-xs">admin@flowforge.com / admin123</Text>
                  </div>
                  <div className="bg-white rounded-md p-2 border">
                    <Text code className="text-xs">operator@flowforge.com / operator123</Text>
                  </div>
                  <div className="bg-white rounded-md p-2 border">
                    <Text code className="text-xs">viewer@flowforge.com / viewer123</Text>
                  </div>
                </div>
              </div>
            </div>
          </Card>

          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 1 }}
            className="text-center mt-8"
          >
            <Text className="text-white/70 text-sm">
              FlowForge ETL v2.0.0
              <br />
              Powered by Yazaki Group Technology
            </Text>
          </motion.div>
        </motion.div>
      </div>
    </div>
  );
};

export default Login;
