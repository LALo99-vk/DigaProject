import { useState, useEffect } from 'react';
import { Card, CardHeader } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { ProgressBar } from '../components/ui/ProgressBar';
import { useJobs } from '../hooks/useJobs';
import { useDocuments } from '../hooks/useDocuments';
import { apiClient } from '../services/apiClient';
import {
  Activity,
  Download,
  RefreshCw,
  Trash2,
  CheckCircle2,
  AlertCircle,
  Clock,
  Play,
  Pause,
  Filter,
  Search,
  Calendar,
  FileText
} from 'lucide-react';

export function JobManagement() {
  const { jobs, updateJob } = useJobs();
  const { documents } = useDocuments();
  const [filter, setFilter] = useState<'all' | 'running' | 'completed' | 'failed'>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [sortBy, setSortBy] = useState<'date' | 'status' | 'type'>('date');
  const [isRefreshing, setIsRefreshing] = useState(false);

  const filteredJobs = jobs
    .filter(job => {
      if (filter !== 'all' && job.status !== filter) return false;
      if (searchTerm) {
        const document = documents.find(doc => doc.id === job.documentId);
        const searchLower = searchTerm.toLowerCase();
        return (
          job.type.toLowerCase().includes(searchLower) ||
          document?.name.toLowerCase().includes(searchLower) ||
          job.id.toLowerCase().includes(searchLower)
        );
      }
      return true;
    })
    .sort((a, b) => {
      switch (sortBy) {
        case 'date':
          return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime();
        case 'status':
          return a.status.localeCompare(b.status);
        case 'type':
          return a.type.localeCompare(b.type);
        default:
          return 0;
      }
    });

  const handleRefreshJobs = async () => {
    setIsRefreshing(true);
    try {
      const runningJobs = jobs.filter(job => 
        job.status === 'pending' || job.status === 'running'
      );
      
      for (const job of runningJobs) {
        try {
          const response = await apiClient.getJobStatus(job.id);
          if (response.success) {
            updateJob(job.id, {
              status: response.data.status,
              progress: response.data.progress || 0,
              completedAt: response.data.completed_at,
              result: response.data.result,
              error: response.data.error,
            });
          }
        } catch (error) {
          console.error(`Failed to refresh job ${job.id}:`, error);
        }
      }
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleDownloadResult = async (jobId: string) => {
    try {
      const blob = await apiClient.downloadJobResult(jobId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.style.display = 'none';
      a.href = url;
      a.download = `job-${jobId}-result.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      console.error('Failed to download result:', error);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed': return <CheckCircle2 className="w-5 h-5 text-green-600" />;
      case 'failed': return <AlertCircle className="w-5 h-5 text-red-600" />;
      case 'running': return <Play className="w-5 h-5 text-blue-600" />;
      default: return <Clock className="w-5 h-5 text-yellow-600" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300';
      case 'failed': return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300';
      case 'running': return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300';
      default: return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300';
    }
  };

  const formatDuration = (startTime: string, endTime?: string) => {
    const start = new Date(startTime);
    const end = endTime ? new Date(endTime) : new Date();
    const duration = end.getTime() - start.getTime();
    
    const minutes = Math.floor(duration / 60000);
    const seconds = Math.floor((duration % 60000) / 1000);
    
    if (minutes > 0) {
      return `${minutes}m ${seconds}s`;
    }
    return `${seconds}s`;
  };

  const stats = {
    total: jobs.length,
    running: jobs.filter(job => job.status === 'running').length,
    completed: jobs.filter(job => job.status === 'completed').length,
    failed: jobs.filter(job => job.status === 'failed').length,
  };

  return (
    <div className="p-6 space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-gray-100">Job Management</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">
            Monitor and manage your document processing jobs
          </p>
        </div>
        <Button
          onClick={handleRefreshJobs}
          disabled={isRefreshing}
          icon={RefreshCw}
          className={isRefreshing ? 'animate-spin' : ''}
        >
          Refresh
        </Button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <div className="flex items-center">
            <div className="p-2 bg-gray-100 dark:bg-gray-700 rounded-lg mr-4">
              <Activity className="w-6 h-6 text-gray-600 dark:text-gray-400" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">{stats.total}</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">Total Jobs</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center">
            <div className="p-2 bg-blue-100 dark:bg-blue-900 rounded-lg mr-4">
              <Play className="w-6 h-6 text-blue-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">{stats.running}</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">Running</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center">
            <div className="p-2 bg-green-100 dark:bg-green-900 rounded-lg mr-4">
              <CheckCircle2 className="w-6 h-6 text-green-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">{stats.completed}</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">Completed</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center">
            <div className="p-2 bg-red-100 dark:bg-red-900 rounded-lg mr-4">
              <AlertCircle className="w-6 h-6 text-red-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">{stats.failed}</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">Failed</p>
            </div>
          </div>
        </Card>
      </div>

      {/* Filters and Search */}
      <Card>
        <div className="flex flex-col md:flex-row md:items-center md:justify-between space-y-4 md:space-y-0">
          <div className="flex items-center space-x-4">
            <div className="relative">
              <Search className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                placeholder="Search jobs..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 pr-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
              />
            </div>

            <select
              value={filter}
              onChange={(e) => setFilter(e.target.value as any)}
              className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
            >
              <option value="all">All Status</option>
              <option value="running">Running</option>
              <option value="completed">Completed</option>
              <option value="failed">Failed</option>
            </select>

            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
            >
              <option value="date">Sort by Date</option>
              <option value="status">Sort by Status</option>
              <option value="type">Sort by Type</option>
            </select>
          </div>

          <div className="text-sm text-gray-600 dark:text-gray-400">
            Showing {filteredJobs.length} of {jobs.length} jobs
          </div>
        </div>
      </Card>

      {/* Jobs List */}
      <Card>
        <CardHeader title="Jobs" />
        <div className="space-y-4">
          {filteredJobs.length === 0 ? (
            <div className="text-center py-12">
              <Activity className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 dark:text-gray-100 mb-2">
                No jobs found
              </h3>
              <p className="text-gray-600 dark:text-gray-400">
                {searchTerm || filter !== 'all' 
                  ? 'Try adjusting your search or filter criteria'
                  : 'Start processing documents to see jobs here'
                }
              </p>
            </div>
          ) : (
            filteredJobs.map((job) => {
              const document = documents.find(doc => doc.id === job.documentId);
              
              return (
                <div key={job.id} className="p-6 border border-gray-200 dark:border-gray-700 rounded-lg">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center">
                      {getStatusIcon(job.status)}
                      <div className="ml-3">
                        <h3 className="font-semibold text-gray-900 dark:text-gray-100 capitalize">
                          {job.type.replace('_', ' ')} Job
                        </h3>
                        <p className="text-sm text-gray-600 dark:text-gray-400">
                          {document?.name || 'Unknown document'} • Job ID: {job.id}
                        </p>
                      </div>
                    </div>
                    
                    <div className="flex items-center space-x-3">
                      <span className={`px-3 py-1 text-sm font-medium rounded-full ${getStatusColor(job.status)}`}>
                        {job.status}
                      </span>
                      
                      {job.status === 'completed' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleDownloadResult(job.id)}
                          icon={Download}
                        >
                          Download
                        </Button>
                      )}
                    </div>
                  </div>

                  {job.status === 'running' && (
                    <div className="mb-4">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-sm text-gray-600 dark:text-gray-400">Progress</span>
                        <span className="text-sm font-medium text-gray-900 dark:text-gray-100">
                          {job.progress}%
                        </span>
                      </div>
                      <ProgressBar progress={job.progress} variant="primary" showPercentage={false} />
                    </div>
                  )}

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                    <div>
                      <span className="text-gray-500 dark:text-gray-400">Started:</span>
                      <p className="font-medium text-gray-900 dark:text-gray-100">
                        {new Date(job.createdAt).toLocaleString()}
                      </p>
                    </div>
                    
                    {job.completedAt && (
                      <div>
                        <span className="text-gray-500 dark:text-gray-400">Completed:</span>
                        <p className="font-medium text-gray-900 dark:text-gray-100">
                          {new Date(job.completedAt).toLocaleString()}
                        </p>
                      </div>
                    )}
                    
                    <div>
                      <span className="text-gray-500 dark:text-gray-400">Duration:</span>
                      <p className="font-medium text-gray-900 dark:text-gray-100">
                        {formatDuration(job.createdAt, job.completedAt)}
                      </p>
                    </div>
                  </div>

                  {job.error && (
                    <div className="mt-4 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
                      <p className="text-sm text-red-800 dark:text-red-200">
                        <strong>Error:</strong> {job.error}
                      </p>
                    </div>
                  )}

                  {job.result && job.status === 'completed' && (
                    <div className="mt-4 p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                      <p className="text-sm text-green-800 dark:text-green-200">
                        <strong>Result:</strong> Job completed successfully
                      </p>
                      {job.result.output_file && (
                        <p className="text-xs text-green-700 dark:text-green-300 mt-1">
                          Output file: {job.result.output_file}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </Card>
    </div>
  );
}