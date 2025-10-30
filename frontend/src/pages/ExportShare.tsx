import { useState } from 'react';
import { Card, CardHeader } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Modal } from '../components/ui/Modal';
import { useDocuments } from '../hooks/useDocuments';
import { apiClient } from '../services/apiClient';
import {
  Download,
  Share2,
  FileText,
  Mail,
  Link,
  Copy,
  Settings,
  CheckCircle2,
  Globe,
  Lock,
  Calendar,
  Users
} from 'lucide-react';

interface ExportOptions {
  format: 'pdf' | 'docx' | 'txt' | 'html';
  includeMetadata: boolean;
  watermark: boolean;
  password?: string;
}

interface ShareOptions {
  visibility: 'public' | 'private' | 'password';
  expiresAt?: string;
  allowDownload: boolean;
  allowComments: boolean;
  password?: string;
}

export function ExportShare() {
  const { documents } = useDocuments();
  const [selectedDocuments, setSelectedDocuments] = useState<string[]>([]);
  const [showExportModal, setShowExportModal] = useState(false);
  const [showShareModal, setShowShareModal] = useState(false);
  const [exportOptions, setExportOptions] = useState<ExportOptions>({
    format: 'pdf',
    includeMetadata: true,
    watermark: false,
  });
  const [shareOptions, setShareOptions] = useState<ShareOptions>({
    visibility: 'private',
    allowDownload: true,
    allowComments: false,
  });
  const [isExporting, setIsExporting] = useState(false);
  const [isSharing, setIsSharing] = useState(false);
  const [shareUrl, setShareUrl] = useState('');
  const [showSuccess, setShowSuccess] = useState(false);

  const handleDocumentToggle = (documentId: string) => {
    setSelectedDocuments(prev =>
      prev.includes(documentId)
        ? prev.filter(id => id !== documentId)
        : [...prev, documentId]
    );
  };

  const handleSelectAll = () => {
    if (selectedDocuments.length === documents.length) {
      setSelectedDocuments([]);
    } else {
      setSelectedDocuments(documents.map(doc => doc.id));
    }
  };

  const handleExport = async () => {
    if (selectedDocuments.length === 0) return;

    setIsExporting(true);
    try {
      // Simulate export process
      await new Promise(resolve => setTimeout(resolve, 2000));
      
      // Create download link
      const blob = new Blob(['Exported content'], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.style.display = 'none';
      a.href = url;
      a.download = `export-${Date.now()}.${exportOptions.format}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      setShowExportModal(false);
      setShowSuccess(true);
      setTimeout(() => setShowSuccess(false), 3000);
    } catch (error) {
      console.error('Export failed:', error);
    } finally {
      setIsExporting(false);
    }
  };

  const handleShare = async () => {
    if (selectedDocuments.length === 0) return;

    setIsSharing(true);
    try {
      // Simulate share process
      await new Promise(resolve => setTimeout(resolve, 1500));
      
      const generatedUrl = `https://docshare.example.com/shared/${Math.random().toString(36).substr(2, 9)}`;
      setShareUrl(generatedUrl);
      setShowSuccess(true);
      setTimeout(() => setShowSuccess(false), 3000);
    } catch (error) {
      console.error('Share failed:', error);
    } finally {
      setIsSharing(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setShowSuccess(true);
    setTimeout(() => setShowSuccess(false), 2000);
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getTotalSize = () => {
    return selectedDocuments.reduce((total, docId) => {
      const doc = documents.find(d => d.id === docId);
      return total + (doc?.size || 0);
    }, 0);
  };

  return (
    <div className="p-6 space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-gray-100">Export & Share</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">
            Export documents or share them with others
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <Button
            variant="outline"
            onClick={() => setShowShareModal(true)}
            disabled={selectedDocuments.length === 0}
            icon={Share2}
          >
            Share
          </Button>
          <Button
            onClick={() => setShowExportModal(true)}
            disabled={selectedDocuments.length === 0}
            icon={Download}
          >
            Export
          </Button>
        </div>
      </div>

      {/* Success Message */}
      {showSuccess && (
        <div className="fixed top-4 right-4 z-50 bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded-lg shadow-lg">
          <div className="flex items-center">
            <CheckCircle2 className="w-5 h-5 mr-2" />
            <span>Operation completed successfully!</span>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Document Selection */}
        <div className="lg:col-span-2">
          <Card>
            <CardHeader 
              title="Select Documents" 
              action={
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleSelectAll}
                >
                  {selectedDocuments.length === documents.length ? 'Deselect All' : 'Select All'}
                </Button>
              }
            />
            <div className="space-y-3">
              {documents.length === 0 ? (
                <div className="text-center py-12">
                  <FileText className="w-16 h-16 text-gray-400 mx-auto mb-4" />
                  <h3 className="text-lg font-medium text-gray-900 dark:text-gray-100 mb-2">
                    No documents available
                  </h3>
                  <p className="text-gray-600 dark:text-gray-400">
                    Upload documents to export or share them
                  </p>
                </div>
              ) : (
                documents.map((doc) => (
                  <div
                    key={doc.id}
                    className={`p-4 border rounded-lg cursor-pointer transition-all ${
                      selectedDocuments.includes(doc.id)
                        ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
                        : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                    }`}
                    onClick={() => handleDocumentToggle(doc.id)}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center">
                        <input
                          type="checkbox"
                          checked={selectedDocuments.includes(doc.id)}
                          onChange={() => handleDocumentToggle(doc.id)}
                          className="rounded border-gray-300 text-blue-600 focus:ring-blue-500 mr-3"
                          onClick={(e) => e.stopPropagation()}
                        />
                        <FileText className="w-5 h-5 text-gray-500 mr-3" />
                        <div>
                          <p className="font-medium text-gray-900 dark:text-gray-100">{doc.name}</p>
                          <p className="text-sm text-gray-500 dark:text-gray-400">
                            {formatFileSize(doc.size)} • {new Date(doc.uploadedAt).toLocaleDateString()}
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
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>

        {/* Selection Summary */}
        <div>
          <Card>
            <CardHeader title="Selection Summary" />
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-gray-600 dark:text-gray-400">Selected Documents:</span>
                <span className="font-semibold text-gray-900 dark:text-gray-100">
                  {selectedDocuments.length}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-gray-600 dark:text-gray-400">Total Size:</span>
                <span className="font-semibold text-gray-900 dark:text-gray-100">
                  {formatFileSize(getTotalSize())}
                </span>
              </div>
              
              {selectedDocuments.length > 0 && (
                <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
                  <h4 className="font-medium text-gray-900 dark:text-gray-100 mb-2">Selected Files:</h4>
                  <div className="space-y-2">
                    {selectedDocuments.slice(0, 5).map((docId) => {
                      const doc = documents.find(d => d.id === docId);
                      return doc ? (
                        <div key={docId} className="text-sm text-gray-600 dark:text-gray-400 truncate">
                          • {doc.name}
                        </div>
                      ) : null;
                    })}
                    {selectedDocuments.length > 5 && (
                      <div className="text-sm text-gray-500 dark:text-gray-400">
                        +{selectedDocuments.length - 5} more files
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </Card>

          {shareUrl && (
            <Card className="mt-6">
              <CardHeader title="Share Link" />
              <div className="space-y-3">
                <div className="p-3 bg-gray-50 dark:bg-gray-700 rounded-lg">
                  <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">Generated link:</p>
                  <div className="flex items-center space-x-2">
                    <input
                      type="text"
                      value={shareUrl}
                      readOnly
                      className="flex-1 text-sm bg-transparent border-none focus:outline-none text-gray-900 dark:text-gray-100"
                    />
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => copyToClipboard(shareUrl)}
                      icon={Copy}
                    >
                      Copy
                    </Button>
                  </div>
                </div>
                <div className="flex space-x-2">
                  <Button
                    variant="outline"
                    size="sm"
                    icon={Mail}
                    className="flex-1"
                  >
                    Email
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    icon={Link}
                    className="flex-1"
                  >
                    Copy Link
                  </Button>
                </div>
              </div>
            </Card>
          )}
        </div>
      </div>

      {/* Export Modal */}
      <Modal
        isOpen={showExportModal}
        onClose={() => setShowExportModal(false)}
        title="Export Documents"
        size="lg"
      >
        <div className="space-y-6">
          <div>
            <h3 className="font-medium text-gray-900 dark:text-gray-100 mb-4">Export Options</h3>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Export Format
                </label>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {[
                    { value: 'pdf', label: 'PDF', icon: FileText },
                    { value: 'docx', label: 'DOCX', icon: FileText },
                    { value: 'txt', label: 'TXT', icon: FileText },
                    { value: 'html', label: 'HTML', icon: Globe },
                  ].map((format) => {
                    const Icon = format.icon;
                    return (
                      <div
                        key={format.value}
                        className={`p-3 border rounded-lg cursor-pointer transition-all ${
                          exportOptions.format === format.value
                            ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
                            : 'border-gray-200 dark:border-gray-700 hover:border-gray-300'
                        }`}
                        onClick={() => setExportOptions(prev => ({ ...prev, format: format.value as any }))}
                      >
                        <Icon className="w-5 h-5 mx-auto mb-2 text-gray-600 dark:text-gray-400" />
                        <p className="text-sm font-medium text-center text-gray-900 dark:text-gray-100">
                          {format.label}
                        </p>
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="space-y-3">
                <label className="flex items-center">
                  <input
                    type="checkbox"
                    checked={exportOptions.includeMetadata}
                    onChange={(e) => setExportOptions(prev => ({ ...prev, includeMetadata: e.target.checked }))}
                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">Include metadata</span>
                </label>

                <label className="flex items-center">
                  <input
                    type="checkbox"
                    checked={exportOptions.watermark}
                    onChange={(e) => setExportOptions(prev => ({ ...prev, watermark: e.target.checked }))}
                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">Add watermark</span>
                </label>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Password Protection (Optional)
                </label>
                <input
                  type="password"
                  value={exportOptions.password || ''}
                  onChange={(e) => setExportOptions(prev => ({ ...prev, password: e.target.value }))}
                  placeholder="Enter password to protect exported files"
                  className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
                />
              </div>
            </div>
          </div>

          <div className="flex justify-end space-x-3">
            <Button variant="outline" onClick={() => setShowExportModal(false)}>
              Cancel
            </Button>
            <Button onClick={handleExport} disabled={isExporting}>
              {isExporting ? 'Exporting...' : `Export ${selectedDocuments.length} Document${selectedDocuments.length !== 1 ? 's' : ''}`}
            </Button>
          </div>
        </div>
      </Modal>

      {/* Share Modal */}
      <Modal
        isOpen={showShareModal}
        onClose={() => setShowShareModal(false)}
        title="Share Documents"
        size="lg"
      >
        <div className="space-y-6">
          <div>
            <h3 className="font-medium text-gray-900 dark:text-gray-100 mb-4">Share Options</h3>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Visibility
                </label>
                <div className="space-y-2">
                  {[
                    { value: 'public', label: 'Public', description: 'Anyone with the link can view', icon: Globe },
                    { value: 'private', label: 'Private', description: 'Only invited people can view', icon: Lock },
                    { value: 'password', label: 'Password Protected', description: 'Requires password to access', icon: Lock },
                  ].map((option) => {
                    const Icon = option.icon;
                    return (
                      <label
                        key={option.value}
                        className={`flex items-center p-3 border rounded-lg cursor-pointer transition-all ${
                          shareOptions.visibility === option.value
                            ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
                            : 'border-gray-200 dark:border-gray-700 hover:border-gray-300'
                        }`}
                      >
                        <input
                          type="radio"
                          name="visibility"
                          value={option.value}
                          checked={shareOptions.visibility === option.value}
                          onChange={(e) => setShareOptions(prev => ({ ...prev, visibility: e.target.value as any }))}
                          className="sr-only"
                        />
                        <Icon className="w-5 h-5 text-gray-500 mr-3" />
                        <div>
                          <p className="font-medium text-gray-900 dark:text-gray-100">{option.label}</p>
                          <p className="text-sm text-gray-600 dark:text-gray-400">{option.description}</p>
                        </div>
                      </label>
                    );
                  })}
                </div>
              </div>

              {shareOptions.visibility === 'password' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Password
                  </label>
                  <input
                    type="password"
                    value={shareOptions.password || ''}
                    onChange={(e) => setShareOptions(prev => ({ ...prev, password: e.target.value }))}
                    placeholder="Enter password for access"
                    className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
                  />
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Expiration Date (Optional)
                </label>
                <input
                  type="datetime-local"
                  value={shareOptions.expiresAt || ''}
                  onChange={(e) => setShareOptions(prev => ({ ...prev, expiresAt: e.target.value }))}
                  className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
                />
              </div>

              <div className="space-y-3">
                <label className="flex items-center">
                  <input
                    type="checkbox"
                    checked={shareOptions.allowDownload}
                    onChange={(e) => setShareOptions(prev => ({ ...prev, allowDownload: e.target.checked }))}
                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">Allow downloads</span>
                </label>

                <label className="flex items-center">
                  <input
                    type="checkbox"
                    checked={shareOptions.allowComments}
                    onChange={(e) => setShareOptions(prev => ({ ...prev, allowComments: e.target.checked }))}
                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span className="ml-3 text-sm text-gray-700 dark:text-gray-300">Allow comments</span>
                </label>
              </div>
            </div>
          </div>

          <div className="flex justify-end space-x-3">
            <Button variant="outline" onClick={() => setShowShareModal(false)}>
              Cancel
            </Button>
            <Button onClick={handleShare} disabled={isSharing}>
              {isSharing ? 'Creating Share Link...' : 'Create Share Link'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}