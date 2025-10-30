import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { DropZone } from '../components/upload/DropZone';
import { Card } from '../components/ui/Card';
// import { Button } from '../components/ui/Button';
import { useDocuments } from '../hooks/useDocuments';
import { useJobs } from '../hooks/useJobs';
import { apiClient } from '../services/apiClient';
import { FileText, Zap, LayoutGrid as Layout } from 'lucide-react';

interface UploadOptions {
  runAnalysis: boolean;
  extractLayout: boolean;
}

export function Upload() {
  // const [uploading, setUploading] = useState(false);
  const { addDocument, updateDocument } = useDocuments();
  const { addJob, updateJob } = useJobs();
  const [lastMessage, setLastMessage] = useState<string | null>(null);
  // const [downloadUrl, setDownloadUrl] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleFileUpload = async (files: File[], options: UploadOptions) => {
    // setUploading(true);

    try {
      for (const file of files) {
        // Create document entry
        const doc = {
          id: Math.random().toString(36).substr(2, 9),
          name: file.name,
          type: file.name.endsWith('.pdf') ? 'pdf' as const : 'docx' as const,
          size: file.size,
          uploadedAt: new Date().toISOString(),
          status: 'processing' as const,
        };

        addDocument(doc);

        // Create upload job
        const job = {
          id: Math.random().toString(36).substr(2, 9),
          documentId: doc.id,
          type: 'upload' as const,
          status: 'running' as const,
          progress: 0,
          createdAt: new Date().toISOString(),
        };

        addJob(job);

        try {
          // Upload to backend
          const uploadRes = await apiClient.uploadDocument(file, options);
          if (!uploadRes.success) throw new Error(uploadRes.error || 'Upload failed');

          updateDocument(doc.id, { status: 'completed' });
          updateJob(job.id, { status: 'completed', progress: 100 });
          setLastMessage(`Uploaded ${file.name} (${uploadRes.data.filename}) with ${uploadRes.data.count} chunks.`);

          // Store uploaded backend filename on the document for later use
          updateDocument(doc.id, { url: uploadRes.data.filename });

          // Immediately extract layout so the editor can render without waiting
          let extractedLayout: any | null = null;
          try {
            const extractRes = await apiClient.extractLayoutByFilename(uploadRes.data.filename);
            if (extractRes.success) {
              extractedLayout = extractRes.data;
            }
          } catch (e) {
            // best effort; editor will retry
          }

          // Route to editor with filename and optional pre-fetched layout
          navigate(`/editor/${doc.id}`, { state: { filename: uploadRes.data.filename, name: file.name, layout: extractedLayout } });
        } catch (error: any) {
          console.error('Upload failed:', error);
          updateDocument(doc.id, { status: 'failed' });
          updateJob(job.id, { status: 'failed', error: 'Upload failed' });
          setLastMessage(`Failed to upload ${file.name}: ${error?.message || 'Upload failed'}`);
        }
      }
    } finally {
      // setUploading(false);
    }
  };

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-gray-100 mb-2">
          Upload Documents
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          Upload PDF or DOCX files for AI-powered analysis and transformation
        </p>
      </div>

      {/* Upload Zone */}
      <DropZone onFileSelect={handleFileUpload} />

      {lastMessage && (
        <div className="mt-6 text-sm text-gray-700 dark:text-gray-300">
          {lastMessage}
        </div>
      )}

      {/* Download link is handled on the editor page after rebuild */}

      {/* Features */}
      <div className="mt-12">
        <h2 className="text-xl font-semibold text-gray-900 dark:text-gray-100 mb-6 text-center">
          Powered by AI
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Card className="text-center">
            <Zap className="w-12 h-12 text-blue-600 mx-auto mb-4" />
            <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-2">AI Analysis</h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              Intelligent content analysis and understanding for better document processing
            </p>
          </Card>

          <Card className="text-center">
            <Layout className="w-12 h-12 text-green-600 mx-auto mb-4" />
            <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-2">Layout Extraction</h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              Preserve document structure and formatting for accurate transformations
            </p>
          </Card>

          <Card className="text-center">
            <FileText className="w-12 h-12 text-purple-600 mx-auto mb-4" />
            <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-2">Smart Processing</h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              Advanced document transformation with context-aware generation
            </p>
          </Card>
        </div>
      </div>
    </div>
  );
}