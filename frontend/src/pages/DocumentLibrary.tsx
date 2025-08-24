import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Typography, Button, Space, Table, Tag, Dropdown, Input, Badge } from 'antd';
import { motion } from 'framer-motion';
import {
  FileText,
  Folder,
  Search,
  Filter,
  Download,
  Eye,
  Edit,
  MoreVertical,
  Upload,
  Grid,
  List,
  Calendar,
  User,
  Clock,
} from 'lucide-react';
import axios from 'axios';

const { Title, Text } = Typography;
const { Search: AntSearch } = Input;

interface Document {
  id: number;
  name: string;
  title: string;
  description: string;
  file_size: number;
  content_type: string;
  status: string;
  version_major: number;
  version_minor: number;
  is_checked_out: boolean;
  checked_out_by: number;
  checked_out_at: string;
  tags: string;
  created_at: string;
  modified_at: string;
  creator_name: string;
  modifier_name: string;
  checked_out_user_name: string;
}

interface Library {
  id: number;
  name: string;
  description: string;
  library_type: string;
  created_at: string;
  document_count: number;
}

const DocumentLibrary: React.FC = () => {
  const [libraries, setLibraries] = useState<Library[]>([]);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [selectedLibrary, setSelectedLibrary] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    loadLibraries();
  }, []);

  useEffect(() => {
    if (selectedLibrary) {
      loadDocuments(selectedLibrary);
    }
  }, [selectedLibrary]);

  const loadLibraries = async () => {
    try {
      const response = await axios.get('/api/libraries');
      setLibraries(response.data);
      if (response.data.length > 0) {
        setSelectedLibrary(response.data[0].id);
      }
    } catch (error) {
      console.error('Error loading libraries:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadDocuments = async (libraryId: number) => {
    try {
      setLoading(true);
      const response = await axios.get(`/api/libraries/${libraryId}/documents`);
      setDocuments(response.data);
    } catch (error) {
      console.error('Error loading documents:', error);
    } finally {
      setLoading(false);
    }
  };

  const formatFileSize = (bytes: number) => {
    if (!bytes) return 'Unknown';
    const units = ['B', 'KB', 'MB', 'GB'];
    let size = bytes;
    let unitIndex = 0;
    
    while (size >= 1024 && unitIndex < units.length - 1) {
      size /= 1024;
      unitIndex++;
    }
    
    return `${size.toFixed(1)} ${units[unitIndex]}`;
  };

  const getFileIcon = (contentType: string) => {
    if (contentType?.includes('spreadsheet') || contentType?.includes('excel')) return '📊';
    if (contentType?.includes('pdf')) return '📄';
    if (contentType?.includes('csv')) return '📈';
    if (contentType?.includes('word')) return '📝';
    return '📁';
  };

  const getStatusColor = (status: string, isCheckedOut: boolean) => {
    if (isCheckedOut) return 'orange';
    if (status === 'published') return 'green';
    if (status === 'draft') return 'blue';
    return 'default';
  };

  const getStatusText = (status: string, isCheckedOut: boolean) => {
    if (isCheckedOut) return 'Checked Out';
    return status.charAt(0).toUpperCase() + status.slice(1);
  };

  const filteredDocuments = documents.filter(doc =>
    doc.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    doc.title?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    doc.description?.toLowerCase().includes(searchTerm.toLowerCase())
  );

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

  const columns = [
    {
      title: 'Document',
      dataIndex: 'name',
      key: 'name',
      render: (text: string, record: Document) => (
        <div className="flex items-center space-x-3">
          <span className="text-2xl">{getFileIcon(record.content_type)}</span>
          <div>
            <div className="font-medium text-gray-900">{record.title || text}</div>
            <div className="text-sm text-gray-500">{text}</div>
          </div>
        </div>
      ),
    },
    {
      title: 'Size',
      dataIndex: 'file_size',
      key: 'file_size',
      render: (size: number) => formatFileSize(size),
    },
    {
      title: 'Status',
      key: 'status',
      render: (record: Document) => (
        <Tag color={getStatusColor(record.status, record.is_checked_out)}>
          {getStatusText(record.status, record.is_checked_out)}
        </Tag>
      ),
    },
    {
      title: 'Version',
      key: 'version',
      render: (record: Document) => `${record.version_major}.${record.version_minor}`,
    },
    {
      title: 'Modified',
      dataIndex: 'modified_at',
      key: 'modified_at',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (record: Document) => (
        <Space>
          <Button type="text" size="small" icon={<Eye className="w-4 h-4" />} />
          <Button type="text" size="small" icon={<Edit className="w-4 h-4" />} disabled={record.is_checked_out} />
          <Button type="text" size="small" icon={<Download className="w-4 h-4" />} />
        </Space>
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
              Document Library
            </Title>
            <Text className="text-gray-600 text-lg">
              Manage and share your manufacturing documents
            </Text>
          </div>
          <Space>
            <Button
              type="primary"
              icon={<Upload className="w-4 h-4" />}
            >
              Upload Document
            </Button>
          </Space>
        </div>
      </motion.div>

      <Row gutter={[24, 24]}>
        {/* Library Sidebar */}
        <Col xs={24} lg={6}>
          <motion.div variants={itemVariants}>
            <Card title="Document Libraries" className="shadow-lg">
              <div className="space-y-2">
                {libraries.map((library) => (
                  <motion.div
                    key={library.id}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    <div
                      className={`p-3 rounded-lg cursor-pointer transition-all duration-200 ${
                        selectedLibrary === library.id
                          ? 'bg-gradient-to-r from-red-500 to-red-600 text-white shadow-lg'
                          : 'hover:bg-gray-100'
                      }`}
                      onClick={() => setSelectedLibrary(library.id)}
                    >
                      <div className="flex items-center space-x-3">
                        <Folder className="w-5 h-5" />
                        <div className="flex-1">
                          <div className="font-medium">{library.name}</div>
                          <div className={`text-sm ${
                            selectedLibrary === library.id ? 'text-red-100' : 'text-gray-500'
                          }`}>
                            {library.document_count} documents
                          </div>
                        </div>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            </Card>
          </motion.div>
        </Col>

        {/* Document Content */}
        <Col xs={24} lg={18}>
          <motion.div variants={itemVariants}>
            <Card className="shadow-lg">
              {/* Toolbar */}
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center space-x-4">
                  <AntSearch
                    placeholder="Search documents..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    style={{ width: 300 }}
                    prefix={<Search className="w-4 h-4 text-gray-400" />}
                  />
                  <Button icon={<Filter className="w-4 h-4" />}>
                    Filter
                  </Button>
                </div>
                <div className="flex items-center space-x-2">
                  <Button.Group>
                    <Button
                      type={viewMode === 'grid' ? 'primary' : 'default'}
                      icon={<Grid className="w-4 h-4" />}
                      onClick={() => setViewMode('grid')}
                    />
                    <Button
                      type={viewMode === 'list' ? 'primary' : 'default'}
                      icon={<List className="w-4 h-4" />}
                      onClick={() => setViewMode('list')}
                    />
                  </Button.Group>
                </div>
              </div>

              {/* Document Display */}
              {viewMode === 'grid' ? (
                <Row gutter={[16, 16]}>
                  {filteredDocuments.map((doc) => (
                    <Col xs={24} sm={12} lg={8} xl={6} key={doc.id}>
                      <motion.div
                        whileHover={{ scale: 1.03, y: -4 }}
                        transition={{ type: "spring", stiffness: 300 }}
                      >
                        <Card
                          size="small"
                          className="h-full hover:shadow-lg transition-all duration-300 cursor-pointer"
                          bodyStyle={{ padding: '16px' }}
                        >
                          <div className="text-center mb-3">
                            <div className="text-4xl mb-2">{getFileIcon(doc.content_type)}</div>
                            <div className="font-medium text-gray-900 truncate" title={doc.title || doc.name}>
                              {doc.title || doc.name}
                            </div>
                            <div className="text-xs text-gray-500 truncate">{doc.name}</div>
                          </div>
                          
                          <div className="space-y-2">
                            <div className="flex justify-between items-center">
                              <Text className="text-xs text-gray-500">Size</Text>
                              <Text className="text-xs">{formatFileSize(doc.file_size)}</Text>
                            </div>
                            <div className="flex justify-between items-center">
                              <Text className="text-xs text-gray-500">Version</Text>
                              <Text className="text-xs">{doc.version_major}.{doc.version_minor}</Text>
                            </div>
                            <div className="flex justify-center">
                              <Tag size="small" color={getStatusColor(doc.status, doc.is_checked_out)}>
                                {getStatusText(doc.status, doc.is_checked_out)}
                              </Tag>
                            </div>
                          </div>

                          <div className="flex justify-center space-x-1 mt-3">
                            <Button type="text" size="small" icon={<Eye className="w-3 h-3" />} />
                            <Button type="text" size="small" icon={<Edit className="w-3 h-3" />} disabled={doc.is_checked_out} />
                            <Button type="text" size="small" icon={<Download className="w-3 h-3" />} />
                          </div>
                        </Card>
                      </motion.div>
                    </Col>
                  ))}
                </Row>
              ) : (
                <Table
                  columns={columns}
                  dataSource={filteredDocuments}
                  rowKey="id"
                  loading={loading}
                  pagination={{
                    pageSize: 10,
                    showSizeChanger: true,
                    showQuickJumper: true,
                  }}
                />
              )}
            </Card>
          </motion.div>
        </Col>
      </Row>
    </motion.div>
  );
};

export default DocumentLibrary;
