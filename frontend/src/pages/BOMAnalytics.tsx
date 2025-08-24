import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Typography, Tabs, Spin, Button, Space } from 'antd';
import { motion } from 'framer-motion';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title as ChartTitle,
  Tooltip,
  Legend,
  ArcElement,
} from 'chart.js';
import { Line, Bar, Doughnut, Pie } from 'react-chartjs-2';
import {
  TrendingUp,
  TrendingDown,
  Package,
  Users,
  Activity,
  DollarSign,
  BarChart3,
  PieChart,
  Download,
  RefreshCw,
} from 'lucide-react';
import axios from 'axios';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ChartTitle,
  Tooltip,
  Legend,
  ArcElement
);

const { Title, Text } = Typography;

interface AnalyticsData {
  component_categories: {
    labels: string[];
    data: number[];
    colors: string[];
  };
  supplier_distribution: {
    labels: string[];
    data: number[];
    colors: string[];
  };
  cost_analysis: {
    monthly_costs: {
      labels: string[];
      datasets: any[];
    };
    cost_breakdown: {
      labels: string[];
      data: number[];
      colors: string[];
    };
  };
  quality_metrics: {
    defect_rates: {
      labels: string[];
      datasets: any[];
    };
    supplier_quality: {
      labels: string[];
      data: number[];
      colors: string[];
    };
  };
  inventory_analysis: {
    stock_levels: {
      labels: string[];
      data: number[];
      colors: string[];
    };
    turnover_rates: {
      labels: string[];
      data: number[];
      borderColor: string;
      backgroundColor: string;
    };
  };
  project_analysis: {
    project_distribution: {
      labels: string[];
      data: number[];
      colors: string[];
    };
    timeline_progress: {
      labels: string[];
      datasets: any[];
    };
  };
  summary_metrics: {
    total_components: number;
    active_suppliers: number;
    total_projects: number;
    avg_cost_per_component: number;
    quality_score: number;
    inventory_turnover: number;
    cost_variance: number;
    delivery_performance: number;
  };
}

