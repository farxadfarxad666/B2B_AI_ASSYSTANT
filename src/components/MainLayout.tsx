import React, { useState } from 'react';
import { Routes, Route, useNavigate, useLocation, Navigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import UserProfileModal from './UserProfileModal';
import { 
  ChartBarIcon, 
  ChatBubbleLeftRightIcon,
  ClockIcon,
  Cog6ToothIcon,
  CircleStackIcon,
  ArrowRightOnRectangleIcon,
  UserCircleIcon,
  SparklesIcon,
  ShieldCheckIcon
} from '@heroicons/react/24/outline';
import { 
  ChartBarIcon as ChartBarSolidIcon,
  ChatBubbleLeftRightIcon as ChatSolidIcon,
  ClockIcon as ClockSolidIcon,
  Cog6ToothIcon as CogSolidIcon,
  CircleStackIcon as DatabaseSolidIcon,
  ShieldCheckIcon as ShieldSolidIcon
} from '@heroicons/react/24/solid';

import Dashboard from './Dashboard';
import AIAssistant from './AIAssistant';
import MessageHistory from './MessageHistory';
import DataConnections from './DataConnections';
import { AdminRoute } from './AdminRoute';
import { AdminDashboard } from './admin/AdminDashboard';

const MainLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [isProfileModalOpen, setIsProfileModalOpen] = useState(false);

  const navigationItems = [
    { 
      id: 'dashboard', 
      label: 'Dashboard', 
      icon: ChartBarIcon, 
      solidIcon: ChartBarSolidIcon,
      path: '/dashboard'
    },
    { 
      id: 'assistant', 
      label: 'AI Assistant', 
      icon: ChatBubbleLeftRightIcon, 
      solidIcon: ChatSolidIcon,
      path: '/assistant'
    },
    { 
      id: 'history', 
      label: 'Query History', 
      icon: ClockIcon, 
      solidIcon: ClockSolidIcon,
      path: '/history'
    },
    { 
      id: 'connections', 
      label: 'Data Sources', 
      icon: CircleStackIcon, 
      solidIcon: DatabaseSolidIcon,
      path: '/connections'
    },
    { 
      id: 'settings', 
      label: 'Settings', 
      icon: Cog6ToothIcon, 
      solidIcon: CogSolidIcon,
      path: '/settings'
    },
  ];

  // Add admin navigation item if user is admin or super_admin
  const adminItems = (user?.role === 'admin' || user?.role === 'super_admin') ? [
    { 
      id: 'admin', 
      label: 'Admin Panel', 
      icon: ShieldCheckIcon, 
      solidIcon: ShieldSolidIcon,
      path: '/admin'
    }
  ] : [];

  const allNavigationItems = [...navigationItems, ...adminItems];

  const isActive = (path: string) => location.pathname === path;

  const handleLogout = async () => {
    setIsLoggingOut(true);
    try {
      await logout();
      navigate('/login');
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      setIsLoggingOut(false);
    }
  };

  const renderContent = () => (
    <Routes>
      <Route path="/dashboard" element={<Dashboard />} />
      <Route path="/assistant" element={<AIAssistant />} />
      <Route path="/history" element={<MessageHistory />} />
      <Route path="/connections" element={<DataConnections />} />
      <Route path="/settings" element={<SettingsPage />} />
      <Route path="/admin" element={
        <AdminRoute>
          <AdminDashboard />
        </AdminRoute>
      } />
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex">
      {/* Sidebar */}
      <div className="w-72 bg-white/80 backdrop-blur-xl border-r border-gray-200 shadow-xl">
        <div className="flex flex-col h-full">
          {/* Logo & Title */}
          <div className="p-6 border-b border-gray-200">
            <div className="flex items-center space-x-4">
              <div className="w-12 h-12 bg-gradient-to-r from-indigo-600 to-purple-600 rounded-2xl flex items-center justify-center shadow-lg">
                <SparklesIcon className="w-7 h-7 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-800">DataAnalyst AI</h1>
                <p className="text-sm text-gray-600">Intelligent Analytics Platform</p>
              </div>
            </div>
          </div>
          
          {/* Navigation */}
          <div className="flex-1 p-6">
            <nav className="space-y-2">
              {allNavigationItems.map((item) => {
                const Icon = isActive(item.path) ? item.solidIcon : item.icon;
                return (
                  <button
                    key={item.id}
                    onClick={() => navigate(item.path)}
                    className={`w-full flex items-center space-x-4 px-4 py-3 rounded-xl transition-all duration-200 group ${
                      isActive(item.path)
                        ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white shadow-lg transform scale-[1.02]'
                        : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                    }`}
                  >
                    <Icon className={`w-6 h-6 ${
                      isActive(item.path) 
                        ? 'text-white' 
                        : 'text-gray-500 group-hover:text-gray-700'
                    }`} />
                    <span className="font-medium text-sm">{item.label}</span>
                  </button>
                );
              })}
            </nav>
          </div>

          {/* User Profile & Logout */}
          <div className="p-6 border-t border-gray-200 bg-white/50">
            <div className="flex items-center space-x-3 mb-4">
              {/* Clickable Avatar */}
              <button
                onClick={() => setIsProfileModalOpen(true)}
                className="w-10 h-10 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full flex items-center justify-center hover:scale-105 transition-transform cursor-pointer"
                title="View Profile"
              >
                <UserCircleIcon className="w-6 h-6 text-white" />
              </button>
              
              {/* User Info */}
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-gray-800 truncate">
                  {user?.full_name || 'User'}
                </p>
                <p className="text-xs text-gray-500 truncate">{user?.email}</p>
                {/* Role Badge - Better aligned under username */}
                <div className="mt-1">
                  <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
                    user?.role === 'admin' || user?.role === 'super_admin'
                      ? 'bg-purple-100 text-purple-800'
                      : user?.role === 'analyst'
                      ? 'bg-blue-100 text-blue-800'
                      : 'bg-gray-100 text-gray-800'
                  }`}>
                    {user?.role?.charAt(0).toUpperCase() + user?.role?.slice(1)}
                  </span>
                </div>
              </div>
            </div>
            
            {/* Logout Button */}
            <button
              onClick={handleLogout}
              disabled={isLoggingOut}
              className="w-full flex items-center space-x-3 px-4 py-3 text-gray-700 hover:bg-red-50 hover:text-red-700 rounded-xl transition-all duration-200 group disabled:opacity-50"
            >
              <ArrowRightOnRectangleIcon className="w-5 h-5 text-gray-500 group-hover:text-red-500" />
              <span className="font-medium text-sm">
                {isLoggingOut ? 'Signing out...' : 'Sign out'}
              </span>
            </button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {renderContent()}
      </div>

      {/* User Profile Modal */}
      <UserProfileModal
        isOpen={isProfileModalOpen}
        onClose={() => setIsProfileModalOpen(false)}
        user={user}
      />
    </div>
  );
};

// Placeholder components for other pages
const DataSourcesPage: React.FC = () => (
  <div className="flex-1 flex items-center justify-center">
    <div className="text-center">
      <CircleStackIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
      <h2 className="text-2xl font-semibold text-gray-600">Data Sources</h2>
      <p className="text-gray-500 mt-2">Manage your database connections</p>
      <p className="text-sm text-gray-400 mt-4">Coming soon...</p>
    </div>
  </div>
);

const SettingsPage: React.FC = () => (
  <div className="flex-1 flex items-center justify-center">
    <div className="text-center">
      <Cog6ToothIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
      <h2 className="text-2xl font-semibold text-gray-600">Settings</h2>
      <p className="text-gray-500 mt-2">Configure your preferences</p>
      <p className="text-sm text-gray-400 mt-4">Coming soon...</p>
    </div>
  </div>
);

export default MainLayout;