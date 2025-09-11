import { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { 
  BarChart3, 
  Plus, 
  Calendar,
  Users,
  X
} from 'lucide-react';
import api from '../services/api';
import DashboardGrid from './DashboardGrid';
import { useLanguage } from '../contexts/LanguageContext';
import { useTheme } from '../contexts/ThemeContext';

interface Dashboard {
  id: number;
  name: string;
  collection_id: number;
  owner_user_id: string;
  created_at: string;
}

const ModernDashboard = () => {
  const [dashboards, setDashboards] = useState<Dashboard[]>([]);
  const [selectedDashboard, setSelectedDashboard] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newDashboardName, setNewDashboardName] = useState('');
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();

  const fetchDashboards = async () => {
    try {
      // Get user's personal collection
      const collectionResponse = await api.post('/collections/ensure-personal');
      const collectionId = collectionResponse.data.collection_id;
      
      // Get dashboards in personal collection
      const dashboardsResponse = await api.get(`/dashboards?collection_id=${collectionId}`);
      setDashboards(dashboardsResponse.data);
      
      // Select first dashboard by default if available
      if (dashboardsResponse.data.length > 0 && !selectedDashboard) {
        setSelectedDashboard(dashboardsResponse.data[0]);
      }
    } catch (error) {
      console.error('Failed to fetch dashboards:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboards();
  }, []);

  const handleCreateDashboard = async () => {
    if (!newDashboardName.trim()) return;

    try {
      const collectionResponse = await api.post('/collections/ensure-personal');
      const collectionId = collectionResponse.data.collection_id;
      
      const response = await api.post('/dashboards', {
        name: newDashboardName,
        collection_id: collectionId
      });

      const newDashboard = response.data;
      setDashboards(prev => [newDashboard, ...prev]);
      setSelectedDashboard(newDashboard);
      setNewDashboardName('');
      setShowCreateForm(false);
    } catch (error) {
      console.error('Failed to create dashboard:', error);
      alert(t('dashboard.errorCreating'));
    }
  };

  if (loading) {
    return (
      <div className={`flex-1 flex items-center justify-center ${
        resolvedTheme === 'cosmic'
          ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20'
          : resolvedTheme === 'dark'
          ? 'bg-gradient-to-br from-gray-900 to-gray-800'
          : 'bg-gray-50'
      }`}>
        <div className="text-center">
          <div className={`animate-spin w-12 h-12 border-4 border-t-transparent rounded-full mx-auto mb-4 ${
            resolvedTheme === 'cosmic'
              ? 'border-purple-500'
              : resolvedTheme === 'dark'
              ? 'border-gray-400'
              : 'border-purple-500'
          }`}></div>
          <p className={`${
            resolvedTheme === 'cosmic'
              ? 'text-cyan-300'
              : resolvedTheme === 'dark'
              ? 'text-gray-300'
              : 'text-gray-600'
          }`}>{t('dashboard.loadingData')}</p>
        </div>
      </div>
    );
  }

  if (dashboards.length === 0 && !showCreateForm) {
    return (
      <div className={`flex-1 flex flex-col items-center justify-center p-8 ${
        resolvedTheme === 'cosmic'
          ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20'
          : resolvedTheme === 'dark'
          ? 'bg-gradient-to-br from-gray-900 to-gray-800'
          : 'bg-gray-50'
      }`}>
        <div className="text-center max-w-md">
          <div className={`w-24 h-24 rounded-full flex items-center justify-center mx-auto mb-6 ${
            resolvedTheme === 'cosmic'
              ? 'bg-gradient-to-br from-purple-500/20 to-cyan-500/20 cosmic-glow'
              : resolvedTheme === 'dark'
              ? 'bg-gradient-to-br from-gray-700 to-gray-600'
              : 'bg-purple-100'
          }`}>
            <BarChart3 className={`w-12 h-12 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-400'
                : resolvedTheme === 'dark'
                ? 'text-gray-300'
                : 'text-purple-600'
            }`} />
          </div>
          <h2 className={`text-2xl font-bold mb-4 ${
            resolvedTheme === 'cosmic'
              ? 'text-cyan-100 cosmic-text-glow'
              : resolvedTheme === 'dark'
              ? 'text-gray-100'
              : 'text-gray-900'
          }`}>{t('dashboard.noDashboards')}</h2>
          <p className={`mb-8 ${
            resolvedTheme === 'cosmic'
              ? 'text-cyan-300'
              : resolvedTheme === 'dark'
              ? 'text-gray-300'
              : 'text-gray-600'
          }`}>
            {t('dashboard.createFirstMessage')}
          </p>
          <Button
            onClick={() => setShowCreateForm(true)}
            className={`${
              resolvedTheme === 'cosmic'
                ? 'bg-gradient-to-r from-purple-600 to-violet-600 hover:from-purple-700 hover:to-violet-700 cosmic-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gradient-to-r from-gray-600 to-gray-500 hover:from-gray-700 hover:to-gray-600'
                : 'bg-purple-600 hover:bg-purple-700'
            }`}
          >
            <Plus className="w-5 h-5 mr-2" />
            {t('dashboard.createNew')}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <>
      <style>
        {resolvedTheme !== 'cosmic' && `
          .modern-dashboard-sidebar-dark {
            background-color: #1f2937 !important;
            border-color: #374151 !important;
            color: #f3f4f6 !important;
          }
          .modern-dashboard-sidebar-dark * {
            color: #f3f4f6 !important;
          }
          .modern-dashboard-main-dark {
            background-color: #111827 !important;
            color: #f3f4f6 !important;
          }
          .modern-dashboard-main-dark * {
            color: #f3f4f6 !important;
          }
        `}
      </style>
      <div className="flex h-full">
        {/* Sidebar with Dashboard List */}
        <div className={`w-80 flex flex-col ${
          resolvedTheme === 'cosmic'
            ? 'bg-black/30 border-r border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gray-900 border-r border-gray-700 modern-dashboard-sidebar-dark'
            : 'bg-white border-r border-gray-200'
        }`}>
          {/* Header */}
          <div className={`p-6 border-b ${
            resolvedTheme === 'cosmic'
              ? 'border-cyan-500/30'
              : resolvedTheme === 'dark'
              ? 'border-gray-700'
              : 'border-gray-200'
          }`}>
            <div className="flex items-center justify-between">
              <h2 className={`text-xl font-semibold ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-100 cosmic-text-glow'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-100'
                  : 'text-gray-900'
              }`}>{t('dashboard.savedDashboards')}</h2>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowCreateForm(true)}
                title="Create dashboard"
                className={`${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-400 hover:bg-cyan-900/30 hover:text-cyan-300 cosmic-glow'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-400 hover:bg-gray-800 hover:text-gray-300'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                <Plus className="h-4 w-4" />
              </Button>
            </div>
          </div>

        {/* Create Form */}
        {showCreateForm && (
          <div className={`p-4 border-b ${
            resolvedTheme === 'cosmic'
              ? 'bg-cyan-900/30 border-cyan-500/30'
              : resolvedTheme === 'dark'
              ? 'bg-gray-800 border-gray-700'
              : 'bg-purple-50 border-purple-200'
          }`}>
            <div className="space-y-3">
              <Input
                type="text"
                value={newDashboardName}
                onChange={(e) => setNewDashboardName(e.target.value)}
                placeholder={t('dashboard.namePlaceholder')}
                className={`w-full ${
                  resolvedTheme === 'cosmic'
                    ? 'bg-black/30 border-cyan-500/30 text-cyan-100 placeholder-cyan-400 focus:border-cyan-400'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-700 border-gray-600 text-gray-100 placeholder-gray-400 focus:border-gray-500'
                    : ''
                }`}
                autoFocus
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    handleCreateDashboard();
                  }
                }}
              />
              <div className="flex space-x-2">
                <Button
                  onClick={handleCreateDashboard}
                  disabled={!newDashboardName.trim()}
                  className={`flex-1 ${
                    resolvedTheme === 'cosmic'
                      ? 'bg-gradient-to-r from-purple-600 to-violet-600 hover:from-purple-700 hover:to-violet-700 cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'bg-gradient-to-r from-gray-600 to-gray-500 hover:from-gray-700 hover:to-gray-600'
                      : 'bg-purple-600 hover:bg-purple-700'
                  }`}
                  size="sm"
                >
                  {t('common.create')}
                </Button>
                <Button
                  onClick={() => {
                    setShowCreateForm(false);
                    setNewDashboardName('');
                  }}
                  variant="outline"
                  className={`flex-1 ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-300 border-cyan-500/30 hover:bg-cyan-900/30'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-300 border-gray-600 hover:bg-gray-800'
                      : ''
                  }`}
                  size="sm"
                >
                  {t('common.cancel')}
                </Button>
              </div>
            </div>
          </div>
        )}

        {/* Dashboard List */}
        <div className="flex-1 overflow-y-auto p-4 space-y-2">
          {dashboards.map((dashboard) => (
            <Card 
              key={dashboard.id}
              className={`cursor-pointer transition-all hover:shadow-md ${
                selectedDashboard?.id === dashboard.id 
                  ? resolvedTheme === 'cosmic'
                    ? 'ring-2 ring-cyan-500 bg-cyan-900/30 cosmic-glow'
                    : resolvedTheme === 'dark'
                    ? 'ring-2 ring-gray-500 bg-gray-800'
                    : 'ring-2 ring-purple-500 bg-purple-50'
                  : resolvedTheme === 'cosmic'
                  ? 'bg-black/20 hover:bg-cyan-900/20 border-cyan-500/30'
                  : resolvedTheme === 'dark'
                  ? 'bg-gray-800/50 hover:bg-gray-700/50 border-gray-600'
                  : 'bg-white hover:bg-gray-50'
              }`}
              onClick={() => {
                console.log('Switching to dashboard:', dashboard.name, dashboard.id);
                setSelectedDashboard(dashboard);
              }}
            >
              <CardHeader className="pb-3">
                <div className="flex items-start space-x-3">
                  <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${
                    resolvedTheme === 'cosmic'
                      ? 'bg-gradient-to-br from-purple-500 to-violet-600 cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'bg-gradient-to-br from-gray-600 to-gray-500'
                      : 'bg-gradient-to-br from-purple-400 to-purple-600'
                  }`}>
                    <BarChart3 className="w-4 h-4 text-white" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <CardTitle className={`text-base truncate ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-100'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-100'
                        : 'text-gray-900'
                    }`}>{dashboard.name}</CardTitle>
                    <CardDescription className={`text-xs flex items-center mt-1 ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-300'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-400'
                        : 'text-gray-500'
                    }`}>
                      <Calendar className="w-3 h-3 mr-1" />
                      {new Date(dashboard.created_at).toLocaleDateString()}
                    </CardDescription>
                  </div>
                </div>
              </CardHeader>
            </Card>
          ))}
        </div>

        {/* Footer */}
        <div className={`p-4 border-t ${
          resolvedTheme === 'cosmic'
            ? 'border-cyan-500/30 bg-black/20'
            : resolvedTheme === 'dark'
            ? 'border-gray-700 bg-gray-800'
            : 'border-gray-200 bg-gray-50'
        }`}>
          <div className={`flex items-center space-x-2 text-sm ${
            resolvedTheme === 'cosmic'
              ? 'text-cyan-300'
              : resolvedTheme === 'dark'
              ? 'text-gray-400'
              : 'text-gray-600'
          }`}>
            <Users className="w-4 h-4" />
            <span>{dashboards.length} dashboard{dashboards.length !== 1 ? 's' : ''}</span>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className={`flex-1 ${
        resolvedTheme === 'cosmic'
          ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20'
          : resolvedTheme === 'dark'
          ? 'bg-gradient-to-br from-gray-900 to-gray-800 modern-dashboard-main-dark'
          : 'bg-gray-50'
      }`}>
        {selectedDashboard ? (
          <DashboardGrid
            key={selectedDashboard.id}
            dashboardId={selectedDashboard.id}
            dashboardName={selectedDashboard.name}
          />
        ) : (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <BarChart3 className={`w-16 h-16 mx-auto mb-4 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-400'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-400'
                  : 'text-gray-400'
              }`} />
              <p className={`${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-300'
                  : 'text-gray-600'
              }`}>Select a dashboard to view</p>
            </div>
          </div>
        )}
      </div>
      </div>
    </>
  );
};

export default ModernDashboard;