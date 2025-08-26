import React, { useState, useEffect } from 'react';
import { Plus, BarChart3, Calendar, Users } from 'lucide-react';
import api from '../services/api';
import DashboardGrid from './DashboardGrid';

interface Dashboard {
  id: number;
  name: string;
  collection_id: number;
  owner_user_id: string;
  created_at: string;
}

const Dashboard = () => {
  const [dashboards, setDashboards] = useState<Dashboard[]>([]);
  const [selectedDashboard, setSelectedDashboard] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newDashboardName, setNewDashboardName] = useState('');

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
      alert('Failed to create dashboard. Please try again.');
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin w-12 h-12 border-4 border-blue-500 border-t-transparent rounded-full mx-auto mb-4"></div>
          <p className="text-gray-600">Loading dashboards...</p>
        </div>
      </div>
    );
  }

  if (dashboards.length === 0 && !showCreateForm) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-8">
        <div className="text-center max-w-md">
          <div className="w-24 h-24 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-6">
            <BarChart3 className="w-12 h-12 text-blue-600" />
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-4">No Dashboards Yet</h2>
          <p className="text-gray-600 mb-8">
            Create your first dashboard to start organizing your AI-generated charts and insights.
          </p>
          <button
            onClick={() => setShowCreateForm(true)}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 flex items-center space-x-2 mx-auto"
          >
            <Plus className="w-5 h-5" />
            <span>Create Your First Dashboard</span>
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex">
      {/* Sidebar */}
      <div className="w-80 bg-white border-r border-gray-200 flex flex-col">
        {/* Header */}
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold text-gray-900">Dashboards</h2>
            <button
              onClick={() => setShowCreateForm(true)}
              className="p-2 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg"
              title="Create dashboard"
            >
              <Plus className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Create Form */}
        {showCreateForm && (
          <div className="p-4 bg-blue-50 border-b border-blue-200">
            <div className="space-y-3">
              <input
                type="text"
                value={newDashboardName}
                onChange={(e) => setNewDashboardName(e.target.value)}
                placeholder="Dashboard name"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:border-blue-500"
                autoFocus
              />
              <div className="flex space-x-2">
                <button
                  onClick={handleCreateDashboard}
                  disabled={!newDashboardName.trim()}
                  className="flex-1 px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm"
                >
                  Create
                </button>
                <button
                  onClick={() => {
                    setShowCreateForm(false);
                    setNewDashboardName('');
                  }}
                  className="flex-1 px-3 py-2 text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50 text-sm"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Dashboard List */}
        <div className="flex-1 overflow-y-auto">
          <div className="p-4 space-y-2">
            {dashboards.map((dashboard) => (
              <button
                key={dashboard.id}
                onClick={() => setSelectedDashboard(dashboard)}
                className={`w-full text-left p-4 rounded-lg transition-colors ${
                  selectedDashboard?.id === dashboard.id
                    ? 'bg-blue-50 border-2 border-blue-200 text-blue-900'
                    : 'hover:bg-gray-50 border-2 border-transparent'
                }`}
              >
                <div className="flex items-start space-x-3">
                  <div className="w-8 h-8 bg-gradient-to-br from-blue-400 to-purple-500 rounded-lg flex items-center justify-center flex-shrink-0">
                    <BarChart3 className="w-4 h-4 text-white" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="font-medium text-gray-900 truncate">{dashboard.name}</h3>
                    <div className="flex items-center space-x-2 mt-1">
                      <Calendar className="w-3 h-3 text-gray-400" />
                      <span className="text-xs text-gray-500">
                        {new Date(dashboard.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-gray-200 bg-gray-50">
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <Users className="w-4 h-4" />
            <span>{dashboards.length} dashboard{dashboards.length !== 1 ? 's' : ''}</span>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 bg-gray-50">
        {selectedDashboard ? (
          <DashboardGrid
            dashboardId={selectedDashboard.id}
            dashboardName={selectedDashboard.name}
          />
        ) : (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <BarChart3 className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-600">Select a dashboard to view</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;