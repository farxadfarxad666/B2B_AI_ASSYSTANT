import React, { useState, useEffect } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import {
  XMarkIcon,
  PlusCircleIcon,
  FolderOpenIcon,
  CheckCircleIcon,
  ChartBarIcon,
  DocumentPlusIcon
} from '@heroicons/react/24/outline';
import { dashboardService } from '../services/dashboard';

interface SaveToDashboardModalProps {
  isOpen: boolean;
  onClose: () => void;
  insightsData: any;
  queryId?: string;
  chartType?: string;
}

interface Dashboard {
  id: string;
  name: string;
  description?: string;
  tiles_count?: number;
  created_at?: string;
}

const SaveToDashboardModal: React.FC<SaveToDashboardModalProps> = ({
  isOpen,
  onClose,
  insightsData,
  queryId,
  chartType = 'insights'
}) => {
  const { t } = useLanguage();
  const [dashboards, setDashboards] = useState<Dashboard[]>([]);
  const [selectedDashboard, setSelectedDashboard] = useState<string | null>(null);
  const [isCreatingNew, setIsCreatingNew] = useState(false);
  const [newDashboardName, setNewDashboardName] = useState('');
  const [newDashboardDescription, setNewDashboardDescription] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [savedSuccessfully, setSavedSuccessfully] = useState(false);

  useEffect(() => {
    if (isOpen) {
      loadDashboards();
    }
  }, [isOpen]);

  const loadDashboards = async () => {
    setIsLoading(true);
    try {
      console.log('Loading dashboards...');
      const response = await dashboardService.getDashboards();
      console.log('Dashboards loaded:', response);
      setDashboards(response.data || []);
    } catch (error: any) {
      console.error('Failed to load dashboards:', error);
      // Show user-friendly error message
      if (error.response?.status === 404) {
        console.log('No dashboards found, user can create new ones');
      } else if (error.response?.data?.detail) {
        console.error('Server error:', error.response.data.detail);
      }
      // Still allow user to create new dashboards even if loading fails
      setDashboards([]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSave = async () => {
    if (!selectedDashboard && !isCreatingNew) {
      alert(t('saveToDashboard.pleaseSelectDashboard') || 'Please select a dashboard or create a new one');
      return;
    }

    // Check if we have insights data
    if (!insightsData) {
      console.error('No insights data available to save');
      alert('No data available to save. Please generate insights first.');
      return;
    }

    setIsSaving(true);
    console.log('Saving to dashboard with data:', insightsData);
    
    try {
      let dashboardId = selectedDashboard;

      // Create new dashboard if needed
      if (isCreatingNew) {
        console.log('Creating new dashboard:', newDashboardName);
        const newDashboard = await dashboardService.createDashboard({
          name: newDashboardName || 'New Dashboard',
          description: newDashboardDescription || 'AI-generated insights dashboard',
          is_public: false
        });
        dashboardId = newDashboard.id;
        console.log('New dashboard created with ID:', dashboardId);
      }

      // Transform insights to dynamic format if needed
      // Make sure we capture ALL the data from the AI Assistant
      const dynamicInsights = {
        metadata: {
          id: queryId || `insights-${Date.now()}`,
          title: getTileTitle(),
          generated_at: new Date().toISOString(),
          query_id: queryId,
          source: {
            type: 'database' as const,
            connection_id: insightsData.connectionId || insightsData.data?.connectionId
          }
        },
        data: {
          columns: insightsData.columns || insightsData.data?.columns || [],
          rows: insightsData.rows || insightsData.data?.rows || [],
          totalRecords: insightsData.totalRecords || insightsData.data?.totalRecords || 0,
          sampleData: insightsData.sampleData || insightsData.data?.sampleData || [],
          connectionId: insightsData.connectionId || insightsData.data?.connectionId
        },
        analysis: {
          distributions: insightsData.distributions || insightsData.analysis?.distributions || insightsData.data?.distributions || {},
          statistics: insightsData.statistics || insightsData.analysis?.statistics || insightsData.data?.statistics || {},
          keyMetrics: insightsData.keyMetrics || insightsData.key_metrics || insightsData.analysis?.keyMetrics || insightsData.data?.keyMetrics || [],
          insights: insightsData.insights || insightsData.analysis?.insights || insightsData.data?.insights || [],
          ...(insightsData.analysis || {}) // Include any other analysis fields
        },
        visualizations: insightsData.visualizations || insightsData.data?.visualizations || {
          recommended: [],
          saved: [],
          primary: insightsData.visualization?.primary || insightsData.data?.visualization?.primary || insightsData.visualizationData?.primary
        },
        recommendations: insightsData.recommendations || insightsData.data?.recommendations || [],
        // Include visualization data if present - ensure it's in the correct format
        visualization: insightsData.visualization || 
                      insightsData.data?.visualization || 
                      insightsData.visualizationData ||
                      (insightsData.visualizationData && Array.isArray(insightsData.visualizationData) ? insightsData.visualizationData[0] : null),
        // Preserve the original structure as well
        originalData: insightsData,
        // Include cached data if present
        cachedData: insightsData.cachedData
      };
      
      console.log('Saving insights data:', {
        hasVisualization: !!dynamicInsights.visualization,
        hasDistributions: Object.keys(dynamicInsights.analysis.distributions).length > 0,
        hasMetrics: dynamicInsights.analysis.keyMetrics.length > 0,
        fullData: dynamicInsights
      });

      // Add insights tile to dashboard
      if (!dashboardId) {
        throw new Error('Dashboard ID is required');
      }

      const tileData = {
        dashboard_id: dashboardId,
        title: getTileTitle(),
        type: 'dynamic_insights',
        position_x: 0,
        position_y: 0,
        width: 6,
        height: 4,
        config: {
          query_id: queryId,
          chart_type: chartType,
          data_source: 'insights',
          insights_data: dynamicInsights
        }
      };

      await dashboardService.addTile(dashboardId, tileData);

      setSavedSuccessfully(true);
      setTimeout(() => {
        onClose();
        // Redirect to the main dashboard page
        window.location.href = '/dashboard';
      }, 1500);

    } catch (error: any) {
      console.error('Failed to save to dashboard:', error);
      
      // Show more detailed error message
      let errorMessage = t('saveToDashboard.failedToSave') || 'Failed to save to dashboard';
      
      if (error.response?.data?.detail) {
        errorMessage += ': ' + error.response.data.detail;
      } else if (error.message) {
        errorMessage += ': ' + error.message;
      }
      
      alert(errorMessage);
    } finally {
      setIsSaving(false);
    }
  };

  const getTileTitle = () => {
    if (chartType === 'departments') return t('saveToDashboard.departmentAnalysis');
    if (chartType === 'customers') return t('saveToDashboard.customerInsights');
    if (chartType === 'sales') return t('saveToDashboard.salesPerformance');
    if (chartType === 'products') return t('saveToDashboard.productAnalysis');
    return t('saveToDashboard.businessIntelligenceInsights');
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-background border border-border rounded-2xl shadow-2xl p-8 max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center">
            <ChartBarIcon className="w-8 h-8 text-primary mr-3" />
            <h2 className="text-2xl font-bold text-foreground">{t('saveToDashboard.title')}</h2>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-muted rounded-lg transition-colors"
          >
            <XMarkIcon className="w-6 h-6 text-muted-foreground" />
          </button>
        </div>

        {savedSuccessfully ? (
          <div className="text-center py-12">
            <CheckCircleIcon className="w-16 h-16 text-green-600 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-foreground mb-2">
              {t('saveToDashboard.savedSuccessfully')}
            </h3>
            <p className="text-muted-foreground">
              {t('saveToDashboard.insightsAdded')}
            </p>
          </div>
        ) : (
          <>
            {/* Choose Action */}
            <div className="mb-6">
              <label className="block text-sm font-medium text-foreground mb-3">
                {t('saveToDashboard.chooseOption')}
              </label>
              <div className="grid grid-cols-2 gap-4">
                <button
                  onClick={() => {
                    setIsCreatingNew(false);
                    setSelectedDashboard(null);
                  }}
                  className={`p-4 border-2 rounded-xl transition-all ${
                    !isCreatingNew
                      ? 'border-primary bg-primary/10'
                      : 'border-border hover:border-border'
                  }`}
                >
                  <FolderOpenIcon className="w-8 h-8 mx-auto mb-2 text-primary" />
                  <p className="font-semibold">{t('saveToDashboard.addToExisting')}</p>
                  <p className="text-sm text-muted-foreground">
                    {t('saveToDashboard.chooseFromDashboards')}
                  </p>
                </button>

                <button
                  onClick={() => {
                    setIsCreatingNew(true);
                    setSelectedDashboard(null);
                  }}
                  className={`p-4 border-2 rounded-xl transition-all ${
                    isCreatingNew
                      ? 'border-primary bg-primary/10'
                      : 'border-border hover:border-border'
                  }`}
                >
                  <DocumentPlusIcon className="w-8 h-8 mx-auto mb-2 text-green-600 dark:text-green-400" />
                  <p className="font-semibold">{t('saveToDashboard.createNew')}</p>
                  <p className="text-sm text-muted-foreground">
                    {t('saveToDashboard.startFreshDashboard')}
                  </p>
                </button>
              </div>
            </div>

            {/* Existing Dashboards List */}
            {!isCreatingNew && (
              <div className="mb-6">
                <label className="block text-sm font-medium text-foreground mb-3">
                  {t('saveToDashboard.selectDashboard')}
                </label>
                {isLoading ? (
                  <div className="text-center py-8">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto"></div>
                    <p className="mt-4 text-muted-foreground">{t('saveToDashboard.loadingDashboards')}</p>
                  </div>
                ) : dashboards.length > 0 ? (
                  <div className="space-y-2 max-h-60 overflow-y-auto">
                    {dashboards.map((dashboard) => (
                      <div
                        key={dashboard.id}
                        onClick={() => setSelectedDashboard(dashboard.id)}
                        className={`p-4 border rounded-lg cursor-pointer transition-all ${
                          selectedDashboard === dashboard.id
                            ? 'border-primary bg-primary/10'
                            : 'border-border hover:border-border'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <div>
                            <p className="font-semibold text-foreground">
                              {dashboard.name}
                            </p>
                            {dashboard.description && (
                              <p className="text-sm text-muted-foreground mt-1">
                                {dashboard.description}
                              </p>
                            )}
                          </div>
                          <div className="text-right">
                            <span className="text-sm text-muted-foreground">
                              {dashboard.tiles_count || 0} {t('dashboardGrid.tiles')}
                            </span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-8 bg-muted/50 rounded-lg">
                    <p className="text-muted-foreground">{t('saveToDashboard.noDashboardsFound')}</p>
                    <p className="text-sm text-muted-foreground mt-2">
                      {t('saveToDashboard.createToGetStarted')}
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* New Dashboard Form */}
            {isCreatingNew && (
              <div className="mb-6 space-y-4">
                <div>
                  <label className="block text-sm font-medium text-foreground mb-2">
                    {t('saveToDashboard.dashboardName')}
                  </label>
                  <input
                    type="text"
                    value={newDashboardName}
                    onChange={(e) => setNewDashboardName(e.target.value)}
                    placeholder={t('saveToDashboard.dashboardNamePlaceholder')}
                    className="w-full px-4 py-2 border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-foreground mb-2">
                    {t('saveToDashboard.descriptionOptional')}
                  </label>
                  <textarea
                    value={newDashboardDescription}
                    onChange={(e) => setNewDashboardDescription(e.target.value)}
                    placeholder={t('saveToDashboard.descriptionPlaceholder')}
                    rows={3}
                    className="w-full px-4 py-2 border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                  />
                </div>
              </div>
            )}

            {/* Preview */}
            <div className="mb-6 p-4 bg-muted/50 rounded-lg">
              <p className="text-sm font-medium text-foreground mb-2">
                {t('saveToDashboard.whatWillBeSaved')}
              </p>
              <ul className="text-sm text-muted-foreground space-y-1">
                <li>• {getTileTitle()}</li>
                <li>• {t('saveToDashboard.interactiveCharts')}</li>
                <li>• {t('saveToDashboard.realTimeData')}</li>
                <li>• {t('saveToDashboard.autoRefresh')}</li>
              </ul>
            </div>

            {/* Action Buttons */}
            <div className="flex justify-end space-x-4">
              <button
                onClick={onClose}
                className="px-6 py-2 text-foreground bg-muted hover:bg-muted/80 rounded-lg transition-colors"
              >
                {t('common.cancel')}
              </button>
              <button
                onClick={handleSave}
                disabled={isSaving || (!selectedDashboard && !isCreatingNew) || (isCreatingNew && !newDashboardName)}
                className={`px-6 py-2 rounded-lg transition-colors flex items-center ${
                  isSaving || (!selectedDashboard && !isCreatingNew) || (isCreatingNew && !newDashboardName)
                    ? 'bg-muted text-muted-foreground cursor-not-allowed'
                    : 'bg-primary text-primary-foreground hover:bg-primary/90'
                }`}
              >
                {isSaving ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-current mr-2"></div>
                    {t('saveToDashboard.saving')}
                  </>
                ) : (
                  <>
                    <PlusCircleIcon className="w-5 h-5 mr-2" />
                    {t('saveToDashboard.saveButton')}
                  </>
                )}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default SaveToDashboardModal;