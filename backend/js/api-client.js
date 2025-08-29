/**
 * FlowForge ETL API Client
 * Connects frontend to backend APIs and replaces fake data
 */

class FlowForgeAPI {
    constructor(baseURL = 'http://localhost:8000') {
        this.baseURL = baseURL;
        this.token = localStorage.getItem('flowforge_token');
    }

    // Authentication Methods
    async login(email, password) {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/auth/login`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ email, password })
            });

            if (!response.ok) {
                throw new Error('Login failed');
            }

            const data = await response.json();
            this.token = data.access_token;
            localStorage.setItem('flowforge_token', this.token);
            localStorage.setItem('flowforge_user', JSON.stringify(data.user));
            
            return data;
        } catch (error) {
            console.error('Login error:', error);
            throw error;
        }
    }

    async logout() {
        try {
            if (this.token) {
                await fetch(`${this.baseURL}/api/v1/auth/logout`, {
                    method: 'POST',
                    headers: this.getAuthHeaders()
                });
            }
        } catch (error) {
            console.error('Logout error:', error);
        } finally {
            this.token = null;
            localStorage.removeItem('flowforge_token');
            localStorage.removeItem('flowforge_user');
        }
    }

    // Helper method to get auth headers
    getAuthHeaders() {
        const headers = {
            'Content-Type': 'application/json',
        };
        
        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }
        
        return headers;
    }

    // System Health and Status
    async getSystemHealth() {
        try {
            const response = await fetch(`${this.baseURL}/api/health`);
            return await response.json();
        } catch (error) {
            console.error('Health check error:', error);
            return { status: 'error', message: error.message };
        }
    }

    async getETLStatus() {
        try {
            const response = await fetch(`${this.baseURL}/api/etl/status`);
            return await response.json();
        } catch (error) {
            console.error('ETL status error:', error);
            return { success: false, error: error.message };
        }
    }

    // BOM Analytics - Real Data
    async getBOMAnalytics() {
        try {
            const response = await fetch(`${this.baseURL}/api/bom/analytics`, {
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('BOM analytics error:', error);
            // Fallback to basic structure if API fails
            return {
                component_categories: {
                    labels: ["Connectors", "Wire Harnesses", "Terminals", "Housings"],
                    data: [0, 0, 0, 0],
                    colors: ["#C41E3A", "#1B365D", "#28a745", "#ffc107"]
                },
                summary_metrics: {
                    total_components: 0,
                    active_suppliers: 0,
                    total_projects: 0,
                    avg_cost_per_component: 0
                }
            };
        }
    }

    // Document Library Methods
    async getDocumentLibraries() {
        try {
            const response = await fetch(`${this.baseURL}/api/libraries`, {
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('Document libraries error:', error);
            return [];
        }
    }

    async getDocuments(libraryId) {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/files/library/${libraryId}`, {
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('Documents error:', error);
            return [];
        }
    }

    // File Upload and Processing
    async uploadFile(file, libraryId = null) {
        try {
            const formData = new FormData();
            formData.append('file', file);
            if (libraryId) {
                formData.append('library_id', libraryId);
            }

            const response = await fetch(`${this.baseURL}/api/v1/files/upload`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${this.token}`
                },
                body: formData
            });

            if (!response.ok) {
                throw new Error('Upload failed');
            }

            return await response.json();
        } catch (error) {
            console.error('Upload error:', error);
            throw error;
        }
    }

    async processFile(fileId, processingType = 'basic') {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/files/${fileId}/process`, {
                method: 'POST',
                headers: this.getAuthHeaders(),
                body: JSON.stringify({ processing_type: processingType })
            });

            return await response.json();
        } catch (error) {
            console.error('Process file error:', error);
            throw error;
        }
    }

    // ETL Processing
    async quickProcessETL() {
        try {
            const response = await fetch(`${this.baseURL}/api/etl/quick-process`, {
                method: 'POST',
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('ETL quick process error:', error);
            throw error;
        }
    }

    // Master BOM Methods
    async getMasterBOMs(skip = 0, limit = 100) {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/master-bom?skip=${skip}&limit=${limit}`, {
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('Master BOMs error:', error);
            return [];
        }
    }

    async getMasterBOM(bomId) {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/master-bom/${bomId}`, {
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('Master BOM error:', error);
            throw error;
        }
    }

    // User Activity and Audit Logs
    async getUserActivity(limit = 50) {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/system/activity?limit=${limit}`, {
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('User activity error:', error);
            return [];
        }
    }

    // Version History
    async getFileVersions(fileId) {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/files/${fileId}/versions`, {
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('File versions error:', error);
            return [];
        }
    }

    async restoreFileVersion(fileId, versionId) {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/files/${fileId}/versions/${versionId}/restore`, {
                method: 'POST',
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('Restore version error:', error);
            throw error;
        }
    }

    // System Metrics and Real-time Data
    async getSystemMetrics() {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/system/metrics`, {
                headers: this.getAuthHeaders()
            });
            return await response.json();
        } catch (error) {
            console.error('System metrics error:', error);
            return {
                processing_jobs: 0,
                active_users: 0,
                files_processed_today: 0,
                system_uptime: '0h 0m'
            };
        }
    }

    // Check if user is authenticated
    isAuthenticated() {
        return !!this.token;
    }

    // Get current user from localStorage
    getCurrentUser() {
        const userStr = localStorage.getItem('flowforge_user');
        return userStr ? JSON.parse(userStr) : null;
    }

    // Submit access request
    async submitAccessRequest(name, email, password, reason) {
        try {
            const response = await fetch(`${this.baseURL}/api/v1/auth/request-access`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ name, email, password, reason })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || 'Access request failed');
            }

            return data;
        } catch (error) {
            console.error('Access request failed:', error);
            throw error;
        }
    }
}

// Create global API instance
window.flowForgeAPI = new FlowForgeAPI();

// Export for module use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = FlowForgeAPI;
}