const BOMAnalytics: React.FC = () => {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    loadAnalytics();
  }, []);

  const loadAnalytics = async () => {
    try {
      setLoading(true);
      const response = await axios.get('/api/bom/analytics');
      setData(response.data);
    } catch (error) {
      console.error('Error loading analytics:', error);
    } finally {
      setLoading(false);
    }
  };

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

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <Spin size="large" />
      </div>
    );
  }

  if (!data) {
    return (
      <div className="text-center p-8">
        <Text>Failed to load analytics data</Text>
      </div>
    );
  }

  const metrics = [
    {
      title: 'Total Components',
      value: data.summary_metrics.total_components,
      suffix: '',
      trend: 'up',
      change: '+12.5%',
      icon: <Package className="w-6 h-6" />,
      color: '#C41E3A'
    },
    {
      title: 'Active Suppliers',
      value: data.summary_metrics.active_suppliers,
      suffix: '',
      trend: 'up',
      change: '+2',
      icon: <Users className="w-6 h-6" />,
      color: '#1B365D'
    },
    {
      title: 'Quality Score',
      value: data.summary_metrics.quality_score,
      suffix: '%',
      trend: 'up',
      change: '+0.5%',
      icon: <Activity className="w-6 h-6" />,
      color: '#28a745'
    },
    {
      title: 'Avg Cost/Component',
      value: data.summary_metrics.avg_cost_per_component,
      prefix: '$',
      suffix: '',
      trend: data.summary_metrics.cost_variance < 0 ? 'down' : 'up',
      change: `${data.summary_metrics.cost_variance}%`,
      icon: <DollarSign className="w-6 h-6" />,
      color: '#ffc107'
    }
  ];

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'bottom' as const,
        labels: {
          padding: 20,
          usePointStyle: true,
        },
      },
    },
  };

  const tabItems = [
    {
      key: 'overview',
      label: (
        <span className="flex items-center space-x-2">
          <BarChart3 className="w-4 h-4" />
          <span>Overview</span>
        </span>
      ),
      children: (
        <Row gutter={[24, 24]}>
          <Col xs={24} lg={12}>
            <Card title="Component Categories" className="h-96">
              <Doughnut
                data={{
                  labels: data.component_categories.labels,
                  datasets: [{
                    data: data.component_categories.data,
                    backgroundColor: data.component_categories.colors,
                    borderWidth: 2,
                    borderColor: '#fff'
                  }]
                }}
                options={chartOptions}
              />
            </Card>
          </Col>
          <Col xs={24} lg={12}>
            <Card title="Supplier Distribution" className="h-96">
              <Pie
                data={{
                  labels: data.supplier_distribution.labels,
                  datasets: [{
                    data: data.supplier_distribution.data,
                    backgroundColor: data.supplier_distribution.colors,
                    borderWidth: 2,
                    borderColor: '#fff'
                  }]
                }}
                options={chartOptions}
              />
            </Card>
          </Col>
        </Row>
      ),
    },
    {
      key: 'costs',
      label: (
        <span className="flex items-center space-x-2">
          <DollarSign className="w-4 h-4" />
          <span>Cost Analysis</span>
        </span>
      ),
      children: (
        <Row gutter={[24, 24]}>
          <Col xs={24} lg={16}>
            <Card title="Monthly Cost Trends" className="h-96">
              <Line
                data={data.cost_analysis.monthly_costs}
                options={{
                  ...chartOptions,
                  scales: {
                    y: {
                      beginAtZero: true,
                      title: {
                        display: true,
                        text: 'Cost ($)'
                      }
                    }
                  }
                }}
              />
            </Card>
          </Col>
          <Col xs={24} lg={8}>
            <Card title="Cost Breakdown" className="h-96">
              <Doughnut
                data={{
                  labels: data.cost_analysis.cost_breakdown.labels,
                  datasets: [{
                    data: data.cost_analysis.cost_breakdown.data,
                    backgroundColor: data.cost_analysis.cost_breakdown.colors,
                    borderWidth: 2,
                    borderColor: '#fff'
                  }]
                }}
                options={chartOptions}
              />
            </Card>
          </Col>
        </Row>
      ),
    },
    {
      key: 'quality',
      label: (
        <span className="flex items-center space-x-2">
          <Activity className="w-4 h-4" />
          <span>Quality</span>
        </span>
      ),
      children: (
        <Row gutter={[24, 24]}>
          <Col xs={24} lg={16}>
            <Card title="Defect Rate Trends" className="h-96">
              <Line
                data={data.quality_metrics.defect_rates}
                options={{
                  ...chartOptions,
                  scales: {
                    y: {
                      beginAtZero: true,
                      title: {
                        display: true,
                        text: 'Defect Rate (%)'
                      }
                    }
                  }
                }}
              />
            </Card>
          </Col>
          <Col xs={24} lg={8}>
            <Card title="Supplier Quality" className="h-96">
              <Bar
                data={{
                  labels: data.quality_metrics.supplier_quality.labels,
                  datasets: [{
                    data: data.quality_metrics.supplier_quality.data,
                    backgroundColor: data.quality_metrics.supplier_quality.colors,
                    borderWidth: 1,
                  }]
                }}
                options={{
                  ...chartOptions,
                  plugins: {
                    legend: {
                      display: false
                    }
                  },
                  scales: {
                    y: {
                      beginAtZero: true,
                      title: {
                        display: true,
                        text: 'Quality Score (%)'
                      }
                    }
                  }
                }}
              />
            </Card>
          </Col>
        </Row>
      ),
    },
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
              Master BOM Analytics
            </Title>
            <Text className="text-gray-600 text-lg">
              Comprehensive analysis of component data, supplier performance, and cost metrics
            </Text>
          </div>
          <Space>
            <Button
              icon={<RefreshCw className="w-4 h-4" />}
              onClick={loadAnalytics}
              loading={loading}
            >
              Refresh
            </Button>
            <Button
              type="primary"
              icon={<Download className="w-4 h-4" />}
            >
              Export Report
            </Button>
          </Space>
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
                <Card className="h-full border-0 shadow-lg hover:shadow-xl transition-all duration-300">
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
                          {metric.prefix}{metric.value.toLocaleString()}{metric.suffix}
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

      {/* Charts */}
      <motion.div variants={itemVariants}>
        <Card className="shadow-lg">
          <Tabs
            activeKey={activeTab}
            onChange={setActiveTab}
            items={tabItems}
            size="large"
          />
        </Card>
      </motion.div>
    </motion.div>
  );
};

export default BOMAnalytics;
