import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Layout } from './components/layout/Layout';
import { Dashboard } from './pages/Dashboard';
import { Upload } from './pages/Upload';
import { RAGInterface } from './pages/RAGInterface';
import { DocumentEditor } from './pages/DocumentEditor';
import { TransformHub } from './pages/TransformHub';
import { JobManagement } from './pages/JobManagement';
import { ExportShare } from './pages/ExportShare';

function App() {
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <Router>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/editor" element={<DocumentEditor />} />
            <Route path="/editor/:id" element={<DocumentEditor />} />
            <Route path="/rag" element={<RAGInterface />} />
            <Route path="/transform" element={<TransformHub />} />
            <Route path="/jobs" element={<JobManagement />} />
            <Route path="/export" element={<ExportShare />} />
            <Route path="/settings" element={<div className="p-6"><h1 className="text-2xl font-bold">Settings</h1><p className="text-gray-600 mt-2">Coming soon...</p></div>} />
          </Routes>
        </Layout>
      </Router>
    </div>
  );
}

export default App;