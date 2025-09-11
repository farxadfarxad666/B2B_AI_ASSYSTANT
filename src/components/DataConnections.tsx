import React, { useState, useEffect, useRef } from 'react';
import { useLanguage } from '../contexts/LanguageContext';
import { useTheme } from '../contexts/ThemeContext';
import { 
  PlusIcon, 
  CircleStackIcon, 
  TrashIcon,
  EyeIcon,
  CheckCircleIcon,
  XCircleIcon,
  BoltIcon,
  CloudArrowUpIcon,
  DocumentArrowDownIcon,
  ServerIcon,
  WifiIcon,
  ShieldCheckIcon,
  CpuChipIcon,
  CubeIcon,
  SparklesIcon,
  ArrowTopRightOnSquareIcon,
  UserCircleIcon,
  KeyIcon
} from '@heroicons/react/24/outline';
import { connectionService, DatabaseConnection, CreateConnectionRequest } from '../services/connections';
import ConnectionTestModal from './ConnectionTestModal';
import DatabaseSchemaViewer from './DatabaseSchemaViewer';
import { Activity, Database, Server, Shield, Zap, Cloud, FileSpreadsheet, Layers } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from './ui/alert-dialog';
import { Input } from './ui/input';

const DataConnections: React.FC = () => {
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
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
  const [disconnectConfirmation, setDisconnectConfirmation] = useState<{
    isOpen: boolean;
    connection: DatabaseConnection | null;
  }>({ isOpen: false, connection: null });
  const [deleteNameConfirmation, setDeleteNameConfirmation] = useState('');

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
      alert(t('connections.errorInvalidConnectionData'));
      return;
    }

    // If the connection is active, show confirmation dialog
    if (connection.is_active) {
      setDisconnectConfirmation({
        isOpen: true,
        connection: connection
      });
    } else {
      // If the connection is inactive, enable it directly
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
        alert(`${t('connections.failedToToggleStatus')}: ${error.message || error}`);
      }
    }
  };

  const confirmDisconnect = async () => {
    if (!disconnectConfirmation.connection) return;
    
    try {
      const updated = await connectionService.toggleConnectionStatus(
        disconnectConfirmation.connection.id, 
        false
      );
      setConnections(prev => prev.map(conn => 
        conn.id === disconnectConfirmation.connection!.id ? updated : conn
      ));
      
      // Reload connections to get fresh data
      await loadConnections();
      setDisconnectConfirmation({ isOpen: false, connection: null });
    } catch (error: any) {
      console.error('Failed to toggle connection status:', error);
      alert(`Failed to toggle connection status: ${error.message || error}`);
      setDisconnectConfirmation({ isOpen: false, connection: null });
    }
  };

  const cancelDisconnect = () => {
    setDisconnectConfirmation({ isOpen: false, connection: null });
  };

  const handleDeleteConnection = async (connection: DatabaseConnection) => {
    setDeleteConfirmation({
      isOpen: true,
      connection: connection
    });
  };

  const confirmDelete = async () => {
    if (!deleteConfirmation.connection) return;
    
    if (deleteNameConfirmation !== deleteConfirmation.connection.name) {
      return; // Don't delete if name doesn't match
    }
    
    try {
      await connectionService.deleteConnection(deleteConfirmation.connection.id);
      setConnections(connections.filter(c => c.id !== deleteConfirmation.connection!.id));
      setDeleteConfirmation({ isOpen: false, connection: null });
      setDeleteNameConfirmation('');
    } catch (error) {
      console.error('Error deleting connection:', error);
      alert(t('connections.failedToDeleteConnection'));
    }
  };

  const cancelDelete = () => {
    setDeleteConfirmation({ isOpen: false, connection: null });
    setDeleteNameConfirmation('');
  };

  const getDatabaseIcon = (type: string, className?: string) => {
    const iconClass = className || "w-8 h-8";
    switch (type) {
      case 'postgresql':
        return (
          <div className="relative">
            <Database className={iconClass} />
            <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-blue-500 rounded-full border-2 border-white"></div>
          </div>
        );
      case 'mysql':
        return (
          <div className="relative">
            <Database className={iconClass} />
            <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-orange-500 rounded-full border-2 border-white"></div>
          </div>
        );
      case 'sqlite':
        return (
          <div className="relative">
            <Server className={iconClass} />
            <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-gray-500 rounded-full border-2 border-white"></div>
          </div>
        );
      case 'mongodb':
        return (
          <div className="relative">
            <Layers className={iconClass} />
            <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-emerald-500 rounded-full border-2 border-white"></div>
          </div>
        );
      case 'supabase':
        return (
          <div className="relative">
            <Cloud className={iconClass} />
            <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-gradient-to-r from-green-400 to-blue-500 rounded-full border-2 border-white"></div>
          </div>
        );
      case 'excel':
        return (
          <div className="relative">
            <FileSpreadsheet className={iconClass} />
            <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-green-600 rounded-full border-2 border-white"></div>
          </div>
        );
      default:
        return <Database className={iconClass} />;
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">{t('connections.loadingConnections')}</p>
        </div>
      </div>
    );
  }

  return (
    <div className={`flex-1 flex flex-col ${
      resolvedTheme === 'cosmic'
        ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20 relative overflow-hidden'
        : resolvedTheme === 'dark'
        ? 'bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900'
        : 'bg-gradient-to-br from-slate-50 to-blue-50'
    }`}>
      {/* Cosmic Background Effects */}
      {resolvedTheme === 'cosmic' && (
        <>
          <div className="absolute inset-0 bg-gradient-to-r from-purple-500/5 via-transparent to-cyan-500/5 animate-pulse"></div>
          <div className="absolute top-0 left-1/4 w-96 h-96 bg-purple-500/10 rounded-full blur-3xl animate-float"></div>
          <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl animate-float" style={{animationDelay: '2s'}}></div>
          <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-64 h-64 bg-indigo-500/5 rounded-full blur-2xl animate-pulse" style={{animationDelay: '4s'}}></div>
        </>
      )}
      {/* Header */}
      <div className={`backdrop-blur-sm border-b shadow-sm px-8 py-6 relative z-10 ${
        resolvedTheme === 'cosmic'
          ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
          : resolvedTheme === 'dark'
          ? 'bg-gray-900/90 border-gray-600 shadow-2xl'
          : 'bg-white/90 border-gray-200'
      }`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className={`w-12 h-12 rounded-xl flex items-center justify-center shadow-md ${
              resolvedTheme === 'cosmic'
                ? 'bg-gradient-to-br from-blue-500 to-indigo-600 cosmic-glow cosmic-pulse-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gradient-to-br from-gray-700 to-gray-600'
                : 'bg-gradient-to-br from-blue-500 to-indigo-600'
            }`}>
              <Database className={`w-7 h-7 ${
                resolvedTheme === 'cosmic'
                  ? 'text-white cosmic-text-glow'
                  : 'text-white'
              }`} />
            </div>
            <div>
              <h1 className={`text-2xl font-bold ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200 cosmic-text-glow'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-100'
                  : 'text-gray-900'
              }`}>{t('connections.dataSources')}</h1>
              <p className={`text-sm mt-0.5 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-300'
                  : 'text-gray-600'
              }`}>{t('connections.subtitle')}</p>
            </div>
          </div>
          
          <Button
            onClick={() => setShowCreateModal(true)}
            variant="default"
            className={`shadow-sm transition-all duration-300 ${
              resolvedTheme === 'cosmic'
                ? 'cosmic-button cosmic-button-glow bg-gradient-to-r from-cyan-500 to-purple-600 text-white hover:from-cyan-400 hover:to-purple-500 hover:scale-105 hover:shadow-2xl hover:shadow-cyan-500/25'
                : resolvedTheme === 'dark'
                ? 'bg-gradient-to-r from-gray-700 to-gray-600 text-gray-100 hover:from-gray-600 hover:to-gray-500 border border-gray-500 hover:scale-105'
                : 'bg-blue-600 hover:bg-blue-700 text-white hover:scale-105'
            }`}
          >
            <PlusIcon className={`w-4 h-4 mr-2 ${
              resolvedTheme === 'cosmic'
                ? 'cosmic-text-glow'
                : ''
            }`} />
            {t('connections.addConnection')}
          </Button>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 p-8 relative z-10">
        <div className="max-w-7xl mx-auto">
          {connections.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-20">
              <div className={`backdrop-blur-sm rounded-full p-6 shadow-sm mb-6 ${
                resolvedTheme === 'cosmic'
                  ? 'bg-black/30 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gray-800/80'
                  : 'bg-white/80'
              }`}>
                <Database className={`w-16 h-16 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-400 cosmic-text-glow'
                    : resolvedTheme === 'dark'
                    ? 'text-indigo-400'
                    : 'text-indigo-600'
                }`} />
              </div>
              <h3 className={`text-xl font-bold mb-2 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200 cosmic-text-glow'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-100'
                  : 'text-gray-900'
              }`}>{t('connections.noDataSourcesConnected')}</h3>
              <p className={`mb-6 text-center max-w-md ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-300'
                  : 'text-gray-600'
              }`}>
                {t('connections.noDataSourcesDescription')}
              </p>
              <Button
                onClick={() => setShowCreateModal(true)}
                size="lg"
                className={`shadow-sm transition-all duration-300 ${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-button cosmic-button-glow bg-gradient-to-r from-cyan-500 to-purple-600 text-white hover:from-cyan-400 hover:to-purple-500 hover:scale-105 hover:shadow-2xl hover:shadow-cyan-500/25'
                    : resolvedTheme === 'dark'
                    ? 'bg-gradient-to-r from-gray-700 to-gray-600 text-gray-100 hover:from-gray-600 hover:to-gray-500 border border-gray-500 hover:scale-105'
                    : 'bg-blue-600 hover:bg-blue-700 text-white hover:scale-105'
                }`}
              >
                <PlusIcon className={`w-5 h-5 mr-2 ${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-text-glow'
                    : ''
                }`} />
                {t('connections.connectFirstDatabase')}
              </Button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
              {connections.map((connection) => (
                <Card key={connection.id} className={`relative hover:shadow-xl transition-all duration-300 hover:scale-[1.02] border-0 overflow-hidden group flex flex-col h-full ${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-card cosmic-glow hover:cosmic-pulse-glow'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800/90 border-gray-700 hover:bg-gray-700/90'
                    : 'bg-white'
                }`}>
                  {/* Gradient Background */}
                  <div className={`absolute inset-0 ${
                    resolvedTheme === 'cosmic'
                      ? 'bg-gradient-to-br from-black/40 via-purple-900/20 to-cyan-900/20'
                      : resolvedTheme === 'dark'
                      ? 'bg-gradient-to-br from-gray-800/90 via-gray-700/50 to-transparent'
                      : 'bg-gradient-to-br from-white via-gray-50/50 to-transparent'
                  } opacity-90`} />
                  
                  {/* Status indicator */}
                  <div className={`absolute top-0 left-0 right-0 h-1.5 ${
                    connection.is_active 
                      ? resolvedTheme === 'cosmic'
                        ? 'bg-gradient-to-r from-emerald-400 via-green-500 to-teal-500 animate-pulse cosmic-glow'
                        : 'bg-gradient-to-r from-emerald-400 via-green-500 to-teal-500 animate-pulse'
                      : resolvedTheme === 'cosmic'
                        ? 'bg-gradient-to-r from-gray-400 to-gray-500'
                        : 'bg-gradient-to-r from-gray-400 to-gray-500'
                  }`} />
                  <CardHeader className="pb-4 relative z-10">
                    <div className="flex items-start justify-between">
                      <div className="flex items-center space-x-3">
                        <div className={`w-12 h-12 rounded-xl flex items-center justify-center shadow-lg transform group-hover:rotate-3 transition-transform duration-300 ${
                          connection.database_type === 'postgresql' 
                            ? resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-br from-blue-400 to-blue-600 shadow-blue-200 cosmic-glow cosmic-pulse-glow'
                              : 'bg-gradient-to-br from-blue-400 to-blue-600 shadow-blue-200'
                            : connection.database_type === 'mysql'
                            ? resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-br from-orange-400 to-orange-600 shadow-orange-200 cosmic-glow cosmic-pulse-glow'
                              : 'bg-gradient-to-br from-orange-400 to-orange-600 shadow-orange-200'
                            : connection.database_type === 'sqlite'
                            ? resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-br from-gray-400 to-gray-600 shadow-gray-200 cosmic-glow cosmic-pulse-glow'
                              : 'bg-gradient-to-br from-gray-400 to-gray-600 shadow-gray-200'
                            : connection.database_type === 'supabase'
                            ? resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-br from-emerald-400 via-teal-500 to-cyan-600 shadow-teal-200 cosmic-glow cosmic-pulse-glow'
                              : 'bg-gradient-to-br from-emerald-400 via-teal-500 to-cyan-600 shadow-teal-200'
                            : connection.database_type === 'mongodb'
                            ? resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-br from-green-400 to-emerald-600 shadow-green-200 cosmic-glow cosmic-pulse-glow'
                              : 'bg-gradient-to-br from-green-400 to-emerald-600 shadow-green-200'
                            : connection.database_type === 'excel'
                            ? resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-br from-green-500 to-green-700 shadow-green-200 cosmic-glow cosmic-pulse-glow'
                              : 'bg-gradient-to-br from-green-500 to-green-700 shadow-green-200'
                            : resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-br from-purple-400 to-purple-600 shadow-purple-200 cosmic-glow cosmic-pulse-glow'
                              : 'bg-gradient-to-br from-purple-400 to-purple-600 shadow-purple-200'
                        }`}>
                          {getDatabaseIcon(connection.database_type, `w-6 h-6 ${
                            resolvedTheme === 'cosmic'
                              ? 'text-white cosmic-text-glow'
                              : 'text-white'
                          }`)}
                        </div>
                        <div className="min-w-0 flex-1">
                          <CardTitle className={`text-lg truncate ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-200 cosmic-text-glow'
                              : resolvedTheme === 'dark'
                              ? 'text-gray-100'
                              : 'text-gray-900'
                          }`}>{connection.name}</CardTitle>
                          <div className="flex items-center gap-2 mt-2">
                            <Badge className={`${
                              connection.database_type === 'postgresql' 
                                ? 'bg-gradient-to-r from-blue-500 to-blue-600 text-white border-0' 
                                : connection.database_type === 'mysql' 
                                ? 'bg-gradient-to-r from-orange-500 to-orange-600 text-white border-0'
                                : connection.database_type === 'supabase'
                                ? 'bg-gradient-to-r from-teal-500 to-cyan-600 text-white border-0'
                                : connection.database_type === 'mongodb'
                                ? 'bg-gradient-to-r from-green-500 to-emerald-600 text-white border-0'
                                : 'bg-gradient-to-r from-gray-500 to-gray-600 text-white border-0'
                            } shadow-sm`}>
                              {connection.database_type.toUpperCase()}
                            </Badge>
                            <Badge className={`${
                              connection.is_active 
                                ? 'bg-gradient-to-r from-green-500 to-emerald-500 text-white border-0 animate-pulse' 
                                : 'bg-gradient-to-r from-gray-400 to-gray-500 text-white border-0'
                            } shadow-sm`}>
                              {connection.is_active ? (
                                <><WifiIcon className="w-3 h-3 mr-1" /> {t('connections.connected')}</>
                              ) : (
                                <>{t('connections.disconnected')}</>
                              )}
                            </Badge>
                          </div>
                        </div>
                      </div>
                    </div>
                  </CardHeader>

                  <CardContent className="pt-0 relative z-10 flex-grow flex flex-col">
                    {/* Connection Details */}
                    <div className="bg-gradient-to-br from-gray-50/80 to-blue-50/30 backdrop-blur-sm rounded-xl p-4 mb-4 border border-gray-100/50 shadow-sm">
                      <div className="grid grid-cols-1 gap-3">
                        {connection.database_type === 'supabase' ? (
                          <>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-100 to-cyan-100 flex items-center justify-center shadow-sm">
                                <CloudArrowUpIcon className="w-4 h-4 text-blue-700" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{t('connections.projectUrl')}</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.supabase_url || t('connections.apiKeyConnection')}
                                </p>
                              </div>
                            </div>
                          </>
                        ) : connection.database_type === 'mongodb' ? (
                          <>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-100 to-green-100 flex items-center justify-center shadow-sm">
                                <CircleStackIcon className="w-4 h-4 text-emerald-700" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{t('connections.connectionString')}</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.mongodb_connection_string ? 
                                    connection.mongodb_connection_string.replace(/\/\/([^:]+):([^@]+)@/, '//***:***@') 
                                    : t('connections.mongodbConnection')}
                                </p>
                              </div>
                            </div>
                            {connection.mongodb_auth_database && (
                              <div className="flex items-center space-x-3">
                                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-100 to-blue-100 flex items-center justify-center shadow-sm">
                                  <svg className="w-4 h-4 text-indigo-700" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                                  </svg>
                                </div>
                                <div className="flex-1 min-w-0">
                                  <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{t('connections.authDatabase')}</p>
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
                              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-100 to-emerald-100 flex items-center justify-center shadow-sm">
                                <DocumentArrowDownIcon className="w-4 h-4 text-green-700" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{t('connections.fileName')}</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.excel_file_name || t('connections.excelFile')}
                                </p>
                              </div>
                            </div>
                            {connection.excel_file_size && (
                              <div className="flex items-center space-x-3">
                                <div className="w-8 h-8 rounded-lg bg-blue-100 flex items-center justify-center">
                                  <CircleStackIcon className="w-4 h-4 text-blue-600" />
                                </div>
                                <div className="flex-1 min-w-0">
                                  <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{t('connections.fileSize')}</p>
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
                              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-100 to-cyan-100 flex items-center justify-center shadow-sm">
                                <CircleStackIcon className="w-4 h-4 text-blue-700" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{t('connections.host')}</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.host || 'localhost'}:{connection.port || '5432'}
                                </p>
                              </div>
                            </div>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-100 to-green-100 flex items-center justify-center shadow-sm">
                                <CircleStackIcon className="w-4 h-4 text-emerald-700" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{t('connections.database')}</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.database_name || 'N/A'}
                                </p>
                              </div>
                            </div>
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-100 to-pink-100 flex items-center justify-center shadow-sm">
                                <svg className="w-4 h-4 text-purple-700" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                                </svg>
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{t('connections.user')}</p>
                                <p className="text-sm font-semibold text-gray-900 truncate">
                                  {connection.username || 'N/A'}
                                </p>
                              </div>
                            </div>
                          </>
                        )}
                      </div>
                    </div>
                    
                    {connection.last_scan_at && (
                      <div className="pt-2 border-t border-gray-200">
                        <p className="text-xs text-gray-500">
                          {t('connections.lastScan')}: {new Date(connection.last_scan_at).toLocaleDateString()}
                        </p>
                      </div>
                    )}

                    {/* Spacer to push buttons to bottom */}
                    <div className="flex-grow"></div>

                    {/* Action Buttons */}
                    <div className="flex items-center justify-between gap-2 mt-4">
                      <div className="flex items-center gap-2">
                        <Button
                          onClick={() => handleTestConnection(connection)}
                          disabled={testingConnection === connection.id}
                          size="sm"
                          className={`border-0 shadow-md hover:shadow-lg transform hover:scale-105 transition-all duration-200 ${
                            resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-r from-emerald-400 to-green-500 hover:from-emerald-300 hover:to-green-400 text-white cosmic-button-glow hover:shadow-emerald-500/50'
                              : resolvedTheme === 'dark'
                              ? 'bg-gradient-to-r from-emerald-600 to-green-700 hover:from-emerald-500 hover:to-green-600 text-white border border-emerald-500/30'
                              : 'bg-gradient-to-r from-green-500 to-emerald-600 hover:from-green-600 hover:to-emerald-700 text-white'
                          }`}
                        >
                          {testingConnection === connection.id ? (
                            <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                          ) : (
                            <Zap className="w-4 h-4" />
                          )}
                          <span className="ml-1 font-medium">{t('connections.test')}</span>
                        </Button>

                        <Button
                          onClick={() => handleViewConnection(connection)}
                          size="sm"
                          className={`border-0 shadow-md hover:shadow-lg transform hover:scale-105 transition-all duration-200 ${
                            resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-r from-cyan-400 to-blue-500 hover:from-cyan-300 hover:to-blue-400 text-white cosmic-button-glow hover:shadow-cyan-500/50'
                              : resolvedTheme === 'dark'
                              ? 'bg-gradient-to-r from-blue-600 to-indigo-700 hover:from-blue-500 hover:to-indigo-600 text-white border border-blue-500/30'
                              : 'bg-gradient-to-r from-blue-500 to-indigo-600 hover:from-blue-600 hover:to-indigo-700 text-white'
                          }`}
                        >
                          <Layers className="w-4 h-4 mr-1" />
                          <span className="font-medium">{t('connections.explore')}</span>
                        </Button>
                      
                        {connection.database_type === 'excel' && (
                          <Button
                            onClick={() => connectionService.downloadExcelFile(connection.id)}
                            size="sm"
                            className={`border-0 shadow-md hover:shadow-lg transform hover:scale-105 transition-all duration-200 ${
                              resolvedTheme === 'cosmic'
                                ? 'bg-gradient-to-r from-teal-400 to-emerald-500 hover:from-teal-300 hover:to-emerald-400 text-white cosmic-button-glow hover:shadow-teal-500/50'
                                : resolvedTheme === 'dark'
                                ? 'bg-gradient-to-r from-teal-600 to-emerald-700 hover:from-teal-500 hover:to-emerald-600 text-white border border-teal-500/30'
                                : 'bg-gradient-to-r from-emerald-500 to-green-600 hover:from-emerald-600 hover:to-green-700 text-white'
                            }`}
                          >
                            <DocumentArrowDownIcon className="w-4 h-4 mr-1" />
                            <span className="font-medium">{t('connections.download')}</span>
                          </Button>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        <Button
                          onClick={() => handleToggleStatus(connection)}
                          size="icon"
                          className={`h-8 w-8 border-0 shadow-md hover:shadow-lg transform hover:scale-110 transition-all duration-200 ${
                            connection.is_active 
                              ? resolvedTheme === 'cosmic'
                                ? 'bg-gradient-to-r from-red-400 to-rose-500 hover:from-red-300 hover:to-rose-400 text-white cosmic-button-glow hover:shadow-red-500/50'
                                : resolvedTheme === 'dark'
                                ? 'bg-gradient-to-r from-red-600 to-rose-700 hover:from-red-500 hover:to-rose-600 text-white border border-red-500/30'
                                : 'bg-gradient-to-r from-red-500 to-rose-600 hover:from-red-600 hover:to-rose-700 text-white'
                              : resolvedTheme === 'cosmic'
                                ? 'bg-gradient-to-r from-emerald-400 to-green-500 hover:from-emerald-300 hover:to-green-400 text-white cosmic-button-glow hover:shadow-emerald-500/50'
                                : resolvedTheme === 'dark'
                                ? 'bg-gradient-to-r from-emerald-600 to-green-700 hover:from-emerald-500 hover:to-green-600 text-white border border-emerald-500/30'
                                : 'bg-gradient-to-r from-green-500 to-emerald-600 hover:from-green-600 hover:to-emerald-700 text-white'
                          }`}
                          title={connection.is_active ? t('connections.disableConnection') : t('connections.enableConnection')}
                        >
                          {connection.is_active ? (
                            <XCircleIcon className="w-4 h-4" />
                          ) : (
                            <CheckCircleIcon className="w-4 h-4" />
                          )}
                        </Button>

                        <Button
                          onClick={() => handleDeleteConnection(connection)}
                          size="icon"
                          className={`h-8 w-8 border-0 shadow-md hover:shadow-lg transform hover:scale-110 transition-all duration-200 ${
                            resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-r from-red-400 to-rose-500 hover:from-red-300 hover:to-rose-400 text-white cosmic-button-glow hover:shadow-red-500/50'
                              : resolvedTheme === 'dark'
                              ? 'bg-gradient-to-r from-red-600 to-rose-700 hover:from-red-500 hover:to-rose-600 text-white border border-red-500/30'
                              : 'bg-gradient-to-r from-gray-100 to-gray-200 hover:from-red-100 hover:to-red-200 text-gray-600 hover:text-red-600'
                          }`}
                          title={t('connections.deleteConnection')}
                        >
                          <TrashIcon className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>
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

      {/* Delete Confirmation Dialog with AWS-style name confirmation */}
      <AlertDialog open={deleteConfirmation.isOpen} onOpenChange={(open) => !open && cancelDelete()}>
        <AlertDialogContent className="max-w-md">
          <AlertDialogHeader>
            <AlertDialogTitle className="text-xl font-semibold text-gray-900">
              {t('connections.permanentlyDeleteConnection')}
            </AlertDialogTitle>
            <AlertDialogDescription className="space-y-3 pt-2">
              <div className="bg-red-50 border border-red-200 rounded-lg p-3">
                <p className="text-sm font-medium text-red-900">
                  ⚠️ {t('connections.warningCannotBeUndone')}
                </p>
              </div>
              
              <p className="text-base text-gray-700">
                {t('connections.aboutToDeleteConnection')}:
              </p>
              
              <div className="bg-gray-100 border border-gray-300 rounded-lg p-3">
                <p className="font-semibold text-gray-900 text-center">
                  {deleteConfirmation.connection?.name}
                </p>
              </div>
              
              <div className="bg-gray-50 border border-gray-200 rounded-lg p-3 space-y-2">
                <p className="text-sm font-medium text-gray-700">
                  {t('connections.thisWillPermanently')}:
                </p>
                <ul className="text-sm text-gray-600 space-y-1 ml-4">
                  <li>• {t('connections.deleteAllConfigurations')}</li>
                  <li>• {t('connections.removeAllSavedQueries')}</li>
                  <li>• {t('connections.clearAllCachedMetadata')}</li>
                  <li>• {t('connections.removeAccessForAllUsers')}</li>
                </ul>
              </div>
              
              <div className="space-y-2 pt-2">
                <p className="text-sm font-medium text-gray-700">
                  {t('connections.toConfirmDeletion')}:
                </p>
                <p className="text-sm font-mono bg-gray-100 px-2 py-1 rounded text-center text-gray-800">
                  {deleteConfirmation.connection?.name}
                </p>
                <Input
                  type="text"
                  placeholder={t('connections.typeConnectionNameToConfirm')}
                  value={deleteNameConfirmation}
                  onChange={(e) => setDeleteNameConfirmation(e.target.value)}
                  className="w-full"
                />
              </div>
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter className="flex flex-row justify-between sm:justify-between mt-6">
            <AlertDialogCancel 
              onClick={cancelDelete}
              className="mr-auto"
            >
              {t('common.cancel')}
            </AlertDialogCancel>
            <AlertDialogAction 
              onClick={confirmDelete}
              disabled={deleteNameConfirmation !== deleteConfirmation.connection?.name}
              className="bg-red-600 hover:bg-red-700 text-white ml-auto disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {t('connections.deleteConnection')}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Disconnect Confirmation Dialog */}
      <AlertDialog open={disconnectConfirmation.isOpen} onOpenChange={(open) => !open && cancelDisconnect()}>
        <AlertDialogContent className="max-w-md">
          <AlertDialogHeader>
            <AlertDialogTitle className="text-xl font-semibold text-gray-900">
              {t('connections.disconnectDatabaseConnection')}
            </AlertDialogTitle>
            <AlertDialogDescription className="space-y-3 pt-2">
              <p className="text-base text-gray-700">
                {t('connections.aboutToDisconnectConnection')}:
              </p>
              <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
                <p className="font-semibold text-amber-900 text-center">
                  {disconnectConfirmation.connection?.name}
                </p>
              </div>
              <div className="bg-gray-50 border border-gray-200 rounded-lg p-3 space-y-2">
                <p className="text-sm text-gray-600">
                  <span className="font-medium">⚠️ {t('connections.thisActionWill')}:</span>
                </p>
                <ul className="text-sm text-gray-600 space-y-1 ml-4">
                  <li>• {t('connections.temporarilyDisableQueries')}</li>
                  <li>• {t('connections.stopRealtimeAnalytics')}</li>
                  <li>• {t('connections.preventAccessToTables')}</li>
                </ul>
              </div>
              <p className="text-sm text-gray-500 italic">
                {t('connections.canReconnectAnytime')}
              </p>
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter className="flex flex-row justify-between sm:justify-between mt-6">
            <AlertDialogCancel 
              onClick={cancelDisconnect}
              className="mr-auto"
            >
              {t('common.cancel')}
            </AlertDialogCancel>
            <AlertDialogAction 
              onClick={confirmDisconnect}
              className="bg-amber-600 hover:bg-amber-700 text-white ml-auto"
            >
              {t('connections.disconnect')}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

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
  const { t } = useLanguage();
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
      setError(t('connections.pleaseUploadValidExcel'));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    
    // Validate based on connection type
    if (!formData.name) {
      setError(t('connections.connectionNameRequired'));
      return;
    }
    
    if (formData.database_type === 'supabase') {
      if (!formData.supabase_url) {
        setError(t('connections.supabaseUrlRequired'));
        return;
      }
      if (!formData.supabase_key) {
        setError(t('connections.databasePasswordRequired'));
        return;
      }
    } else if (formData.database_type === 'excel') {
      if (!formData.excel_file) {
        setError(t('connections.excelFileRequired'));
        return;
      }
    } else if (formData.database_type === 'mongodb') {
      if (!formData.mongodb_connection_string) {
        setError(t('connections.mongoConnectionStringRequired'));
        return;
      }
    } else {
      if (!formData.host || !formData.database_name || !formData.username || !formData.password) {
        setError(t('connections.allFieldsRequired'));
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
      let errorMessage = t('connections.failedToCreateConnection');
      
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
            <h2 className="text-xl font-semibold">{t('connections.addDataConnection')}</h2>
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
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.connectionName')}</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder={t('connections.myDatabase')}
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.databaseType')}</label>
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
                <optgroup label={t('connections.traditionalDatabases')}>
                  <option value="postgresql">PostgreSQL</option>
                  <option value="mysql">MySQL</option>
                  <option value="sqlite">SQLite</option>
                  <option value="mssql">SQL Server</option>
                  <option value="oracle">Oracle</option>
                </optgroup>
                <optgroup label={t('connections.nosqlDatabases')}>
                  <option value="mongodb">MongoDB</option>
                </optgroup>
                <optgroup label={t('connections.cloudServices')}>
                  <option value="supabase">Supabase</option>
                </optgroup>
                <optgroup label={t('connections.fileBased')}>
                  <option value="excel">{t('connections.excelFile')}</option>
                </optgroup>
              </select>
            </div>

            {/* Supabase Connection Options */}
            {formData.database_type === 'supabase' && (
              <div className="space-y-4 p-4 bg-blue-50 rounded-lg">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.supabaseProjectUrl')}</label>
                  <input
                    type="text"
                    value={formData.supabase_url}
                    onChange={(e) => setFormData({ ...formData, supabase_url: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    placeholder="https://your-project.supabase.co"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    {t('connections.findProjectUrlHint')}
                  </p>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    {t('connections.databasePassword')} <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="password"
                    value={formData.supabase_key}
                    onChange={(e) => setFormData({ ...formData, supabase_key: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    placeholder={t('connections.yourSupabasePassword')}
                    required
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    {t('connections.getPasswordHint')}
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
                    {selectedFileName || t('connections.clickToUpload')}
                  </p>
                  <p className="text-xs text-gray-500">{t('connections.excelFilesUpTo10MB')}</p>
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
                      {t('connections.remove')}
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* MongoDB Connection Options */}
            {formData.database_type === 'mongodb' && (
              <div className="space-y-4 p-4 bg-emerald-50 rounded-lg">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.mongoConnectionString')}</label>
                  <input
                    type="text"
                    value={formData.mongodb_connection_string}
                    onChange={(e) => setFormData({ ...formData, mongodb_connection_string: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    placeholder="mongodb://username:password@host:port/database"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    {t('connections.mongoConnectionExample')}
                  </p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.authDatabaseOptional')}</label>
                  <input
                    type="text"
                    value={formData.mongodb_auth_database}
                    onChange={(e) => setFormData({ ...formData, mongodb_auth_database: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    placeholder="admin"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    {t('connections.authDatabaseHint')}
                  </p>
                </div>
              </div>
            )}

            {/* Traditional Database Fields */}
            {!['supabase', 'excel', 'mongodb'].includes(formData.database_type) && (
              <>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.host')}</label>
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
                <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.port')}</label>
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
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.databaseName')}</label>
              <input
                type="text"
                value={formData.database_name}
                onChange={(e) => setFormData({ ...formData, database_name: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder={t('connections.myDatabasePlaceholder')}
                required={!['supabase', 'excel'].includes(formData.database_type)}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.username')}</label>
              <input
                type="text"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder={t('connections.usernamePlaceholder')}
                required={!['supabase', 'excel'].includes(formData.database_type)}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('connections.password')}</label>
              <input
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder={t('connections.passwordPlaceholder')}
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
                {t('connections.enableSSL')}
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
                {t('common.cancel')}
              </button>
              <button
                type="submit"
                disabled={loading}
                className="flex-1 px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-indigo-600 to-purple-600 rounded-lg hover:from-indigo-700 hover:to-purple-700 transition-all duration-200 disabled:opacity-50"
              >
                {loading ? t('connections.creating') : t('connections.createConnection')}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};


export default DataConnections;