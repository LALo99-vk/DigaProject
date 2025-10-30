import { Bell, Sun, Moon, User } from 'lucide-react';
import { Button } from '../ui/Button';
import { useTheme } from '../../hooks/useTheme';
import { useLocation } from 'react-router-dom';

export function Header() {
  const { theme, toggleTheme } = useTheme();
  const location = useLocation();

  const getBreadcrumbs = () => {
    const path = location.pathname;
    const segments = path.split('/').filter(Boolean);
    
    const breadcrumbMap: Record<string, string> = {
      '': 'Dashboard',
      'upload': 'Upload Documents',
      'editor': 'Document Editor',
      'rag': 'RAG Query',
      'transform': 'Transform Hub',
      'jobs': 'Job Management',
      'export': 'Export & Share',
      'settings': 'Settings',
    };

    if (segments.length === 0) return 'Dashboard';
    return breadcrumbMap[segments[0]] || 'Unknown Page';
  };

  return (
    <header className="h-16 bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-700 px-6">
      <div className="flex items-center justify-between h-full">
        
        {/* Breadcrumbs */}
        <div className="flex items-center space-x-2 text-sm text-gray-600 dark:text-gray-400">
          <span>{getBreadcrumbs()}</span>
        </div>

        {/* Actions */}
        <div className="flex items-center space-x-3">
          
          {/* Theme toggle */}
          <Button
            variant="ghost"
            size="sm"
            onClick={toggleTheme}
            className="p-2"
          >
            {theme === 'light' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
          </Button>

          {/* Notifications */}
          <Button variant="ghost" size="sm" className="p-2 relative">
            <Bell className="w-5 h-5" />
            <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full"></span>
          </Button>

          {/* Profile */}
          <Button variant="ghost" size="sm" className="p-2">
            <User className="w-5 h-5" />
          </Button>
        </div>
      </div>
    </header>
  );
}