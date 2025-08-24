import axios, { AxiosInstance, AxiosResponse } from 'axios';
import { message } from 'antd';

// API Base URL - adjust for your environment
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle token refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const refreshToken = localStorage.getItem('refresh_token');
        if (refreshToken) {
          const response = await axios.post(`${API_BASE_URL}/auth/refresh`, {}, {
            headers: { Authorization: `Bearer ${refreshToken}` }
          });

          const { access_token, refresh_token } = response.data;
          localStorage.setItem('access_token', access_token);
          localStorage.setItem('refresh_token', refresh_token);

          // Retry original request
          originalRequest.headers.Authorization = `Bearer ${access_token}`;
          return api(originalRequest);
        }
      } catch (refreshError) {
        // Refresh failed, redirect to login
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

// Auth API
export const authApi = {
  login: async (email: string, password: string) => {
    const response = await api.post('/auth/login', { email, password });
    return response.data;
  },

  register: async (userData: any) => {
    const response = await api.post('/auth/register', userData);
    return response.data;
  },

  logout: async () => {
    const response = await api.post('/auth/logout');
    return response.data;
  },

  refreshToken: async (refreshToken: string) => {
    const response = await api.post('/auth/refresh', {}, {
      headers: { Authorization: `Bearer ${refreshToken}` }
    });
    return response.data;
  },

  getCurrentUser: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  },
};

// Users API
export const usersApi = {
  getUsers: async (params?: any) => {
    const response = await api.get('/users', { params });
    return response.data;
  },

  getUser: async (userId: number) => {
    const response = await api.get(`/users/${userId}`);
    return response.data;
  },

  createUser: async (userData: any) => {
    const response = await api.post('/users', userData);
    return response.data;
  },

  updateUser: async (userId: number, userData: any) => {
    const response = await api.put(`/users/${userId}`, userData);
    return response.data;
  },

  deleteUser: async (userId: number) => {
    const response = await api.delete(`/users/${userId}`);
    return response.data;
  },
};

// Master BOM API
export const masterBomApi = {
  getMasterBoms: async (params?: any) => {
    const response = await api.get('/master-bom', { params });
    return response.data;
  },

  getMasterBom: async (bomId: number) => {
    const response = await api.get(`/master-bom/${bomId}`);
    return response.data;
  },

  validateFile: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/master-bom/validate', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
  },

  uploadMasterBom: async (file: File, uploadNotes?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    if (uploadNotes) {
      formData.append('upload_notes', uploadNotes);
    }
    const response = await api.post('/master-bom/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
  },

  deleteMasterBom: async (bomId: number) => {
    const response = await api.delete(`/master-bom/${bomId}`);
    return response.data;
  },
};

// File Processing API
export const fileProcessingApi = {
  validateFile: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/files/validate', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
  },

  uploadFile: async (file: File, masterBomId: number, selectedProject: string, partNumberColumn?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('master_bom_id', masterBomId.toString());
    formData.append('selected_project', selectedProject);
    if (partNumberColumn) {
      formData.append('part_number_column', partNumberColumn);
    }
    const response = await api.post('/files/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
  },

  processFile: async (jobId: string) => {
    const response = await api.post(`/files/process/${jobId}`);
    return response.data;
  },

  getJobs: async (params?: any) => {
    const response = await api.get('/files/jobs', { params });
    return response.data;
  },

  getJob: async (jobId: string) => {
    const response = await api.get(`/files/jobs/${jobId}`);
    return response.data;
  },

  getResult: async (resultId: string) => {
    const response = await api.get(`/files/results/${resultId}`);
    return response.data;
  },

  downloadResult: async (resultId: string) => {
    const response = await api.get(`/files/download/${resultId}`, {
      responseType: 'blob'
    });
    return response;
  },
};

// System API
export const systemApi = {
  getHealth: async () => {
    const response = await api.get('/system/health');
    return response.data;
  },

  getDetailedHealth: async () => {
    const response = await api.get('/system/health/detailed');
    return response.data;
  },
};

export default api;
