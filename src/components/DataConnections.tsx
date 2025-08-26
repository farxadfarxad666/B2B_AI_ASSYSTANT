import React, { useState, useEffect } from 'react';
import { 
  PlusIcon, 
  CircleStackIcon, 
  PencilIcon, 
  TrashIcon,
  EyeIcon,
  CheckCircleIcon,
  XCircleIcon,
  BoltIcon
} from '@heroicons/react/24/outline';
import { connectionService, DatabaseConnection, CreateConnectionRequest } from '../services/connections';
import ConnectionTestModal from './ConnectionTestModal';
import ConnectionStatusBadge from './ConnectionStatusBadge';
import DatabaseSchemaViewer from './DatabaseSchemaViewer';

const DataConnections: React.FC = () => {
  const [connections, setConnections] = useState<DatabaseConnection[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [selectedConnection, setSelectedConnection] = useState<DatabaseConnection | null>(null);
  const [testingConnection, setTestingConnection] = useState<string | null>(null);
  const [deleteConfirmation, setDeleteConfirmation] = useState<{
    isOpen: boolean;
    connection: DatabaseConnection | null;
  }>({ isOpen: false, connection: null });
  const [testModalOpen, setTestModalOpen] = useState(false);
  const [testResult, setTestResult] = useState<any>(null);
  const [schemaViewerOpen, setSchemaViewerOpen] = useState(false);
  const [selectedConnectionForSchema, setSelectedConnectionForSchema] = useState<DatabaseConnection | null>(null);

  useEffect(() => {
    loadConnections();
  }, []);


  const loadConnections = async () => {
    try {
      setLoading(true);
      const data = await connectionService.getConnections();
      setConnections(data);
    } catch (error) {
      console.error('Failed to load connections:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleTestConnection = async (connection: DatabaseConnection) => {
    setTestingConnection(connection.id);
    setTestModalOpen(true);
    setTestResult(null);
    
    try {
      const result = await connectionService.testExistingConnection(connection.id);
      setTestResult(result);
    } catch (error: any) {
      setTestResult({
        success: false,
        message: error.response?.data?.detail || error.message
      });
    } finally {
      setTestingConnection(null);
    }
  };

  const closeTestModal = () => {
    setTestModalOpen(false);
    setTestResult(null);
    setTestingConnection(null);
  };

  const handleViewConnection = (connection: DatabaseConnection) => {
    setSelectedConnectionForSchema(connection);
    setSchemaViewerOpen(true);
  };

  const closeSchemaViewer = () => {
    setSchemaViewerOpen(false);
    setSelectedConnectionForSchema(null);
  };

  const handleToggleStatus = async (connection: DatabaseConnection) => {
    if (!connection || !connection.id) {
      alert('Error: Invalid connection data. Please refresh the page.');
      return;
    }

    try {
      const updated = await connectionService.toggleConnectionStatus(
        connection.id, 
        !connection.is_active
      );
      setConnections(prev => prev.map(conn => 
        conn.id === connection.id ? updated : conn
      ));
      
      // Reload connections to get fresh data
      await loadConnections();
    } catch (error: any) {
      console.error('Failed to toggle connection status:', error);
      alert(`Failed to toggle connection status: ${error.message || error}`);
    }
  };

  const handleDeleteConnection = async (connection: DatabaseConnection) => {
    setDeleteConfirmation({
      isOpen: true,
      connection: connection
    });
  };

  const confirmDelete = async () => {
    if (!deleteConfirmation.connection) return;
    
    try {
      await connectionService.deleteConnection(deleteConfirmation.connection.id);
      setConnections(connections.filter(c => c.id !== deleteConfirmation.connection!.id));
      setDeleteConfirmation({ isOpen: false, connection: null });
    } catch (error) {
      console.error('Error deleting connection:', error);
      alert('Failed to delete connection');
    }
  };

  const cancelDelete = () => {
    setDeleteConfirmation({ isOpen: false, connection: null });
  };

  const getDatabaseIcon = (type: string) => {
    const iconClass = "w-8 h-8";
    switch (type) {
      case 'postgresql':
        return <div className={`${iconClass} bg-blue-500 rounded-lg flex items-center justify-center text-white font-bold text-xs`}>PG</div>;
      case 'mysql':
        return <div className={`${iconClass} bg-orange-500 rounded-lg flex items-center justify-center text-white font-bold text-xs`}>MY</div>;
      case 'sqlite':
        return <div className={`${iconClass} bg-green-500 rounded-lg flex items-center justify-center text-white font-bold text-xs`}>SQ</div>;
      case 'mssql':
        return <div className={`${iconClass} bg-red-500 rounded-lg flex items-center justify-center text-white font-bold text-xs`}>MS</div>;
      case 'oracle':
        return <div className={`${iconClass} bg-red-600 rounded-lg flex items-center justify-center text-white font-bold text-xs`}>OR</div>;
      default:
        return <CircleStackIcon className={`${iconClass} text-gray-500`} />;
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Loading connections...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <div className="bg-white/80 backdrop-blur-xl border-b border-gray-200 shadow-sm px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center shadow-lg">
              <CircleStackIcon className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-800">Data Sources</h1>
              <p className="text-sm text-gray-600">Manage your database connections</p>
            </div>
          </div>
          
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center space-x-2 px-4 py-2 bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-xl hover:from-indigo-700 hover:to-purple-700 transition-all duration-200 shadow-lg"
          >
            <PlusIcon className="w-5 h-5" />
            <span>Add Connection</span>
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 p-6">
        <div className="max-w-6xl mx-auto">
          {connections.length === 0 ? (
            <div className="text-center py-12">
              <CircleStackIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">No data sources yet</h3>
              <p className="text-gray-500 mb-6">Connect to your first database to start analyzing data with AI</p>
              <button
                onClick={() => setShowCreateModal(true)}
                className="inline-flex items-center space-x-2 px-6 py-3 bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-xl hover:from-indigo-700 hover:to-purple-700 transition-all duration-200 shadow-lg"
              >
                <PlusIcon className="w-5 h-5" />
                <span>Add Your First Connection</span>
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {connections.map((connection) => (
                <div
                  key={connection.id}
                  className="bg-white/80 backdrop-blur-xl border border-gray-200 rounded-2xl shadow-sm hover:shadow-md transition-all duration-200"
                >
                  <div className="p-6">
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex items-center space-x-3">
                        {getDatabaseIcon(connection.database_type)}
                        <div className="min-w-0 flex-1">
                          <h3 className="font-semibold text-gray-900 truncate">{connection.name}</h3>
                          <p className="text-sm text-gray-500 capitalize">{connection.database_type}</p>
                        </div>
                      </div>
                      
                      <div className="flex items-center space-x-1">
                        {connection.is_active ? (
                          <CheckCircleIcon className="w-5 h-5 text-green-500" title="Active" />
                        ) : (
                          <XCircleIcon className="w-5 h-5 text-red-500" title="Inactive" />
                        )}
                      </div>
                    </div>

                    <div className="space-y-2 mb-4">
                      <div className="text-sm text-gray-600">
                        <span className="font-medium">Host:</span> {connection.host || 'N/A'}:{connection.port || 'N/A'}
                      </div>
                      <div className="text-sm text-gray-600">
                        <span className="font-medium">Database:</span> {connection.database_name || 'N/A'}
                      </div>
                      <div className="text-sm text-gray-600">
                        <span className="font-medium">User:</span> {connection.username || 'N/A'}
                      </div>
                      
                      {connection.last_connected_at && (
                        <div className="text-sm text-gray-600">
                          <span className="font-medium">Last connected:</span> {new Date(connection.last_connected_at).toLocaleDateString()}
                        </div>
                      )}
                    </div>

                    <div className="flex items-center space-x-2">
                      <button
                        onClick={() => handleTestConnection(connection)}
                        disabled={testingConnection === connection.id}
                        className="flex items-center space-x-1 px-3 py-2 text-sm bg-blue-100 text-blue-700 rounded-lg hover:bg-blue-200 transition-colors duration-200 disabled:opacity-50"
                      >
                        {testingConnection === connection.id ? (
                          <div className="w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
                        ) : (
                          <BoltIcon className="w-4 h-4" />
                        )}
                        <span>Test</span>
                      </button>

                      <button
                        onClick={() => handleToggleStatus(connection)}
                        className={`flex items-center space-x-1 px-3 py-2 text-sm rounded-lg transition-colors duration-200 ${
                          connection.is_active 
                            ? 'bg-red-100 text-red-700 hover:bg-red-200'
                            : 'bg-green-100 text-green-700 hover:bg-green-200'
                        }`}
                      >
                        <span>{connection.is_active ? 'Disable' : 'Enable'}</span>
                      </button>

                      <button
                        onClick={() => handleViewConnection(connection)}
                        className="flex items-center space-x-1 px-3 py-2 text-sm bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors duration-200"
                      >
                        <EyeIcon className="w-4 h-4" />
                        <span>View</span>
                      </button>

                      <button
                        onClick={() => handleDeleteConnection(connection)}
                        className="flex items-center space-x-1 px-3 py-2 text-sm bg-red-100 text-red-700 rounded-lg hover:bg-red-200 transition-colors duration-200"
                      >
                        <TrashIcon className="w-4 h-4" />
                        <span>Delete</span>
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Create Connection Modal */}
      {showCreateModal && (
        <CreateConnectionModal
          onClose={() => setShowCreateModal(false)}
          onSuccess={(newConnection) => {
            setConnections(prev => [...prev, newConnection]);
            setShowCreateModal(false);
          }}
        />
      )}

      {/* Delete Confirmation Modal */}
      {deleteConfirmation.isOpen && deleteConfirmation.connection && (
        <DeleteConfirmationModal
          connectionName={deleteConfirmation.connection.name}
          onConfirm={confirmDelete}
          onCancel={cancelDelete}
        />
      )}

      {/* Connection Test Modal */}
      <ConnectionTestModal
        isOpen={testModalOpen}
        onClose={closeTestModal}
        result={testResult}
        isLoading={testingConnection !== null}
      />

      {/* Database Schema Viewer Modal */}
      {selectedConnectionForSchema && (
        <DatabaseSchemaViewer
          isOpen={schemaViewerOpen}
          onClose={closeSchemaViewer}
          connection={selectedConnectionForSchema}
        />
      )}
    </div>
  );
};

// Create Connection Modal Component
const CreateConnectionModal: React.FC<{
  onClose: () => void;
  onSuccess: (connection: DatabaseConnection) => void;
}> = ({ onClose, onSuccess }) => {
  const [formData, setFormData] = useState<CreateConnectionRequest>({
    name: '',
    database_type: 'postgresql',
    host: '',
    port: 5432,
    database_name: '',
    username: '',
    password: '',
    ssl_enabled: false
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const connection = await connectionService.createConnection(formData);
      onSuccess(connection);
    } catch (err: any) {
      let errorMessage = 'Failed to create connection';
      
      if (err.response?.data) {
        const errorData = err.response.data;
        
        if (typeof errorData === 'string') {
          errorMessage = errorData;
        } else if (errorData.detail) {
          if (typeof errorData.detail === 'string') {
            errorMessage = errorData.detail;
          } else if (Array.isArray(errorData.detail)) {
            errorMessage = errorData.detail.map((e: any) => e.msg || e).join(', ');
          }
        } else if (Array.isArray(errorData)) {
          errorMessage = errorData.map((e: any) => e.msg || e).join(', ');
        }
      } else if (err.message) {
        errorMessage = err.message;
      }
      
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-semibold">Add Data Connection</h2>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600"
            >
              <XCircleIcon className="w-6 h-6" />
            </button>
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4">
              <p className="text-red-700 text-sm">{error}</p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Connection Name</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder="My Database"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Database Type</label>
              <select
                value={formData.database_type}
                onChange={(e) => setFormData({ 
                  ...formData, 
                  database_type: e.target.value as any,
                  port: e.target.value === 'postgresql' ? 5432 : 
                        e.target.value === 'mysql' ? 3306 : 
                        e.target.value === 'mssql' ? 1433 : 
                        e.target.value === 'oracle' ? 1521 : 5432
                })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              >
                <option value="postgresql">PostgreSQL</option>
                <option value="mysql">MySQL</option>
                <option value="sqlite">SQLite</option>
                <option value="mssql">SQL Server</option>
                <option value="oracle">Oracle</option>
              </select>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Host</label>
                <input
                  type="text"
                  value={formData.host}
                  onChange={(e) => setFormData({ ...formData, host: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                  placeholder="localhost"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Port</label>
                <input
                  type="number"
                  value={formData.port}
                  onChange={(e) => setFormData({ ...formData, port: parseInt(e.target.value) })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Database Name</label>
              <input
                type="text"
                value={formData.database_name}
                onChange={(e) => setFormData({ ...formData, database_name: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder="my_database"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Username</label>
              <input
                type="text"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder="username"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
              <input
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder="password"
                required
              />
            </div>

            <div className="flex items-center">
              <input
                type="checkbox"
                id="ssl_enabled"
                checked={formData.ssl_enabled}
                onChange={(e) => setFormData({ ...formData, ssl_enabled: e.target.checked })}
                className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
              />
              <label htmlFor="ssl_enabled" className="ml-2 text-sm text-gray-700">
                Enable SSL
              </label>
            </div>

            <div className="flex space-x-3 pt-4">
              <button
                type="button"
                onClick={onClose}
                className="flex-1 px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors duration-200"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                className="flex-1 px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-indigo-600 to-purple-600 rounded-lg hover:from-indigo-700 hover:to-purple-700 transition-all duration-200 disabled:opacity-50"
              >
                {loading ? 'Creating...' : 'Create Connection'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

// Delete Confirmation Modal Component
const DeleteConfirmationModal: React.FC<{
  connectionName: string;
  onConfirm: () => void;
  onCancel: () => void;
}> = ({ connectionName, onConfirm, onCancel }) => {
  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-semibold">Confirm Deletion</h2>
            <button
              onClick={onCancel}
              className="text-gray-400 hover:text-gray-600"
            >
              <XCircleIcon className="w-6 h-6" />
            </button>
          </div>

          <p className="text-gray-700 mb-4">
            Are you sure you want to delete the connection "{connectionName}"? This action cannot be undone.
          </p>

          <div className="flex space-x-3">
            <button
              onClick={onCancel}
              className="flex-1 px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors duration-200"
            >
              Cancel
            </button>
            <button
              onClick={onConfirm}
              className="flex-1 px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-lg hover:bg-red-700 transition-colors duration-200"
            >
              Delete
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DataConnections;