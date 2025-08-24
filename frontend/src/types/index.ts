// FlowForge ETL System - TypeScript Type Definitions

export interface User {
  id: number;
  email: string;
  full_name?: string;
  role: 'admin' | 'operator' | 'viewer';
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
  last_login?: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface MasterBOM {
  id: number;
  filename: string;
  original_filename: string;
  version: number;
  file_path: string;
  file_size: number;
  total_parts: number;
  projects: string[];
  upload_notes?: string;
  uploaded_by: number;
  created_at: string;
  updated_at: string;
}

export interface MasterBOMPart {
  id: number;
  part_number: string;
  part_description?: string;
  project_values: Record<string, string>;
  category?: string;
  manufacturer?: string;
  unit_price?: number;
  master_bom_id: number;
  created_at: string;
  updated_at: string;
}

export interface ProcessingJob {
  id: number;
  job_id: string;
  original_filename: string;
  file_size: number;
  selected_project: string;
  part_number_column: string;
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled';
  progress_percentage: number;
  current_step?: string;
  total_rows?: number;
  matched_rows?: number;
  unmatched_rows?: number;
  error_rows?: number;
  error_message?: string;
  user_id: number;
  master_bom_id: number;
  created_at: string;
  started_at?: string;
  completed_at?: string;
  updated_at: string;
}

export interface ProcessedResult {
  id: number;
  result_id: string;
  filename: string;
  file_size: number;
  match_stats: {
    total_rows: number;
    matched_rows: number;
    unmatched_rows: number;
    error_rows: number;
    match_rate: number;
  };
  download_count: number;
  job_id: number;
  created_at: string;
  expires_at?: string;
  last_downloaded?: string;
}

export interface FileValidationResult {
  is_valid: boolean;
  errors: string[];
  warnings: string[];
  file_info: {
    filename: string;
    size: number;
    type?: string;
  };
}

export interface ApiResponse<T = any> {
  data: T;
  message?: string;
  success: boolean;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface SystemHealth {
  status: 'healthy' | 'unhealthy';
  service: string;
  version: string;
  environment: string;
  timestamp: number;
  checks?: Record<string, {
    status: 'healthy' | 'unhealthy';
    error?: string;
  }>;
}
