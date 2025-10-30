import { useState } from 'react';
import { Card, CardHeader } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Modal } from '../components/ui/Modal';
import { ProgressBar } from '../components/ui/ProgressBar';
import { useDocuments } from '../hooks/useDocuments';
import { useJobs } from '../hooks/useJobs';
import { apiClient } from '../services/apiClient';
import {
  Shuffle,
  FileText,
  Wand2,
  Languages,
  FileDown,
  Settings,
  Play,
  Pause,
  RotateCcw,
  CheckCircle2,
  Clock,
  AlertCircle
} from 'lucide-react';

interface TransformationJob {
  id: string;
  documentId: string;
  type: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
  parameters: any;
  result?: any;
  createdAt: string;
}

export function TransformHub() {
  const { documents } = useDocuments();
  const { jobs, addJob } = useJobs();
  const [selectedDocument, setSelectedDocument] = useState<string>('');
  const [transformationType, setTransformationType] = useState<string>('');
  const [parameters, setParameters] = useState<any>({});
  const [showParameterModal, setShowParameterModal] = useState(false);
  const [isStartingJob, setIsStartingJob] = useState(false);
  const [batchMode, setBatchMode] = useState(false);
  const [selectedDocuments, setSelectedDocuments] = useState<string[]>([]);

  const transformationTypes = [
    {
      id: 'summarize',
      name: 'Summarize',
      description: 'Create concise summaries of your documents',
      icon: FileText,
      color: 'blue',
      parameters: ['length', 'style', 'focus_areas']
    },
    {
      id: 'rewrite',
      name: 'Rewrite',
      description: 'Rewrite content with different tone and style',
      icon: Wand2,
      color: 'purple',
      parameters: ['tone', 'style', 'target_audience', 'formality']
    },
    {
      id: 'translate',
      name: 'Translate',
      description: 'Translate documents to different languages',
      icon: Languages,
      color: 'green',
      parameters: ['target_language', 'preserve_formatting', 'cultural_adaptation']
    },
    {
      id: 'simplify',
      name: 'Simplify',
      description: 'Make complex content easier to understand',
      icon: RotateCcw,
      color: 'orange',
      parameters: ['reading_level', 'preserve_technical_terms', 'add_explanations']
    },
    {
      id: 'enhance',
      name: 'Enhance',
      description: 'Improve grammar, style, and clarity',
      icon: CheckCircle2,
      color: 'emerald',
      parameters: ['enhancement_type', 'preserve_voice', 'add_citations']
    },
    {
      id: 'extract',
      name: 'Extract Data',
      description: 'Extract specific information from documents',
      icon: FileDown,
      color: 'red',
      parameters: ['extraction_type', 'output_format', 'include_context']
    }
  ];

  const handleStartTransformation = async () => {
    if (!selectedDocument || !transformationType) return;

    setIsStartingJob(true);
    try {
      const response = await apiClient.startTransformJob(
        selectedDocument,
        transformationType,
        parameters
      );

      if (response.success) {
        const newJob = {
          id: response.data.job_id,
          documentId: selectedDocument,
          type: transformationType,
          status: 'pending' as const,
          progress: 0,
          parameters,
          createdAt: new Date().toISOString(),
        };

        addJob(newJob);
        setShowParameterModal(false);
        resetForm();
      }
    } catch (error) {
      console.error('Failed to start transformation:', error);
    } finally {
      setIsStartingJob(false);
    }
  };

  const handleBatchTransformation = async () => {
    if (selectedDocuments.length === 0 || !transformationType) return;

    setIsStartingJob(true);
    try {
      for (const docId of selectedDocuments) {
        const response = await apiClient.startTransformJob(
          docId,
          transformationType,
          parameters
        );

        if (response.success) {
          const newJob = {
            id: response.data.job_id,
            documentId: docId,
            type: transformationType,
            status: 'pending' as const,
            progress: 0,
            parameters,
            createdAt: new Date().toISOString(),
          };

          addJob(newJob);
        }
      }

      setShowParameterModal(false);
      resetForm();
    } catch (error) {
      console.error('Failed to start batch transformation:', error);
    } finally {
      setIsStartingJob(false);
    }
  };

  const resetForm = () => {
    setSelectedDocument('');
    setSelectedDocuments([]);
    setTransformationType('');
    setParameters({});
    setBatchMode(false);
  };

  const openParameterModal = (type: string) => {
    setTransformationType(type);
    setShowParameterModal(true);
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed': return <CheckCircle2 className="w-4 h-4 text-green-600" />;
      case 'failed': return <AlertCircle className="w-4 h-4 text-red-600" />;
      case 'running': return <Play className="w-4 h-4 text-blue-600" />;
      default: return <Clock className="w-4 h-4 text-yellow-600" />;
    }
  };

  const getColorClasses = (color: string) => {
    const colors = {
      blue: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300',
      purple: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-300',
      green: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300',
      orange: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-300',
      emerald: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-300',
      red: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300',
    };
    return colors[color as keyof typeof colors] || colors.blue;
  };

  const transformationJobs = jobs.filter(job => 
    transformationTypes.some(type => type.id === job.type)
  );

  return (
    <div className="p-6 space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-gray-100">Document Transformation</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">
            Transform your documents with AI-powered processing
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <Button
            variant="outline"
            onClick={() => setBatchMode(!batchMode)}
            icon={batchMode ? FileText : Shuffle}
          >
            {batchMode ? 'Single Mode' : 'Batch Mode'}
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Transformation Types */}
        <div className="lg:col-span-2">
          <Card>
            <CardHeader title="Available Transformations" />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {transformationTypes.map((type) => {
                const Icon = type.icon;
                return (
                  <div
                    key={type.id}
                    className="p-6 border border-gray-200 dark:border-gray-700 rounded-xl hover:border-gray-300 dark:hover:border-gray-600 transition-all cursor-pointer group"
                    onClick={() => openParameterModal(type.id)}
                  >
                    <div className="flex items-center mb-4">
                      <div className={`p-3 rounded-lg ${getColorClasses(type.color)} mr-4`}>
                        <Icon className="w-6 h-6" />
                      </div>
                      <div>
                        <h3 className="font-semibold text-gray-900 dark:text-gray-100 group-hover:text-blue-600 dark:group-hover:text-blue-400 transition-colors">
                          {type.name}
                        </h3>
                      </div>
                    </div>
                    <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
                      {type.description}
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {type.parameters.slice(0, 3).map((param) => (
                        <span
                          key={param}
                          className="px-2 py-1 text-xs bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400 rounded-full"
                        >
                          {param.replace('_', ' ')}
                        </span>
                      ))}
                      {type.parameters.length > 3 && (
                        <span className="px-2 py-1 text-xs bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400 rounded-full">
                          +{type.parameters.length - 3} more
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>
        </div>

        {/* Active Jobs */}
        <div>
          <Card>
            <CardHeader title="Active Transformations" />
            <div className="space-y-4">
              {transformationJobs.length === 0 ? (
                <div className="text-center py-8">
                  <Shuffle className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                  <p className="text-gray-500 dark:text-gray-400">No active transformations</p>
                  <p className="text-sm text-gray-400 dark:text-gray-500 mt-1">
                    Start a transformation to see progress here
                  </p>
                </div>
              ) : (
                transformationJobs.slice(0, 5).map((job) => {
                  const document = documents.find(doc => doc.id === job.documentId);
                  const transformType = transformationTypes.find(type => type.id === job.type);
                  
                  return (
                    <div key={job.id} className="p-4 bg-gray-50 dark:bg-gray-700 rounded-lg">
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center">
                          {getStatusIcon(job.status)}
                          <span className="ml-2 font-medium text-gray-900 dark:text-gray-100">
                            {transformType?.name || job.type}
                          </span>
                        </div>
                        <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                          job.status === 'completed' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300' :
                          job.status === 'failed' ? 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300' :
                          job.status === 'running' ? 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300' :
                          'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300'
                        }`}>
                          {job.status}
                        </span>
                      </div>
                      
                      <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">
                        {document?.name || 'Unknown document'}
                      </p>
                      
                      {job.status === 'running' && (
                        <ProgressBar progress={job.progress} showPercentage={false} />
                      )}
                      
                      <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
                        {new Date(job.createdAt).toLocaleString()}
                      </p>
                    </div>
                  );
                })
              )}
            </div>
          </Card>
        </div>
      </div>

      {/* Parameter Configuration Modal */}
      <Modal
        isOpen={showParameterModal}
        onClose={() => setShowParameterModal(false)}
        title={`Configure ${transformationTypes.find(t => t.id === transformationType)?.name || 'Transformation'}`}
        size="lg"
      >
        <div className="space-y-6">
          {/* Document Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              {batchMode ? 'Select Documents' : 'Select Document'}
            </label>
            {batchMode ? (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {documents.map((doc) => (
                  <label key={doc.id} className="flex items-center p-3 border border-gray-200 dark:border-gray-700 rounded-lg cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-700">
                    <input
                      type="checkbox"
                      checked={selectedDocuments.includes(doc.id)}
                      onChange={(e) => {
                        if (e.target.checked) {
                          setSelectedDocuments(prev => [...prev, doc.id]);
                        } else {
                          setSelectedDocuments(prev => prev.filter(id => id !== doc.id));
                        }
                      }}
                      className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                    />
                    <div className="ml-3">
                      <p className="text-sm font-medium text-gray-900 dark:text-gray-100">{doc.name}</p>
                      <p className="text-xs text-gray-500 dark:text-gray-400">
                        {new Date(doc.uploadedAt).toLocaleDateString()}
                      </p>
                    </div>
                  </label>
                ))}
              </div>
            ) : (
              <select
                value={selectedDocument}
                onChange={(e) => setSelectedDocument(e.target.value)}
                className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
              >
                <option value="">Choose a document...</option>
                {documents.map((doc) => (
                  <option key={doc.id} value={doc.id}>
                    {doc.name}
                  </option>
                ))}
              </select>
            )}
          </div>

          {/* Parameters */}
          <TransformationParameters
            type={transformationType}
            parameters={parameters}
            onChange={setParameters}
          />

          {/* Actions */}
          <div className="flex justify-end space-x-3">
            <Button variant="outline" onClick={() => setShowParameterModal(false)}>
              Cancel
            </Button>
            <Button
              onClick={batchMode ? handleBatchTransformation : handleStartTransformation}
              disabled={
                isStartingJob || 
                (batchMode ? selectedDocuments.length === 0 : !selectedDocument) || 
                !transformationType
              }
            >
              {isStartingJob ? 'Starting...' : `Start ${batchMode ? 'Batch ' : ''}Transformation`}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

interface TransformationParametersProps {
  type: string;
  parameters: any;
  onChange: (params: any) => void;
}

function TransformationParameters({ type, parameters, onChange }: TransformationParametersProps) {
  const updateParameter = (key: string, value: any) => {
    onChange({ ...parameters, [key]: value });
  };

  const renderParameterInput = (paramKey: string, paramConfig: any) => {
    switch (paramConfig.type) {
      case 'select':
        return (
          <select
            value={parameters[paramKey] || ''}
            onChange={(e) => updateParameter(paramKey, e.target.value)}
            className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
          >
            <option value="">Choose...</option>
            {paramConfig.options.map((option: any) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        );
      case 'checkbox':
        return (
          <label className="flex items-center">
            <input
              type="checkbox"
              checked={parameters[paramKey] || false}
              onChange={(e) => updateParameter(paramKey, e.target.checked)}
              className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
            />
            <span className="ml-2 text-sm text-gray-700 dark:text-gray-300">
              {paramConfig.label}
            </span>
          </label>
        );
      case 'textarea':
        return (
          <textarea
            value={parameters[paramKey] || ''}
            onChange={(e) => updateParameter(paramKey, e.target.value)}
            placeholder={paramConfig.placeholder}
            className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
            rows={3}
          />
        );
      default:
        return (
          <input
            type="text"
            value={parameters[paramKey] || ''}
            onChange={(e) => updateParameter(paramKey, e.target.value)}
            placeholder={paramConfig.placeholder}
            className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
          />
        );
    }
  };

  const getParameterConfig = (type: string) => {
    const configs: Record<string, Record<string, any>> = {
      summarize: {
        length: {
          type: 'select',
          label: 'Summary Length',
          options: [
            { value: 'short', label: 'Short (1-2 paragraphs)' },
            { value: 'medium', label: 'Medium (3-5 paragraphs)' },
            { value: 'long', label: 'Long (6+ paragraphs)' }
          ]
        },
        style: {
          type: 'select',
          label: 'Writing Style',
          options: [
            { value: 'bullet', label: 'Bullet Points' },
            { value: 'paragraph', label: 'Paragraphs' },
            { value: 'executive', label: 'Executive Summary' }
          ]
        },
        focus_areas: {
          type: 'textarea',
          label: 'Focus Areas',
          placeholder: 'Specify what aspects to focus on...'
        }
      },
      rewrite: {
        tone: {
          type: 'select',
          label: 'Tone',
          options: [
            { value: 'professional', label: 'Professional' },
            { value: 'casual', label: 'Casual' },
            { value: 'academic', label: 'Academic' },
            { value: 'creative', label: 'Creative' }
          ]
        },
        target_audience: {
          type: 'text',
          label: 'Target Audience',
          placeholder: 'e.g., executives, students, general public...'
        },
        formality: {
          type: 'select',
          label: 'Formality Level',
          options: [
            { value: 'very_formal', label: 'Very Formal' },
            { value: 'formal', label: 'Formal' },
            { value: 'neutral', label: 'Neutral' },
            { value: 'informal', label: 'Informal' }
          ]
        }
      },
      translate: {
        target_language: {
          type: 'select',
          label: 'Target Language',
          options: [
            { value: 'es', label: 'Spanish' },
            { value: 'fr', label: 'French' },
            { value: 'de', label: 'German' },
            { value: 'it', label: 'Italian' },
            { value: 'pt', label: 'Portuguese' },
            { value: 'zh', label: 'Chinese' },
            { value: 'ja', label: 'Japanese' },
            { value: 'ko', label: 'Korean' }
          ]
        },
        preserve_formatting: {
          type: 'checkbox',
          label: 'Preserve original formatting'
        },
        cultural_adaptation: {
          type: 'checkbox',
          label: 'Adapt content for target culture'
        }
      }
    };

    return configs[type] || {};
  };

  const parameterConfig = getParameterConfig(type);

  return (
    <div className="space-y-4">
      <h4 className="font-medium text-gray-900 dark:text-gray-100">Transformation Parameters</h4>
      {Object.entries(parameterConfig).map(([key, config]) => (
        <div key={key}>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            {config.label}
          </label>
          {renderParameterInput(key, config)}
        </div>
      ))}
    </div>
  );
}