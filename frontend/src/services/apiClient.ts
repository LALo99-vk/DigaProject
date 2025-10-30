import axios, { AxiosInstance, AxiosResponse } from 'axios';
import { ApiResponse } from '../types';

class ApiClient {
  private client: AxiosInstance;

  constructor(baseURL: string = 'http://localhost:8000') {
    this.client = axios.create({
      baseURL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        const token = localStorage.getItem('auth_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response: AxiosResponse) => response,
      (error) => {
        if (error.response?.status === 401) {
          localStorage.removeItem('auth_token');
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }

  // Document Upload
  async uploadDocument(file: File, options?: { runAnalysis?: boolean; extractLayout?: boolean }): Promise<ApiResponse<any>> {
    const formData = new FormData();
    formData.append('file', file);
    if (options?.runAnalysis) formData.append('run_analysis', 'true');
    if (options?.extractLayout) formData.append('extract_layout', 'true');

    const response = await this.client.post('/upload/documents', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return { success: true, data: response.data };
  }

  // RAG Operations
  async indexDocument(documentId: string): Promise<ApiResponse<any>> {
    const response = await this.client.post('/rag/index', { document_id: documentId });
    return { success: true, data: response.data };
  }

  // RAG: index raw texts
  async ragIndex(texts: string[]): Promise<ApiResponse<any>> {
    const response = await this.client.post('/rag/index', { texts });
    return { success: true, data: response.data };
  }

  async queryDocuments(documentIds: string[], query: string): Promise<ApiResponse<any>> {
    const response = await this.client.post('/rag/query', {
      document_ids: documentIds,
      query,
    });
    return { success: true, data: response.data };
  }

  // Text Generation
  async generateQuery(prompt: string, model?: string): Promise<ApiResponse<any>> {
    const response = await this.client.post('/generate/query', {
      prompt,
      model: model || 'gpt-3.5-turbo',
    });
    return { success: true, data: response.data };
  }

  async generateLayout(documentId: string, sections: string[]): Promise<ApiResponse<any>> {
    const response = await this.client.post('/generate/layout', {
      document_id: documentId,
      sections,
    });
    return { success: true, data: response.data };
  }

  // Layout Processing
  async extractLayout(documentId: string): Promise<ApiResponse<any>> {
    const response = await this.client.post('/layout/extract', { document_id: documentId });
    return { success: true, data: response.data };
  }

  // Layout: extract directly from a file upload
  async extractLayoutFromFile(file: File): Promise<ApiResponse<any>> {
    const formData = new FormData();
    formData.append('file', file);
    const response = await this.client.post('/layout/extract', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return { success: true, data: response.data };
  }

  async extractLayoutByFilename(filename: string): Promise<ApiResponse<any>> {
    const response = await this.client.post('/layout/extract-existing', { filename });
    return { success: true, data: response.data };
  }

  async rebuildLayout(documentId: string, layout: any): Promise<ApiResponse<any>> {
    const response = await this.client.post('/layout/rebuild', {
      document_id: documentId,
      layout,
    });
    return { success: true, data: response.data };
  }

  async previewSections(documentId: string): Promise<ApiResponse<any>> {
    const response = await this.client.post('/layout/sections/preview', { document_id: documentId });
    return { success: true, data: response.data };
  }

  async generateSections(documentId: string, sections: string[]): Promise<ApiResponse<any>> {
    const response = await this.client.post('/layout/sections/generate', {
      document_id: documentId,
      sections,
    });
    return { success: true, data: response.data };
  }

  // Generation from LayoutDocument JSON
  async generateFromLayout(layout: any, options?: {
    use_docs?: boolean;
    use_web?: boolean;
    top_k?: number;
    summarize?: boolean;
    expand?: boolean;
    tone?: string | null;
    max_tokens_per_section?: number;
    concurrency?: number;
  }): Promise<ApiResponse<any>> {
    const payload = {
      layout,
      use_docs: options?.use_docs ?? true,
      use_web: options?.use_web ?? false,
      top_k: options?.top_k ?? 3,
      summarize: options?.summarize ?? false,
      expand: options?.expand ?? false,
      tone: options?.tone ?? null,
      max_tokens_per_section: options?.max_tokens_per_section ?? 600,
      concurrency: options?.concurrency ?? 3,
    };
    const response = await this.client.post('/generate/layout', payload);
    return { success: true, data: response.data };
  }

  // Generate specific section indices from a LayoutDocument
  async generateLayoutSections(layout: any, indices: number[], options?: {
    use_docs?: boolean;
    use_web?: boolean;
    top_k?: number;
    summarize?: boolean;
    expand?: boolean;
    tone?: string | null;
    max_tokens_per_section?: number;
    concurrency?: number;
  }): Promise<ApiResponse<any>> {
    const payload = {
      layout,
      indices,
      use_docs: options?.use_docs ?? true,
      use_web: options?.use_web ?? false,
      top_k: options?.top_k ?? 3,
      summarize: options?.summarize ?? false,
      expand: options?.expand ?? false,
      tone: options?.tone ?? null,
      max_tokens_per_section: options?.max_tokens_per_section ?? 600,
      concurrency: options?.concurrency ?? 3,
    };
    const response = await this.client.post('/layout/sections/generate', payload);
    return { success: true, data: response.data };
  }

  async mergeSections(documentId: string, sections: any[]): Promise<ApiResponse<any>> {
    const response = await this.client.post('/layout/sections/merge', {
      document_id: documentId,
      sections,
    });
    return { success: true, data: response.data };
  }

  // Merge for a given LayoutDocument JSON
  async mergeSectionsIntoLayout(layout: any, sections: any[]): Promise<ApiResponse<any>> {
    const response = await this.client.post('/layout/sections/merge', {
      layout,
      sections,
    });
    return { success: true, data: response.data };
  }

  // Background Jobs
  async startTransformJob(documentId: string, transformType: string, params: any): Promise<ApiResponse<any>> {
    const response = await this.client.post('/layout/transform-upload-job', {
      document_id: documentId,
      transform_type: transformType,
      parameters: params,
    });
    return { success: true, data: response.data };
  }

  async getJobStatus(jobId: string): Promise<ApiResponse<any>> {
    const response = await this.client.get(`/layout/job/${jobId}`);
    return { success: true, data: response.data };
  }

  async getJobResult(jobId: string): Promise<ApiResponse<any>> {
    const response = await this.client.get(`/layout/job/${jobId}/result`);
    return { success: true, data: response.data };
  }

  async downloadJobResult(jobId: string): Promise<Blob> {
    const response = await this.client.get(`/layout/job/${jobId}/result`, {
      responseType: 'blob',
    });
    return response.data;
  }

  // Rebuild a DOCX from layout JSON and download
  async rebuildLayoutDownload(layout: any, filename?: string): Promise<Blob> {
    const params = new URLSearchParams();
    params.set('download', 'true');
    const response = await this.client.post(`/layout/rebuild?${params.toString()}`,
      { layout, filename },
      { responseType: 'blob' }
    );
    return response.data;
  }
}

export const apiClient = new ApiClient();