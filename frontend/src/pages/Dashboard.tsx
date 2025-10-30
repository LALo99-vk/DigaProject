import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Card, CardHeader } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { ProgressBar } from '../components/ui/ProgressBar';
import { useDocuments } from '../hooks/useDocuments';
import { useJobs } from '../hooks/useJobs';
import {
  FileText,
  Upload,
  CheckCircle,
  AlertCircle,
  Clock,
  TrendingUp,
  Activity,
  Users
} from 'lucide-react';

export function Dashboard() {
  const { documents } = useDocuments();
  const { jobs } = useJobs();

  const stats = {
    totalDocuments: documents.length,
    processedToday: documents.filter(doc => {
      const today = new Date().toDateString();
      return new Date(doc.uploadedAt).toDateString() === today;
    }).length,
    activeJobs: jobs.filter(job => job.status === 'running' || job.status === 'pending').length,
    successRate: documents.length > 0 
      ? Math.round((documents.filter(doc => doc.status === 'completed').length / documents.length) * 100)
      : 0,
  };

  const recentDocuments = documents.slice(0, 5);
  const recentJobs = jobs.slice(0, 5);

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed': return <CheckCircle className="w-5 h-5 text-green-600" />;
      case 'failed': return <AlertCircle className="w-5 h-5 text-red-600" />;
      case 'processing': return <Clock className="w-5 h-5 text-yellow-600" />;
      default: return <FileText className="w-5 h-5 text-gray-600" />;
    }
  };

  const getJobStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'failed': return 'danger';
      case 'running': return 'primary';
      default: return 'warning';
    }
  };

  return (
    <div className="p-6 space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-gray-100">Dashboard</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">Monitor your document processing activities</p>
        </div>
        <Button icon={Upload} size="lg">
          <Link to="/upload" className="flex items-center">
            Upload New Document
          </Link>
        </Button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <div className="flex items-center">
            <div className="p-2 bg-blue-100 dark:bg-blue-900 rounded-lg mr-4">
              <FileText className="w-6 h-6 text-blue-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">{stats.totalDocuments}</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">Total Documents</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center">
            <div className="p-2 bg-green-100 dark:bg-green-900 rounded-lg mr-4">
              <TrendingUp className="w-6 h-6 text-green-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">{stats.processedToday}</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">Processed Today</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center">
            <div className="p-2 bg-yellow-100 dark:bg-yellow-900 rounded-lg mr-4">
              <Activity className="w-6 h-6 text-yellow-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">{stats.activeJobs}</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">Active Jobs</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center">
            <div className="p-2 bg-purple-100 dark:bg-purple-900 rounded-lg mr-4">
              <Users className="w-6 h-6 text-purple-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">{stats.successRate}%</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">Success Rate</p>
            </div>
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Documents */}
        <Card>
          <CardHeader title="Recent Documents" />
          <div className="space-y-4">
            {recentDocuments.length === 0 ? (
              <p className="text-gray-500 dark:text-gray-400 text-center py-8">No documents yet</p>
            ) : (
              recentDocuments.map((doc) => (
                <div key={doc.id} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700 rounded-lg">
                  <div className="flex items-center">
                    <div className="mr-3">
                      {getStatusIcon(doc.status)}
                    </div>
                    <div>
                      <p className="font-medium text-gray-900 dark:text-gray-100">{doc.name}</p>
                      <p className="text-sm text-gray-600 dark:text-gray-400">
                        {new Date(doc.uploadedAt).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                  <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                    doc.status === 'completed' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300' :
                    doc.status === 'failed' ? 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300' :
                    doc.status === 'processing' ? 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300' :
                    'bg-gray-100 text-gray-800 dark:bg-gray-600 dark:text-gray-300'
                  }`}>
                    {doc.status}
                  </span>
                </div>
              ))
            )}
          </div>
        </Card>

        {/* Recent Jobs */}
        <Card>
          <CardHeader title="Recent Jobs" />
          <div className="space-y-4">
            {recentJobs.length === 0 ? (
              <p className="text-gray-500 dark:text-gray-400 text-center py-8">No jobs yet</p>
            ) : (
              recentJobs.map((job) => (
                <div key={job.id} className="p-3 bg-gray-50 dark:bg-gray-700 rounded-lg">
                  <div className="flex items-center justify-between mb-2">
                    <p className="font-medium text-gray-900 dark:text-gray-100 capitalize">
                      {job.type} Job
                    </p>
                    <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                      job.status === 'completed' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300' :
                      job.status === 'failed' ? 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300' :
                      job.status === 'running' ? 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300' :
                      'bg-gray-100 text-gray-800 dark:bg-gray-600 dark:text-gray-300'
                    }`}>
                      {job.status}
                    </span>
                  </div>
                  {job.status === 'running' && (
                    <ProgressBar 
                      progress={job.progress} 
                      variant={getJobStatusColor(job.status) as any}
                      showPercentage={false}
                    />
                  )}
                  <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                    {new Date(job.createdAt).toLocaleString()}
                  </p>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}