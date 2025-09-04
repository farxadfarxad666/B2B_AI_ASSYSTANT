import React, { useState, useEffect, useRef } from 'react';
import { 
  PlusIcon, 
  CircleStackIcon, 
  TrashIcon,
  EyeIcon,
  CheckCircleIcon,
  XCircleIcon,
  BoltIcon,
  CloudArrowUpIcon,
  DocumentArrowDownIcon
} from '@heroicons/react/24/outline';
import { connectionService, DatabaseConnection, CreateConnectionRequest } from '../services/connections';
import ConnectionTestModal from './ConnectionTestModal';
import DatabaseSchemaViewer from './DatabaseSchemaViewer';

const DataConnections: React.FC = () => {
  const [connections, setConnections] = useState<DatabaseConnection[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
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

  const getDatabaseIcon = (type: string, className?: string) => {
    const iconClass = className || "w-8 h-8";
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
      case 'supabase':
        return <div className={`${iconClass} bg-gradient-to-r from-green-400 to-blue-500 rounded-lg flex items-center justify-center text-white font-bold text-xs`}>SB</div>;
      case 'excel':
        return <div className={`${iconClass} bg-green-600 rounded-lg flex items-center justify-center text-white font-bold text-xs`}>XL</div>;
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
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
              {connections.map((connection) => (
                <div
                  key={connection.id}
                  className="group relative bg-white/90 backdrop-blur-xl border border-gray-200/50 rounded-2xl shadow-lg hover:shadow-2xl transition-all duration-300 transform hover:scale-[1.02] overflow-hidden"
                >
                  {/* Status gradient overlay */}
                  <div className={`absolute top-0 left-0 right-0 h-1 ${
                    connection.is_active 
                      ? 'bg-gradient-to-r from-green-400 via-emerald-500 to-green-600' 
                      : 'bg-gradient-to-r from-gray-400 via-gray-500 to-gray-600'
                  }`} />
                  
                  <div className="p-7">
                    {/* Header */}
                    <div className="flex items-start justify-between mb-6">
                      <div className="flex items-center space-x-4">
                        <div className={`w-14 h-14 rounded-2xl flex items-center justify-center shadow-lg ${
                          connection.database_type === 'postgresql' 
                            ? 'bg-gradient-to-br from-blue-500 to-blue-600' 
                            : connection.database_type === 'mysql'
                            ? 'bg-gradient-to-br from-orange-500 to-orange-600'
                            : connection.database_type === 'sqlite'
                            ? 'bg-gradient-to-br from-gray-500 to-gray-600'
                            : connection.database_type === 'supabase'
                            ? 'bg-gradient-to-br from-green-400 via-blue-500 to-blue-600'
                            : connection.database_type === 'excel'
                            ? 'bg-gradient-to-br from-green-500 to-green-600'
                            : 'bg-gradient-to-br from-purple-500 to-purple-600'
                        }`}>
                          {getDatabaseIcon(connection.database_type, 'w-7 h-7 text-white')}
                        </div>
                        <div className="min-w-0 flex-1">
                          <h3 className="font-bold text-xl text-gray-900 truncate mb-1">{connection.name}</h3>
                          <div className="flex items-center space-x-2">
                            <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold ${
                              connection.database_type === 'postgresql' 
                                ? 'bg-blue-100 text-blue-800' 
                                : connection.database_type === 'mysql'
                                ? 'bg-orange-100 text-orange-800'
                                : connection.database_type === 'sqlite'
                                ? 'bg-gray-100 text-gray-800'
                                : connection.database_type === 'supabase'
                                ? 'bg-gradient-to-r from-green-100 to-blue-100 text-blue-800'
                                : connection.database_type === 'excel'
                                ? 'bg-green-100 text-green-800'
                                : connection.database_type === 'mongodb'
                                ? 'bg-emerald-100 text-emerald-800'
                                : 'bg-purple-100 text-purple-800'
                            }`}>
                              {connection.database_type.toUpperCase()}
                            </span>
                            <div className={`flex items-center space-x-1 px-2 py-1 rounded-full text-xs font-medium ${
                              connection.is_active 
                                ? 'bg-green-100 text-green-700' 
                                : 'bg-red-100 text-red-700'
                            }`}>
                              <div className={`w-2 h-2 rounded-full ${
                                connection.is_active ? 'bg-green-500' : 'bg-red-500'
                              }`} />
                              <span>{connection.is_active ? 'Online' : 'Offline'}</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Connection Details */}
                    <div className="bg-gray-50/50 rounded-xl p-4 mb-6 space-y-3">
                      <div className="grid grid-cols-1 gap-3">
                        {connection.database_type === 'supabase' ? (
                          <>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-blue-100 flex items-center justify-center">
                                <CloudArrowUpIcon className="w-4 h-4 text-blue-600" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">Project URL</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.supabase_url || 'API Key Connection'}
                                </p>
                              </div>
                            </div>
                          </>
                        ) : connection.database_type === 'mongodb' ? (
                          <>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-emerald-100 flex items-center justify-center">
                                <CircleStackIcon className="w-4 h-4 text-emerald-600" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">Connection String</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.mongodb_connection_string ? 
                                    connection.mongodb_connection_string.replace(/\/\/([^:]+):([^@]+)@/, '//***:***@') 
                                    : 'MongoDB Connection'}
                                </p>
                              </div>
                            </div>
                            {connection.mongodb_auth_database && (
                              <div className="flex items-center space-x-3">
                                <div className="w-8 h-8 rounded-lg bg-blue-100 flex items-center justify-center">
                                  <svg className="w-4 h-4 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                                  </svg>
                                </div>
                                <div className="flex-1 min-w-0">
                                  <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">Auth Database</p>
                                  <p className="text-sm font-semibold text-gray-900 truncate">
                                    {connection.mongodb_auth_database}
                                  </p>
                                </div>
                              </div>
                            )}
                          </>
                        ) : connection.database_type === 'excel' ? (
                          <>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-green-100 flex items-center justify-center">
                                <DocumentArrowDownIcon className="w-4 h-4 text-green-600" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">File Name</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.excel_file_name || 'Excel File'}
                                </p>
                              </div>
                            </div>
                            {connection.excel_file_size && (
                              <div className="flex items-center space-x-3">
                                <div className="w-8 h-8 rounded-lg bg-blue-100 flex items-center justify-center">
                                  <CircleStackIcon className="w-4 h-4 text-blue-600" />
                                </div>
                                <div className="flex-1 min-w-0">
                                  <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">File Size</p>
                                  <p className="text-sm font-semibold text-gray-900 truncate">
                                    {(connection.excel_file_size / 1024).toFixed(2)} KB
                                  </p>
                                </div>
                              </div>
                            )}
                          </>
                        ) : (
                          <>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-blue-100 flex items-center justify-center">
                                <CircleStackIcon className="w-4 h-4 text-blue-600" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">Host</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.host || 'localhost'}:{connection.port || '5432'}
                                </p>
                              </div>
                            </div>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-emerald-100 flex items-center justify-center">
                                <CircleStackIcon className="w-4 h-4 text-emerald-600" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">Database</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.database_name || 'N/A'}
                                </p>
                              </div>
                            </div>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-purple-100 flex items-center justify-center">
                                <svg className="w-4 h-4 text-purple-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                                </svg>
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">User</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.username || 'N/A'}
                                </p>
                              </div>
                            </div>
                          </>
                        )}
                      </div>
                      
                      {connection.last_scan_at && (
                        <div className="pt-2 border-t border-gray-200">
                          <p className="text-xs text-gray-500">
                            Last scan: {new Date(connection.last_scan_at).toLocaleDateString()}
                          </p>
                        </div>
                      )}
                    </div>

                    {/* Action Buttons */}
                    <div className="flex items-center justify-between space-x-2">
                      <div className="flex items-center space-x-2">
                        <button
                          onClick={() => handleTestConnection(connection)}
                          disabled={testingConnection === connection.id}
                          className="flex items-center space-x-2 px-4 py-2.5 text-sm font-semibold bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded-xl hover:from-blue-600 hover:to-blue-700 transition-all duration-200 disabled:opacity-50 shadow-lg hover:shadow-xl transform hover:scale-105"
                        >
                          {testingConnection === connection.id ? (
                            <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                          ) : (
                            <BoltIcon className="w-4 h-4" />
                          )}
                          <span>Test</span>
                        </button>

                        <button
                          onClick={() => handleViewConnection(connection)}
                          className="flex items-center space-x-2 px-4 py-2.5 text-sm font-semibold bg-gradient-to-r from-emerald-500 to-emerald-600 text-white rounded-xl hover:from-emerald-600 hover:to-emerald-700 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105"
                        >
                          <EyeIcon className="w-4 h-4" />
                          <span>Explore</span>
                        </button>
                        
                        {connection.database_type === 'excel' && (
                          <button
                            onClick={() => connectionService.downloadExcelFile(connection.id)}
                            className="flex items-center space-x-2 px-4 py-2.5 text-sm font-semibold bg-gradient-to-r from-purple-500 to-purple-600 text-white rounded-xl hover:from-purple-600 hover:to-purple-700 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105"
                          >
                            <DocumentArrowDownIcon className="w-4 h-4" />
                            <span>Download</span>
                          </button>
                        )}
                      </div>

                      <div className="flex items-center space-x-2">
                        <button
                          onClick={() => handleToggleStatus(connection)}
                          className={`p-2.5 rounded-xl transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105 ${
                            connection.is_active 
                              ? 'bg-gradient-to-r from-red-500 to-red-600 text-white hover:from-red-600 hover:to-red-700'
                              : 'bg-gradient-to-r from-green-500 to-green-600 text-white hover:from-green-600 hover:to-green-700'
                          }`}
                          title={connection.is_active ? 'Disable Connection' : 'Enable Connection'}
                        >
                          {connection.is_active ? (
                            <XCircleIcon className="w-4 h-4" />
                          ) : (
                            <CheckCircleIcon className="w-4 h-4" />
                          )}
                        </button>

                        <button
                          onClick={() => handleDeleteConnection(connection)}
                          className="p-2.5 bg-gradient-to-r from-gray-500 to-gray-600 text-white rounded-xl hover:from-gray-600 hover:to-gray-700 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105"
                          title="Delete Connection"
                        >
                          <TrashIcon className="w-4 h-4" />
                        </button>
                      </div>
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
    ssl_enabled: false,
    supabase_url: '',
    supabase_key: '',
    excel_file: undefined,
    mongodb_connection_string: '',
    mongodb_auth_database: 'admin'
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [connectionMethod, setConnectionMethod] = useState<'url' | 'key'>('url');
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedFileName, setSelectedFileName] = useState<string>('');
  
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setFormData({ ...formData, excel_file: file });
      setSelectedFileName(file.name);
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    
    const file = e.dataTransfer.files?.[0];
    if (file && (file.name.endsWith('.xlsx') || file.name.endsWith('.xls'))) {
      setFormData({ ...formData, excel_file: file });
      setSelectedFileName(file.name);
    } else {
      setError('Please upload a valid Excel file (.xlsx or .xls)');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    
    // Validate based on connection type
    if (!formData.name) {
      setError('Connection name is required');
      return;
    }
    
    if (formData.database_type === 'supabase') {
      if (!formData.supabase_url) {
        setError('Supabase URL is required');
        return;
      }
      if (!formData.supabase_key) {
        setError('Database password is required for Supabase');
        return;
      }
    } else if (formData.database_type === 'excel') {
      if (!formData.excel_file) {
        setError('Excel file is required');
        return;
      }
    } else if (formData.database_type === 'mongodb') {
      if (!formData.mongodb_connection_string) {
        setError('MongoDB connection string is required');
        return;
      }
    } else {
      if (!formData.host || !formData.database_name || !formData.username || !formData.password) {
        setError('All database connection fields are required');
        return;
      }
    }
    
    setLoading(true);

    try {
      let connectionData = { ...formData };
      
      // Both URL and key are required for Supabase
      
      const connection = await connectionService.createConnection(connectionData);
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
                onChange={(e) => {
                  const dbType = e.target.value as any;
                  setFormData({ 
                    ...formData, 
                    database_type: dbType,
                    port: dbType === 'postgresql' ? 5432 : 
                          dbType === 'mysql' ? 3306 : 
                          dbType === 'mssql' ? 1433 : 
                          dbType === 'oracle' ? 1521 : 
                          dbType === 'mongodb' ? 27017 : 5432
                  });
                  setError('');
                  setSelectedFileName('');
                }}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              >
                <optgroup label="Traditional Databases">
                  <option value="postgresql">PostgreSQL</option>
                  <option value="mysql">MySQL</option>
                  <option value="sqlite">SQLite</option>
                  <option value="mssql">SQL Server</option>
                  <option value="oracle">Oracle</option>
                </optgroup>
                <optgroup label="NoSQL Databases">
                  <option value="mongodb">MongoDB</option>
                </optgroup>
                <optgroup label="Cloud Services">
                  <option value="supabase">Supabase</option>
                </optgroup>
                <optgroup label="File-based">
                  <option value="excel">Excel File</option>
                </optgroup>
              </select>
            </div>

            {/* Supabase Connection Options */}
            {formData.database_type === 'supabase' && (
              <div className="space-y-4 p-4 bg-blue-50 rounded-lg">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Supabase Project URL</label>
                  <input
                    type="text"
                    value={formData.supabase_url}
                    onChange={(e) => setFormData({ ...formData, supabase_url: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    placeholder="https://your-project.supabase.co"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Find your project URL in Supabase Dashboard → Settings → API
                  </p>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Database Password <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="password"
                    value={formData.supabase_key}
                    onChange={(e) => setFormData({ ...formData, supabase_key: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    placeholder="Your Supabase database password"
                    required
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Go to Supabase Dashboard → Settings → Database → Connection string → Copy password
                  </p>
                </div>
              </div>
            )}

            {/* Excel File Upload */}
            {formData.database_type === 'excel' && (
              <div className="space-y-4 p-4 bg-green-50 rounded-lg">
                <div
                  onDragOver={handleDragOver}
                  onDrop={handleDrop}
                  className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-indigo-500 transition-colors cursor-pointer"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <CloudArrowUpIcon className="w-12 h-12 text-gray-400 mx-auto mb-3" />
                  <p className="text-sm font-medium text-gray-700 mb-1">
                    {selectedFileName || 'Click to upload or drag and drop'}
                  </p>
                  <p className="text-xs text-gray-500">Excel files (.xlsx, .xls) up to 10MB</p>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".xlsx,.xls"
                    onChange={handleFileChange}
                    className="hidden"
                  />
                </div>
                {selectedFileName && (
                  <div className="flex items-center justify-between p-3 bg-white rounded-lg border border-gray-200">
                    <div className="flex items-center space-x-2">
                      <DocumentArrowDownIcon className="w-5 h-5 text-green-600" />
                      <span className="text-sm font-medium text-gray-700">{selectedFileName}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        setFormData({ ...formData, excel_file: undefined });
                        setSelectedFileName('');
                      }}
                      className="text-red-600 hover:text-red-700 text-sm"
                    >
                      Remove
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* MongoDB Connection Options */}
            {formData.database_type === 'mongodb' && (
              <div className="space-y-4 p-4 bg-emerald-50 rounded-lg">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">MongoDB Connection String</label>
                  <input
                    type="text"
                    value={formData.mongodb_connection_string}
                    onChange={(e) => setFormData({ ...formData, mongodb_connection_string: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    placeholder="mongodb://username:password@host:port/database"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Example: mongodb://user:pass@localhost:27017/mydb or mongodb+srv://cluster.mongodb.net/
                  </p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Authentication Database (Optional)</label>
                  <input
                    type="text"
                    value={formData.mongodb_auth_database}
                    onChange={(e) => setFormData({ ...formData, mongodb_auth_database: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    placeholder="admin"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    The database to authenticate against (default: admin)
                  </p>
                </div>
              </div>
            )}

            {/* Traditional Database Fields */}
            {!['supabase', 'excel', 'mongodb'].includes(formData.database_type) && (
              <>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Host</label>
                <input
                  type="text"
                  value={formData.host}
                  onChange={(e) => setFormData({ ...formData, host: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                  placeholder="localhost"
                  required={!['supabase', 'excel', 'mongodb'].includes(formData.database_type)}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Port</label>
                <input
                  type="number"
                  value={formData.port}
                  onChange={(e) => setFormData({ ...formData, port: parseInt(e.target.value) })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                  required={!['supabase', 'excel', 'mongodb'].includes(formData.database_type)}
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
                required={!['supabase', 'excel'].includes(formData.database_type)}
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
                required={!['supabase', 'excel'].includes(formData.database_type)}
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
                required={!['supabase', 'excel'].includes(formData.database_type)}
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
              </>
            )}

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