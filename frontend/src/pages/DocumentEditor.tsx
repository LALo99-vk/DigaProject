import { useState, useEffect } from 'react';
import { useLocation, useParams } from 'react-router-dom';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Modal } from '../components/ui/Modal';
import { useDocuments } from '../hooks/useDocuments';
import { Document } from '../types';
import { apiClient } from '../services/apiClient';
import { FileText, LayoutGrid as Layout, Wand2, Save, Eye, EyeOff, Merge } from 'lucide-react';

interface DocumentSection {
  id: string;
  title: string;
  content: string;
  type: 'header' | 'paragraph' | 'list' | 'table';
  order: number;
  generated?: boolean;
}

export function DocumentEditor() {
  const { id } = useParams<{ id: string }>();
  const { documents } = useDocuments();
  const location = useLocation() as any;
  const [document, setDocument] = useState(documents.find(doc => doc.id === id));
  const [originalSections, setOriginalSections] = useState<DocumentSection[]>([]);
  const [editedSections, setEditedSections] = useState<DocumentSection[]>([]);
  const [selectedSections, setSelectedSections] = useState<string[]>([]);
  const [showLayoutExtractor, setShowLayoutExtractor] = useState(false);
  const [showGenerationPanel, setShowGenerationPanel] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [splitView, setSplitView] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [currentLayout, setCurrentLayout] = useState<any | null>(null);

  // Keep local `document` in sync with global documents list
  useEffect(() => {
    const d = documents.find(doc => doc.id === id);
    setDocument(d);
  }, [documents, id]);

  useEffect(() => {
    if (id && document) {
      loadDocumentSections();
    }
  }, [id, document]);

  const loadDocumentSections = async () => {
    const state = (location?.state || {}) as { filename?: string; name?: string; layout?: any };
    const fallbackDoc: Document | null = (!document && id && state?.name)
      ? {
          id,
          name: state.name,
          type: state.name.toLowerCase().endsWith('.pdf') ? 'pdf' : 'docx',
          size: 0,
          uploadedAt: new Date().toISOString(),
          status: 'ready',
          url: state.filename,
        }
      : null;
    const currentDoc = document || fallbackDoc;
    if (!currentDoc) return;
    const filenameFromState: string | undefined = location?.state?.filename;
    const layoutFromState: any | undefined = location?.state?.layout;
    const effectiveFilename = currentDoc.url || filenameFromState;

    // If we already have a layout passed from upload, use it immediately
    if (layoutFromState) {
      setCurrentLayout(layoutFromState);
      mapLayoutToSections(layoutFromState);
      setStatusMsg(null);
      return;
    }
    if (effectiveFilename) {
      setIsLoading(true);
      try {
        const res = await apiClient.extractLayoutByFilename(effectiveFilename);
        const layout = res.data;
        setCurrentLayout(layout);
        mapLayoutToSections(layout);
      } catch (e: any) {
        console.error('Failed to extract layout from uploaded file:', e);
        setErrorMsg(e?.message || 'Failed to extract layout');
      } finally {
        setIsLoading(false);
      }
      return;
    }
  };

  const mapLayoutToSections = (layout: any) => {
    const sectionsArray: any[] = Array.isArray(layout?.sections) ? layout.sections : [];
    const blocks: any[] = Array.isArray(layout?.blocks) ? layout.blocks : [];
    setStatusMsg(`Loaded ${sectionsArray.length || blocks.length} blocks`);
    if (!sectionsArray.length && !blocks.length) {
      setErrorMsg('No content blocks were extracted from this document.');
    }
    const toText = (block: any): string => {
      if (!block) return '';
      if (Array.isArray(block.runs)) {
        return block.runs.map((r: any) => r?.text || '').join('');
      }
      if (block.type === 'table' && Array.isArray(block.rows)) {
        return block.rows
          .map((row: any) => (row.cells || []).map((c: any) => (c.runs || []).map((r: any) => r?.text || '').join('')).join(' | '))
          .join('\n');
      }
      return '';
    };
    let mapped: DocumentSection[] = [];

    // Prefer explicit layout.sections if present (may include AI-generated text)
    if (sectionsArray.length) {
      mapped = sectionsArray.map((s: any, idx: number) => ({
        id: `${s.index ?? idx}`,
        title: s.title || `Section ${idx + 1}`,
        content: (typeof s.generated === 'string' && s.generated)
          || (typeof s.text === 'string' && s.text)
          || '',
        type: 'paragraph',
        order: s.index ?? idx,
        generated: Boolean(s.generated),
      }));
    } else {
      // Fallback to blocks mapping
      mapped = blocks
        .filter((b) => ['heading', 'paragraph', 'list_item'].includes(b.type))
        .map((b, idx) => ({
          id: `${idx}`,
          title: b.type === 'heading' ? toText(b) : '',
          content: b.type !== 'heading' ? toText(b) : '',
          type: b.type === 'heading' ? 'header' : (b.type === 'list_item' ? 'list' : 'paragraph'),
          order: idx,
          generated: false,
        }));
    }
    if (mapped.length === 0 && blocks.length > 0) {
      const allText = blocks.map(toText).filter(Boolean).join('\n\n');
      if (allText) {
        mapped = [{ id: '0', title: 'Document', content: allText, type: 'paragraph', order: 0 }];
      }
    }
    setOriginalSections(mapped);
    setEditedSections(mapped);
  };

  const getEffectiveDoc = (): Document | null => {
    const state = (location?.state || {}) as { filename?: string; name?: string };
    if (document) return document as Document;
    if (id && state?.name) {
      return {
        id,
        name: state.name,
        type: state.name.toLowerCase().endsWith('.pdf') ? 'pdf' : 'docx',
        size: 0,
        uploadedAt: new Date().toISOString(),
        status: 'ready',
        url: state.filename,
      } as Document;
    }
    return null;
  };

  const handleExtractLayout = async () => {
    const effDoc = getEffectiveDoc();
    if (!effDoc) return;
    const filename = effDoc.url || (location?.state as any)?.filename;
    if (!filename) return;

    setIsLoading(true);
    try {
      const response = await apiClient.extractLayoutByFilename(filename);
      if (response.success) {
        setCurrentLayout(response.data);
        mapLayoutToSections(response.data);
        setShowLayoutExtractor(false);
      }
    } catch (error) {
      console.error('Failed to extract layout:', error);
      setErrorMsg('Failed to extract layout');
    } finally {
      setIsLoading(false);
    }
  };

  const handleGenerateSections = async (_sectionTypes: string[]) => {
    if (!currentLayout) return;

    setIsLoading(true);
    try {
      const genRes = await apiClient.generateFromLayout(currentLayout, { use_docs: true, use_web: false });
      const sectionsForMerge = (genRes.data.sections || []).map((s: any) => ({
        index: s.index,
        title: s.title,
        generated: s.generated,
      }));
      const mergedRes = await apiClient.mergeSectionsIntoLayout(currentLayout, sectionsForMerge);
      setCurrentLayout(mergedRes.data);
      // Apply to edited sections only
      const genByIdx: Record<number, any> = {};
      (genRes.data.sections || []).forEach((s: any) => { genByIdx[s.index] = s; });
      setEditedSections(prev => prev.map((sec) => {
        const g = genByIdx[sec.order];
        if (!g) return sec;
        const content = typeof g.generated === 'string' ? g.generated : (g.text || sec.content);
        return { ...sec, content, generated: true };
      }));
      setShowGenerationPanel(false);
    } catch (error) {
      console.error('Failed to generate sections:', error);
      setErrorMsg('Failed to generate content');
    } finally {
      setIsLoading(false);
    }
  };

  const handleGenerateOne = async (index: number) => {
    if (!currentLayout) return;
    setIsLoading(true);
    try {
      const res = await apiClient.generateLayoutSections(currentLayout, [index]);
      const s = (res.data.sections || [])[0];
      if (s) {
        const content = typeof s.generated === 'string' ? s.generated : (s.text || '');
        setEditedSections(prev => prev.map((sec) => sec.order === index ? { ...sec, content, generated: true } : sec));
        setStatusMsg(`Generated section ${index + 1}`);
      }
    } catch (e) {
      console.error('Failed to generate section', e);
      setErrorMsg('Failed to generate section');
    } finally {
      setIsLoading(false);
    }
  };

  const handleMergeSections = async () => {
    if (!currentLayout || selectedSections.length === 0) return;
    // In this simplified UI, merging is handled by generation flow; keep button as no-op or future enhancement
    setSelectedSections([]);
  };

  const handleSectionToggle = (sectionId: string) => {
    setSelectedSections(prev =>
      prev.includes(sectionId)
        ? prev.filter(id => id !== sectionId)
        : [...prev, sectionId]
    );
  };

  const handleSectionEdit = (sectionId: string, newContent: string) => {
    setEditedSections(prev => prev.map(section => section.id === sectionId ? { ...section, content: newContent } : section));
  };

  const handleRebuildDocument = async () => {
    const state = (location?.state || {}) as { filename?: string; name?: string };
    const fallbackDoc: Document | null = (!document && id && state?.name)
      ? {
          id,
          name: state.name,
          type: state.name.toLowerCase().endsWith('.pdf') ? 'pdf' : 'docx',
          size: 0,
          uploadedAt: new Date().toISOString(),
          status: 'ready',
          url: state.filename,
        }
      : null;
    const currentDoc = document || fallbackDoc;
    if (!currentDoc || !currentLayout) return;

    setIsLoading(true);
    try {
      const blob = await apiClient.rebuildLayoutDownload(currentLayout);
      const url = URL.createObjectURL(blob);
      const link = window.document.createElement('a');
      link.href = url;
      link.download = `${currentDoc.name.replace(/\.[^.]+$/, '')}-rebuilt.docx`;
      window.document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (error) {
      console.error('Failed to rebuild document:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const state = (location?.state || {}) as { filename?: string; name?: string };
  const hasFallback = Boolean(state?.name);
  const currentDocForRender: Document | null = document || (hasFallback && id && state?.name ? {
    id,
    name: state.name,
    type: state.name.toLowerCase().endsWith('.pdf') ? 'pdf' : 'docx',
    size: 0,
    uploadedAt: new Date().toISOString(),
    status: 'ready',
    url: state.filename,
  } as Document : null);
  if (!currentDocForRender) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <FileText className="w-16 h-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 dark:text-gray-100 mb-2">
            Document not found
          </h3>
          <p className="text-gray-600 dark:text-gray-400">
            The document you're looking for doesn't exist or has been removed.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="p-6 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">{currentDocForRender?.name || 'Document'}</h1>
            <p className="text-gray-600 dark:text-gray-400 mt-1">
              Document Editor • {editedSections.length} sections
            </p>
          </div>
          <div className="flex items-center space-x-3">
            {statusMsg && (
              <span className="text-xs text-gray-500 dark:text-gray-400 mr-3">{statusMsg}</span>
            )}
            <Button
              variant="outline"
              size="sm"
              onClick={() => setSplitView(!splitView)}
              icon={splitView ? EyeOff : Eye}
            >
              {splitView ? 'Single View' : 'Split View'}
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowLayoutExtractor(true)}
              icon={Layout}
            >
              Extract Layout
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowGenerationPanel(true)}
              icon={Wand2}
            >
              Generate
            </Button>
            <Button
              onClick={handleRebuildDocument}
              disabled={isLoading}
              icon={Save}
            >
              Save Changes
            </Button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Section List */}
        <div className="w-80 bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700 flex flex-col min-h-0">
          <div className="p-4 border-b border-gray-200 dark:border-gray-700">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-gray-900 dark:text-gray-100">Document Sections</h3>
              {selectedSections.length > 1 && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleMergeSections}
                  icon={Merge}
                >
                  Merge
                </Button>
              )}
            </div>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              Select sections to edit or merge
            </p>
          </div>

          <div className="flex-1 overflow-y-auto p-4">
            {editedSections.length === 0 ? (
              <div className="text-center py-8">
                <Layout className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-500 dark:text-gray-400">No sections available</p>
                <p className="text-sm text-gray-400 dark:text-gray-500 mt-1">
                  Extract layout to get started
                </p>
                {errorMsg && (
                  <p className="text-sm text-red-600 dark:text-red-400 mt-2">{errorMsg}</p>
                )}
              </div>
            ) : (
              <div className="space-y-2">
                {editedSections.map((section, index) => (
                  <div
                    key={section.id}
                    className={`p-3 rounded-lg border cursor-pointer transition-all ${
                      selectedSections.includes(section.id)
                        ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
                        : 'border-gray-200 dark:border-gray-700 hover:border-gray-300'
                    }`}
                    onClick={() => handleSectionToggle(section.id)}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-gray-900 dark:text-gray-100">
                          {section.title || `Section ${index + 1}`}
                        </p>
                        <p className="text-xs text-gray-500 dark:text-gray-400 capitalize">
                          {section.type} {section.generated && '• Generated'}
                        </p>
                      </div>
                      <div className="text-xs text-gray-400">
                        {section.content.length > 100 
                          ? `${section.content.substring(0, 100)}...`
                          : section.content
                        }
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Editor */}
        <div className="flex-1 flex min-h-0">
          {splitView ? (
            <>
              {/* Original View */}
              <div className="flex-1 p-6 bg-gray-50 dark:bg-gray-900 overflow-y-auto min-h-0">
                <Card className="h-full">
                  <div className="p-6">
                    <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-4">Original Document</h3>
              <div className="space-y-4">
                {originalSections.map((section, idx) => (
                  <div key={section.id} className="border border-gray-200 dark:border-gray-700 rounded-lg p-4">
                    <div className="flex items-center justify-between mb-2">
                      <h4 className="font-medium text-gray-900 dark:text-gray-100">
                        {section.title || `Section ${idx + 1}`}
                      </h4>
                      <Button size="sm" variant="outline" onClick={() => handleGenerateOne(section.order)}>Generate this section</Button>
                    </div>
                    <div className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">
                      {section.content}
                    </div>
                  </div>
                ))}
              </div>
                  </div>
                </Card>
              </div>

              {/* Edited View */}
              <div className="flex-1 p-6 bg-gray-50 dark:bg-gray-900 overflow-y-auto min-h-0">
                <Card className="h-full">
                  <div className="p-6">
                    <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-4">Edited Document</h3>
                    <div className="space-y-4">
                      {editedSections.map((section) => (
                        <div key={section.id} className="border border-gray-200 dark:border-gray-700 rounded-lg p-4">
                          <div className="flex items-center justify-between mb-2">
                            <h4 className="font-medium text-gray-900 dark:text-gray-100">
                              {section.title || 'Untitled Section'}
                            </h4>
                            <span className={`text-xs px-2 py-1 rounded-full ${
                              section.generated 
                                ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300'
                                : 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300'
                            }`}>
                              {section.generated ? 'Generated' : 'Original'}
                            </span>
                          </div>
                          <textarea
                            value={section.content}
                            onChange={(e) => handleSectionEdit(section.id, e.target.value)}
                            className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
                            rows={4}
                          />
                        </div>
                      ))}
                    </div>
                  </div>
                </Card>
              </div>
            </>
          ) : (
            <div className="flex-1 p-6 bg-gray-50 dark:bg-gray-900 overflow-y-auto min-h-0">
              <Card className="h-full">
                <div className="p-6">
                  <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-4">Document Editor</h3>
                  <div className="space-y-4">
                    {editedSections.map((section) => (
                      <div key={section.id} className="border border-gray-200 dark:border-gray-700 rounded-lg p-4">
                        <div className="flex items-center justify-between mb-2">
                          <input
                            type="text"
                            value={section.title || ''}
                            onChange={(e) => handleSectionEdit(section.id, e.target.value)}
                            placeholder="Section title..."
                            className="font-medium text-gray-900 dark:text-gray-100 bg-transparent border-none focus:outline-none"
                          />
                          <span className={`text-xs px-2 py-1 rounded-full ${
                            section.generated 
                              ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300'
                              : 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300'
                          }`}>
                            {section.type}
                          </span>
                        </div>
                        <textarea
                          value={section.content}
                          onChange={(e) => handleSectionEdit(section.id, e.target.value)}
                          className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
                          rows={6}
                        />
                      </div>
                    ))}
                  </div>
                </div>
              </Card>
            </div>
          )}
        </div>
      </div>

      {/* Layout Extractor Modal */}
      <Modal
        isOpen={showLayoutExtractor}
        onClose={() => setShowLayoutExtractor(false)}
        title="Extract Document Layout"
        size="md"
      >
        <div className="space-y-4">
          <p className="text-gray-600 dark:text-gray-400">
            Extract the structural layout of your document to enable section-by-section editing and generation.
          </p>
          <div className="bg-blue-50 dark:bg-blue-900/20 p-4 rounded-lg">
            <h4 className="font-medium text-blue-900 dark:text-blue-100 mb-2">What will be extracted:</h4>
            <ul className="text-sm text-blue-800 dark:text-blue-200 space-y-1">
              <li>• Document structure and hierarchy</li>
              <li>• Text sections and paragraphs</li>
              <li>• Headers and formatting</li>
              <li>• Tables and lists</li>
            </ul>
          </div>
          <div className="flex justify-end space-x-3">
            <Button variant="outline" onClick={() => setShowLayoutExtractor(false)}>
              Cancel
            </Button>
            <Button onClick={handleExtractLayout} disabled={isLoading}>
              {isLoading ? 'Extracting...' : 'Extract Layout'}
            </Button>
          </div>
        </div>
      </Modal>

      {/* Generation Panel Modal */}
      <Modal
        isOpen={showGenerationPanel}
        onClose={() => setShowGenerationPanel(false)}
        title="Generate New Sections"
        size="lg"
      >
        <GenerationPanel
          onGenerate={handleGenerateSections}
          onClose={() => setShowGenerationPanel(false)}
          isLoading={isLoading}
        />
      </Modal>
    </div>
  );
}

interface GenerationPanelProps {
  onGenerate: (sectionTypes: string[]) => void;
  onClose: () => void;
  isLoading: boolean;
}

function GenerationPanel({ onGenerate, onClose, isLoading }: GenerationPanelProps) {
  const [selectedTypes, setSelectedTypes] = useState<string[]>([]);
  const [customPrompt, setCustomPrompt] = useState('');

  const sectionTypes = [
    { id: 'summary', label: 'Executive Summary', description: 'Generate a comprehensive summary' },
    { id: 'introduction', label: 'Introduction', description: 'Create an engaging introduction' },
    { id: 'conclusion', label: 'Conclusion', description: 'Generate a strong conclusion' },
    { id: 'analysis', label: 'Analysis', description: 'Add analytical insights' },
    { id: 'recommendations', label: 'Recommendations', description: 'Provide actionable recommendations' },
    { id: 'custom', label: 'Custom Section', description: 'Generate based on custom prompt' },
  ];

  const handleTypeToggle = (typeId: string) => {
    setSelectedTypes(prev =>
      prev.includes(typeId)
        ? prev.filter(id => id !== typeId)
        : [...prev, typeId]
    );
  };

  const handleGenerate = () => {
    const types = selectedTypes.includes('custom') && customPrompt
      ? [...selectedTypes.filter(t => t !== 'custom'), customPrompt]
      : selectedTypes;
    
    onGenerate(types);
  };

  return (
    <div className="space-y-6">
      <div>
        <h3 className="font-medium text-gray-900 dark:text-gray-100 mb-4">Select section types to generate:</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {sectionTypes.map((type) => (
            <div
              key={type.id}
              className={`p-4 rounded-lg border cursor-pointer transition-all ${
                selectedTypes.includes(type.id)
                  ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
                  : 'border-gray-200 dark:border-gray-700 hover:border-gray-300'
              }`}
              onClick={() => handleTypeToggle(type.id)}
            >
              <h4 className="font-medium text-gray-900 dark:text-gray-100">{type.label}</h4>
              <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">{type.description}</p>
            </div>
          ))}
        </div>
      </div>

      {selectedTypes.includes('custom') && (
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Custom Prompt
          </label>
          <textarea
            value={customPrompt}
            onChange={(e) => setCustomPrompt(e.target.value)}
            placeholder="Describe what you want to generate..."
            className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
            rows={3}
          />
        </div>
      )}

      <div className="flex justify-end space-x-3">
        <Button variant="outline" onClick={onClose}>
          Cancel
        </Button>
        <Button
          onClick={handleGenerate}
          disabled={selectedTypes.length === 0 || isLoading}
        >
          {isLoading ? 'Generating...' : `Generate ${selectedTypes.length} Section${selectedTypes.length !== 1 ? 's' : ''}`}
        </Button>
      </div>
    </div>
  );
}