import React, { useState } from 'react';
import { Routes, Route, useNavigate, useLocation, Navigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';
import { useTheme, Theme } from '../contexts/ThemeContext';
import UserProfileModal from './UserProfileModal';
import { Toaster } from 'sonner';
import { 
  ChartBarIcon, 
  ChatBubbleLeftRightIcon,
  ClockIcon,
  Cog6ToothIcon,
  CircleStackIcon,
  ArrowRightOnRectangleIcon,
  UserCircleIcon,
  SparklesIcon,
  ShieldCheckIcon,
  SunIcon,
  MoonIcon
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
import ModernDashboard from './ModernDashboard';
import AIAssistant from './AIAssistant';
import DataConnections from './DataConnections';
import { AdminRoute } from './AdminRoute';
import { AdminDashboard } from './admin/AdminDashboard';
import QueryHistory from '../pages/QueryHistory';
import QueryDetail from '../pages/QueryDetail';
import Settings from '../pages/Settings';

const MainLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const { t } = useLanguage();
  const { theme, setTheme, resolvedTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [isProfileModalOpen, setIsProfileModalOpen] = useState(false);

  const navigationItems = [
    { 
      id: 'dashboard', 
      label: t('dashboard.title'), 
      icon: ChartBarIcon, 
      solidIcon: ChartBarSolidIcon,
      path: '/dashboard'
    },
    { 
      id: 'assistant', 
      label: t('query.title'), 
      icon: ChatBubbleLeftRightIcon, 
      solidIcon: ChatSolidIcon,
      path: '/assistant'
    },
    { 
      id: 'history', 
      label: t('query.history'), 
      icon: ClockIcon, 
      solidIcon: ClockSolidIcon,
      path: '/history'
    },
    { 
      id: 'connections', 
      label: t('connections.title'), 
      icon: CircleStackIcon, 
      solidIcon: DatabaseSolidIcon,
      path: '/connections'
    },
    { 
      id: 'settings', 
      label: t('settings.title'), 
      icon: Cog6ToothIcon, 
      solidIcon: CogSolidIcon,
      path: '/settings'
    },
  ];

  // Add admin navigation item if user is admin or super_admin
  const adminItems = (user?.role === 'admin' || user?.role === 'super_admin') ? [
    { 
      id: 'admin', 
      label: t('admin.panel'), 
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
      <Route path="/dashboard" element={<ModernDashboard />} />
      <Route path="/dashboard-classic" element={<Dashboard />} />
      <Route path="/assistant" element={<AIAssistant />} />
      <Route path="/history" element={<QueryHistory />} />
      <Route path="/queries" element={<QueryHistory />} />
      <Route path="/query/:id" element={<QueryDetail />} />
      <Route path="/connections" element={<DataConnections />} />
      <Route path="/settings" element={<Settings />} />
      <Route path="/admin" element={
        <AdminRoute>
          <AdminDashboard />
        </AdminRoute>
      } />
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );

  return (
    <>
      <div className={`min-h-screen flex ${
        resolvedTheme === 'cosmic' 
          ? 'bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900' 
          : resolvedTheme === 'dark'
          ? 'bg-background'
          : 'bg-background'
      }`}>
        {/* Sidebar */}
        <div className={`w-72 backdrop-blur-xl border-r shadow-xl ${
          resolvedTheme === 'cosmic'
            ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-background/80 border-border'
            : 'bg-background/80 border-border'
        }`}>
          <div className="flex flex-col h-full">
            {/* Logo & Title */}
            <div className={`p-6 border-b ${
              resolvedTheme === 'cosmic'
                ? 'border-cyan-500/30'
                : 'border-border'
            }`}>
              <div className="flex items-center space-x-4">
                <div className={`w-12 h-12 rounded-2xl flex items-center justify-center shadow-lg ${
                  resolvedTheme === 'cosmic'
                    ? 'bg-gradient-to-r from-cyan-400 to-pink-400 cosmic-pulse'
                    : resolvedTheme === 'dark'
                    ? 'bg-gradient-to-r from-indigo-500 to-purple-500'
                    : 'bg-gradient-to-r from-indigo-600 to-purple-600'
                }`}>
                  <SparklesIcon className="w-7 h-7 text-white" />
                </div>
                <div>
                  <h1 className={`text-xl font-bold ${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-text'
                      : resolvedTheme === 'dark'
                      ? 'text-white'
                      : 'text-gray-800'
                  }`}>DataAnalyst AI</h1>
                  <p className={`text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-300'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-300'
                      : 'text-gray-600'
                  }`}>Intelligent Analytics Platform</p>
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
                          : resolvedTheme === 'cosmic'
                          ? 'text-cyan-300 hover:bg-cyan-500/20 hover:text-cyan-200'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-300 hover:bg-gray-700 hover:text-white'
                          : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                      }`}
                    >
                      <Icon className={`w-6 h-6 ${
                        isActive(item.path) 
                          ? 'text-white' 
                          : resolvedTheme === 'cosmic'
                          ? 'text-cyan-400 group-hover:text-cyan-300'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-400 group-hover:text-gray-300'
                          : 'text-gray-500 group-hover:text-gray-700'
                      }`} />
                      <span className="font-medium text-sm">{item.label}</span>
                    </button>
                  );
                })}
              </nav>
            </div>

            {/* User Profile & Logout */}
            <div className={`p-6 border-t ${
              resolvedTheme === 'cosmic'
                ? 'border-cyan-500/30 bg-black/20'
                : 'border-border bg-muted/50'
            }`}>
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
                  <p className={`text-sm font-medium truncate ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-300'
                      : resolvedTheme === 'dark'
                      ? 'text-white'
                      : 'text-gray-800'
                  }`}>
                    {user?.full_name || 'User'}
                  </p>
                  <p className={`text-xs truncate ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-300'
                      : 'text-gray-500'
                  }`}>{user?.email}</p>
                  {/* Role Badge - Better aligned under username */}
                  <div className="mt-1">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
                      user?.role === 'admin' || user?.role === 'super_admin'
                        ? resolvedTheme === 'cosmic'
                          ? 'bg-purple-900/30 text-purple-200 border border-purple-500/30'
                          : resolvedTheme === 'dark'
                          ? 'bg-purple-900/30 text-purple-200 border border-purple-500/30'
                          : 'bg-purple-100 text-purple-800'
                        : user?.role === 'analyst'
                        ? resolvedTheme === 'cosmic'
                          ? 'bg-blue-900/30 text-blue-200 border border-blue-500/30'
                          : resolvedTheme === 'dark'
                          ? 'bg-blue-900/30 text-blue-200 border border-blue-500/30'
                          : 'bg-blue-100 text-blue-800'
                        : resolvedTheme === 'cosmic'
                        ? 'bg-gray-900/30 text-gray-200 border border-gray-500/30'
                        : resolvedTheme === 'dark'
                        ? 'bg-gray-800/50 text-gray-200 border border-gray-600'
                        : 'bg-gray-100 text-gray-800'
                    }`}>
                      {user?.role ? user.role.charAt(0).toUpperCase() + user.role.slice(1) : 'User'}
                    </span>
                  </div>
                </div>
              </div>
              
              {/* Theme Toggle Button */}
              <div className="mb-4">
                <button
                  onClick={() => {
                    const themes = ['light', 'dark', 'cosmic'];
                    const currentIndex = themes.indexOf(theme);
                    const nextIndex = (currentIndex + 1) % themes.length;
                    setTheme(themes[nextIndex] as Theme);
                  }}
                  className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl transition-all duration-200 group ${
                    resolvedTheme === 'cosmic'
                      ? 'bg-cyan-500/20 text-cyan-300 hover:bg-cyan-500/30 cosmic-glow'
                      : 'bg-muted text-muted-foreground hover:bg-muted/80'
                  }`}
                  title="Toggle Theme"
                >
                  {resolvedTheme === 'light' && <SunIcon className="w-5 h-5" />}
                  {resolvedTheme === 'dark' && <MoonIcon className="w-5 h-5" />}
                  {resolvedTheme === 'cosmic' && <SparklesIcon className="w-5 h-5" />}
                  <span className="font-medium text-sm">
                    {resolvedTheme === 'light' && 'Light Theme'}
                    {resolvedTheme === 'dark' && 'Dark Theme'}
                    {resolvedTheme === 'cosmic' && 'Cosmic Theme'}
                  </span>
                </button>
              </div>
              
              {/* Logout Button */}
              <button
                onClick={handleLogout}
                disabled={isLoggingOut}
                className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl transition-all duration-200 group disabled:opacity-50 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300 hover:bg-red-500/20 hover:text-red-300'
                    : 'text-muted-foreground hover:bg-red-500/20 hover:text-red-300'
                }`}
              >
                <ArrowRightOnRectangleIcon className={`w-5 h-5 group-hover:text-red-500 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-400'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-400'
                    : 'text-gray-500'
                }`} />
                <span className="font-medium text-sm">
                  {isLoggingOut ? 'Signing out...' : t('common.logout')}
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
      
      {/* Toast Notifications */}
      <Toaster 
        position="top-right"
        richColors
        closeButton
      />
    </>
  );
};

export default MainLayout;