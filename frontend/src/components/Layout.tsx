import React, { useState } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import {
  Layout as AntLayout,
  Menu,
  Button,
  Dropdown,
  Avatar,
  Space,
  Typography,
  theme,
  Badge,
  Tooltip,
} from 'antd';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard,
  FileText,
  Upload,
  Users,
  LogOut,
  Menu as MenuIcon,
  X,
  Settings,
  BarChart3,
  Database,
  Bell,
  Search,
  ChevronRight,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

const { Header, Sider, Content } = AntLayout;
const { Title } = Typography;

const Layout: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const {
    token: { colorBgContainer },
  } = theme.useToken();

  const menuItems = [
    {
      key: '/dashboard',
      icon: <LayoutDashboard className="w-5 h-5" />,
      label: 'Dashboard',
      description: 'Overview and metrics',
    },
    {
      key: '/master-bom',
      icon: <FileText className="w-5 h-5" />,
      label: 'Master BOM',
      description: 'Component specifications',
    },
    {
      key: '/bom-analytics',
      icon: <BarChart3 className="w-5 h-5" />,
      label: 'BOM Analytics',
      description: 'Data insights and charts',
    },
    {
      key: '/file-processing',
      icon: <Upload className="w-5 h-5" />,
      label: 'File Processing',
      description: 'Data enrichment',
    },
    {
      key: '/documents',
      icon: <Database className="w-5 h-5" />,
      label: 'Document Library',
      description: 'Shared documents',
    },
    ...(user?.role === 'admin' ? [{
      key: '/users',
      icon: <Users className="w-5 h-5" />,
      label: 'User Management',
      description: 'Access control',
    }] : []),
  ];

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key);
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const userMenuItems = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: 'Profile',
    },
    {
      key: 'settings',
      icon: <SettingOutlined />,
      label: 'Settings',
    },
    {
      type: 'divider' as const,
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: 'Logout',
      onClick: handleLogout,
    },
  ];

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Modern Sidebar */}
      <motion.div
        initial={false}
        animate={{ width: collapsed ? 80 : 280 }}
        transition={{ duration: 0.3, ease: "easeInOut" }}
        className="bg-gradient-to-b from-slate-900 to-slate-800 shadow-2xl relative z-10"
      >
        {/* Logo Section */}
        <div className="p-6 border-b border-slate-700">
          <motion.div
            className="flex items-center space-x-3"
            animate={{ justifyContent: collapsed ? 'center' : 'flex-start' }}
          >
            <div className="w-10 h-10 bg-gradient-to-br from-red-500 to-red-600 rounded-xl flex items-center justify-center shadow-lg">
              <span className="text-white font-bold text-lg">Y</span>
            </div>
            <AnimatePresence>
              {!collapsed && (
                <motion.div
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -20 }}
                  transition={{ duration: 0.2 }}
                >
                  <h1 className="text-white font-bold text-xl">FlowForge</h1>
                  <p className="text-slate-400 text-sm">ETL</p>
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        </div>

        {/* Navigation Menu */}
        <nav className="mt-6 px-3">
          {menuItems.map((item, index) => {
            const isActive = location.pathname === item.key;
            return (
              <motion.div
                key={item.key}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
              >
                <Tooltip
                  title={collapsed ? item.label : ''}
                  placement="right"
                  mouseEnterDelay={0.5}
                >
                  <motion.button
                    onClick={() => handleMenuClick({ key: item.key })}
                    className={`w-full flex items-center space-x-3 px-4 py-3 mb-2 rounded-xl transition-all duration-200 group ${
                      isActive
                        ? 'bg-gradient-to-r from-red-500 to-red-600 text-white shadow-lg'
                        : 'text-slate-300 hover:bg-slate-700 hover:text-white'
                    }`}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    <div className={`${isActive ? 'text-white' : 'text-slate-400 group-hover:text-white'}`}>
                      {item.icon}
                    </div>
                    <AnimatePresence>
                      {!collapsed && (
                        <motion.div
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          exit={{ opacity: 0, x: -10 }}
                          className="flex-1 text-left"
                        >
                          <div className="font-medium">{item.label}</div>
                          <div className={`text-xs ${
                            isActive ? 'text-red-100' : 'text-slate-500 group-hover:text-slate-300'
                          }`}>
                            {item.description}
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                    {!collapsed && (
                      <ChevronRight className={`w-4 h-4 transition-transform ${
                        isActive ? 'text-white' : 'text-slate-500 group-hover:text-slate-300'
                      }`} />
                    )}
                  </motion.button>
                </Tooltip>
              </motion.div>
            );
          })}
        </nav>

        {/* User Profile Section */}
        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-slate-700">
          <Dropdown
            menu={{
              items: userMenuItems,
              onClick: ({ key }) => {
                if (key === 'logout') {
                  handleLogout();
                }
              },
            }}
            placement="topRight"
            trigger={['click']}
          >
            <motion.div
              className="flex items-center space-x-3 p-3 rounded-xl hover:bg-slate-700 cursor-pointer transition-colors"
              whileHover={{ scale: 1.02 }}
            >
              <Avatar
                size={collapsed ? 32 : 40}
                className="bg-gradient-to-br from-blue-500 to-blue-600 flex-shrink-0"
                icon={<Users className="w-5 h-5" />}
              />
              <AnimatePresence>
                {!collapsed && (
                  <motion.div
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: -10 }}
                    className="flex-1 min-w-0"
                  >
                    <div className="text-white font-medium truncate">
                      {user?.full_name || user?.email}
                    </div>
                    <div className="text-slate-400 text-sm capitalize">
                      {user?.role || 'User'}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          </Dropdown>
        </div>
      </motion.div>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Modern Header */}
        <motion.header
          initial={{ y: -20, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          className="bg-white shadow-sm border-b border-gray-200 px-6 py-4"
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <Button
                type="text"
                onClick={() => setCollapsed(!collapsed)}
                className="flex items-center justify-center w-10 h-10 rounded-lg hover:bg-gray-100 transition-colors"
                icon={collapsed ? <MenuIcon className="w-5 h-5" /> : <X className="w-5 h-5" />}
              />

              <div className="hidden md:flex items-center space-x-4">
                <div className="relative">
                  <Search className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
                  <input
                    type="text"
                    placeholder="Search components, documents..."
                    className="pl-10 pr-4 py-2 w-80 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-transparent"
                  />
                </div>
              </div>
            </div>

            <div className="flex items-center space-x-4">
              <Badge count={3} size="small">
                <Button
                  type="text"
                  icon={<Bell className="w-5 h-5" />}
                  className="flex items-center justify-center w-10 h-10 rounded-lg hover:bg-gray-100 transition-colors"
                />
              </Badge>

              <Button
                type="text"
                icon={<Settings className="w-5 h-5" />}
                className="flex items-center justify-center w-10 h-10 rounded-lg hover:bg-gray-100 transition-colors"
              />
            </div>
          </div>
        </motion.header>

        {/* Content Area */}
        <main className="flex-1 overflow-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="h-full"
          >
            <Outlet />
          </motion.div>
        </main>
      </div>
    </div>
  );
};

export default Layout;
