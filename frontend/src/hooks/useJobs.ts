import { useState, useEffect } from 'react';
import { Job } from '../types';
import { apiClient } from '../services/apiClient';

export function useJobs() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(false);

  const addJob = (job: Job) => {
    setJobs(prev => [job, ...prev]);
  };

  const updateJob = (id: string, updates: Partial<Job>) => {
    setJobs(prev =>
      prev.map(job =>
        job.id === id ? { ...job, ...updates } : job
      )
    );
  };

  const pollJobStatus = async (jobId: string) => {
    try {
      const response = await apiClient.getJobStatus(jobId);
      if (response.success) {
        updateJob(jobId, {
          status: response.data.status,
          progress: response.data.progress || 0,
          completedAt: response.data.completed_at,
          result: response.data.result,
          error: response.data.error,
        });
      }
    } catch (error) {
      console.error('Error polling job status:', error);
    }
  };

  useEffect(() => {
    const interval = setInterval(() => {
      const runningJobs = jobs.filter(job => 
        job.status === 'pending' || job.status === 'running'
      );
      
      runningJobs.forEach(job => {
        pollJobStatus(job.id);
      });
    }, 2000);

    return () => clearInterval(interval);
  }, [jobs]);

  return {
    jobs,
    loading,
    addJob,
    updateJob,
    pollJobStatus,
  };
}