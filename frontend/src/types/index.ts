export interface Document {
  id: string;
  name: string;
  type: 'pdf' | 'docx';
  size: number;
  uploadedAt: string;
  status: 'processing' | 'completed' | 'failed' | 'ready';
  url?: string;
  thumbnail?: string;
}

export interface Job {
  id: string;
  documentId: string;
  type: 'upload' | 'transform' | 'layout' | 'rag' | 'generate';
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
  createdAt: string;
  completedAt?: string;
  result?: any;
  error?: string;
}

export interface RAGQuery {
  id: string;
  documentIds: string[];
  query: string;
  response: string;
  sources?: string[];
  timestamp: string;
}

export interface User {
  id: string;
  name: string;
  email: string;
  avatar?: string;
  theme: 'light' | 'dark';
}

export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
  error?: string;
}