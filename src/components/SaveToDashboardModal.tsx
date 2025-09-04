import React, { useState, useEffect } from 'react';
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
      const response = await dashboardService.getDashboards();
      setDashboards(response.data || []);
    } catch (error) {
      console.error('Failed to load dashboards:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSave = async () => {
    if (!selectedDashboard && !isCreatingNew) {
      alert('Please select a dashboard or create a new one');
      return;
    }

    setIsSaving(true);
    try {
      let dashboardId = selectedDashboard;

      // Create new dashboard if needed
      if (isCreatingNew) {
        const newDashboard = await dashboardService.createDashboard({
          name: newDashboardName || 'New Dashboard',
          description: newDashboardDescription || 'AI-generated insights dashboard',
          is_public: false
        });
        dashboardId = newDashboard.id;
      }

      // Transform insights to dynamic format if needed
      const dynamicInsights = {
        metadata: {
          id: queryId || `insights-${Date.now()}`,
          title: getTileTitle(),
          generated_at: new Date().toISOString(),
          query_id: queryId,
          source: {
            type: 'database' as const,
            connection_id: insightsData.connectionId
          }
        },
        data: {
          columns: insightsData.columns || [],
          rows: insightsData.rows || [],
          totalRecords: insightsData.totalRecords || 0,
          sampleData: insightsData.sampleData || []
        },
        analysis: {
          distributions: insightsData.distributions || {},
          statistics: insightsData.statistics || {},
          keyMetrics: insightsData.keyMetrics || insightsData.key_metrics || [],
          insights: insightsData.insights || [],
          ...insightsData.analysis // Include any other analysis fields
        },
        visualizations: insightsData.visualizations || {
          recommended: [],
          saved: []
        },
        recommendations: insightsData.recommendations || {},
        // Preserve any additional fields from original insights
        ...insightsData
      };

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
        // Optionally redirect to the dashboard
        window.location.href = `/dashboard/${dashboardId}`;
      }, 1500);

    } catch (error) {
      console.error('Failed to save to dashboard:', error);
      alert('Failed to save to dashboard. Please try again.');
    } finally {
      setIsSaving(false);
    }
  };

  const getTileTitle = () => {
    if (chartType === 'departments') return 'Department Analysis';
    if (chartType === 'customers') return 'Customer Insights';
    if (chartType === 'sales') return 'Sales Performance';
    if (chartType === 'products') return 'Product Analysis';
    return 'Business Intelligence Insights';
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center">
            <ChartBarIcon className="w-8 h-8 text-blue-600 mr-3" />
            <h2 className="text-2xl font-bold text-gray-900">Save to Dashboard</h2>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <XMarkIcon className="w-6 h-6 text-gray-500" />
          </button>
        </div>

        {savedSuccessfully ? (
          <div className="text-center py-12">
            <CheckCircleIcon className="w-16 h-16 text-green-500 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-gray-900 mb-2">
              Saved Successfully!
            </h3>
            <p className="text-gray-600">
              Your insights have been added to the dashboard.
            </p>
          </div>
        ) : (
          <>
            {/* Choose Action */}
            <div className="mb-6">
              <label className="block text-sm font-medium text-gray-700 mb-3">
                Choose an option:
              </label>
              <div className="grid grid-cols-2 gap-4">
                <button
                  onClick={() => {
                    setIsCreatingNew(false);
                    setSelectedDashboard(null);
                  }}
                  className={`p-4 border-2 rounded-xl transition-all ${
                    !isCreatingNew
                      ? 'border-blue-500 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300'
                  }`}
                >
                  <FolderOpenIcon className="w-8 h-8 mx-auto mb-2 text-blue-600" />
                  <p className="font-semibold">Add to Existing</p>
                  <p className="text-sm text-gray-600">
                    Choose from your dashboards
                  </p>
                </button>

                <button
                  onClick={() => {
                    setIsCreatingNew(true);
                    setSelectedDashboard(null);
                  }}
                  className={`p-4 border-2 rounded-xl transition-all ${
                    isCreatingNew
                      ? 'border-blue-500 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300'
                  }`}
                >
                  <DocumentPlusIcon className="w-8 h-8 mx-auto mb-2 text-green-600" />
                  <p className="font-semibold">Create New</p>
                  <p className="text-sm text-gray-600">
                    Start a fresh dashboard
                  </p>
                </button>
              </div>
            </div>

            {/* Existing Dashboards List */}
            {!isCreatingNew && (
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-700 mb-3">
                  Select Dashboard:
                </label>
                {isLoading ? (
                  <div className="text-center py-8">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
                    <p className="mt-4 text-gray-600">Loading dashboards...</p>
                  </div>
                ) : dashboards.length > 0 ? (
                  <div className="space-y-2 max-h-60 overflow-y-auto">
                    {dashboards.map((dashboard) => (
                      <div
                        key={dashboard.id}
                        onClick={() => setSelectedDashboard(dashboard.id)}
                        className={`p-4 border rounded-lg cursor-pointer transition-all ${
                          selectedDashboard === dashboard.id
                            ? 'border-blue-500 bg-blue-50'
                            : 'border-gray-200 hover:border-gray-300'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <div>
                            <p className="font-semibold text-gray-900">
                              {dashboard.name}
                            </p>
                            {dashboard.description && (
                              <p className="text-sm text-gray-600 mt-1">
                                {dashboard.description}
                              </p>
                            )}
                          </div>
                          <div className="text-right">
                            <span className="text-sm text-gray-500">
                              {dashboard.tiles_count || 0} tiles
                            </span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-8 bg-gray-50 rounded-lg">
                    <p className="text-gray-600">No dashboards found.</p>
                    <p className="text-sm text-gray-500 mt-2">
                      Create a new dashboard to get started.
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* New Dashboard Form */}
            {isCreatingNew && (
              <div className="mb-6 space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Dashboard Name:
                  </label>
                  <input
                    type="text"
                    value={newDashboardName}
                    onChange={(e) => setNewDashboardName(e.target.value)}
                    placeholder="e.g., Q4 Business Insights"
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Description (optional):
                  </label>
                  <textarea
                    value={newDashboardDescription}
                    onChange={(e) => setNewDashboardDescription(e.target.value)}
                    placeholder="Describe your dashboard..."
                    rows={3}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
            )}

            {/* Preview */}
            <div className="mb-6 p-4 bg-gray-50 rounded-lg">
              <p className="text-sm font-medium text-gray-700 mb-2">
                What will be saved:
              </p>
              <ul className="text-sm text-gray-600 space-y-1">
                <li>• {getTileTitle()}</li>
                <li>• Interactive charts and visualizations</li>
                <li>• Real-time data connection</li>
                <li>• Auto-refresh capabilities</li>
              </ul>
            </div>

            {/* Action Buttons */}
            <div className="flex justify-end space-x-4">
              <button
                onClick={onClose}
                className="px-6 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleSave}
                disabled={isSaving || (!selectedDashboard && !isCreatingNew) || (isCreatingNew && !newDashboardName)}
                className={`px-6 py-2 rounded-lg transition-colors flex items-center ${
                  isSaving || (!selectedDashboard && !isCreatingNew) || (isCreatingNew && !newDashboardName)
                    ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                    : 'bg-blue-600 text-white hover:bg-blue-700'
                }`}
              >
                {isSaving ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                    Saving...
                  </>
                ) : (
                  <>
                    <PlusCircleIcon className="w-5 h-5 mr-2" />
                    Save to Dashboard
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