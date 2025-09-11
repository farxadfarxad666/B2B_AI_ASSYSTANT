import React from 'react';
import { XMarkIcon, UserCircleIcon, EnvelopeIcon, ShieldCheckIcon, CalendarIcon } from '@heroicons/react/24/outline';
import { useLanguage } from '../contexts/LanguageContext';
import { useTheme } from '../contexts/ThemeContext';

interface UserProfileModalProps {
  isOpen: boolean;
  onClose: () => void;
  user: {
    full_name?: string;
    email?: string;
    role?: string;
    created_at?: string;
    tenant_id?: string | null;
  } | null;
}

const UserProfileModal: React.FC<UserProfileModalProps> = ({ isOpen, onClose, user }) => {
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
  
  if (!isOpen || !user) return null;

  const getRoleColor = (role: string) => {
    switch (role) {
      case 'admin':
        return 'bg-purple-100 text-purple-800';
      case 'super_admin':
        return 'bg-red-100 text-red-800';
      case 'analyst':
        return 'bg-blue-100 text-blue-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
        {/* Background overlay */}
        <div 
          className="fixed inset-0 bg-black/60 backdrop-blur-sm transition-opacity"
          onClick={onClose}
        />

        {/* Modal */}
        <div className={`inline-block align-bottom rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full ${
          resolvedTheme === 'cosmic'
            ? 'bg-black/80 border border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gray-900 border border-gray-700'
            : 'bg-white'
        }`}>
          <div className={`px-4 pt-5 pb-4 sm:p-6 sm:pb-4 ${
            resolvedTheme === 'cosmic'
              ? 'bg-black/80'
              : resolvedTheme === 'dark'
              ? 'bg-gray-900'
              : 'bg-white'
          }`}>
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
              <h3 className={`text-lg font-medium ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200 cosmic-text-glow'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-100'
                  : 'text-gray-900'
              }`}>{t('profile.modalTitle')}</h3>
              <button
                onClick={onClose}
                className={`transition-colors ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-400 hover:text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-400 hover:text-gray-300'
                    : 'text-gray-400 hover:text-gray-600'
                }`}
              >
                <XMarkIcon className="w-6 h-6" />
              </button>
            </div>

            {/* Profile Content */}
            <div className="space-y-6">
              {/* Avatar and Basic Info */}
              <div className="flex items-center space-x-4">
                <div className="w-16 h-16 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full flex items-center justify-center">
                  <UserCircleIcon className="w-10 h-10 text-white" />
                </div>
                <div>
                  <h4 className={`text-xl font-semibold ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-100'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-900'
                  }`}>
                    {user.full_name || t('profile.user')}
                  </h4>
                  <div className="mt-1">
                    <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${
                      user.role === 'admin' || user.role === 'super_admin'
                        ? resolvedTheme === 'cosmic'
                          ? 'bg-purple-900/30 text-purple-200 border border-purple-500/30'
                          : resolvedTheme === 'dark'
                          ? 'bg-purple-900/30 text-purple-200 border border-purple-500/30'
                          : 'bg-purple-100 text-purple-800'
                        : user.role === 'analyst'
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
                      <ShieldCheckIcon className="w-4 h-4 mr-1" />
                      {user.role ? t(`profile.${user.role.replace('_', '')}`) || user.role.charAt(0).toUpperCase() + user.role.slice(1) : t('profile.user')}
                    </span>
                  </div>
                </div>
              </div>

              {/* Contact Information */}
              <div className={`border-t pt-6 ${
                resolvedTheme === 'cosmic'
                  ? 'border-cyan-500/30'
                  : resolvedTheme === 'dark'
                  ? 'border-gray-700'
                  : 'border-gray-200'
              }`}>
                <h5 className={`text-sm font-medium mb-3 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-100'
                    : 'text-gray-900'
                }`}>{t('profile.contactInfo')}</h5>
                <div className="space-y-3">
                  <div className="flex items-center space-x-3">
                    <EnvelopeIcon className={`w-5 h-5 ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-400'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-400'
                        : 'text-gray-400'
                    }`} />
                    <span className={`text-sm ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-300'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-300'
                        : 'text-gray-700'
                    }`}>{user.email}</span>
                  </div>
                  {user.created_at && (
                    <div className="flex items-center space-x-3">
                      <CalendarIcon className={`w-5 h-5 ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-400'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-400'
                          : 'text-gray-400'
                      }`} />
                      <span className={`text-sm ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-300'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-300'
                          : 'text-gray-700'
                      }`}>
                        {t('profile.joined')} {new Date(user.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  )}
                </div>
              </div>

              {/* Account Details */}
              <div className={`border-t pt-6 ${
                resolvedTheme === 'cosmic'
                  ? 'border-cyan-500/30'
                  : resolvedTheme === 'dark'
                  ? 'border-gray-700'
                  : 'border-gray-200'
              }`}>
                <h5 className={`text-sm font-medium mb-3 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-100'
                    : 'text-gray-900'
                }`}>{t('profile.accountDetails')}</h5>
                <div className="space-y-3">
                  <div>
                    <span className={`text-xs font-medium uppercase tracking-wider ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-400'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-400'
                        : 'text-gray-500'
                    }`}>{t('profile.role')}</span>
                    <p className={`text-sm mt-1 ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-300'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-300'
                        : 'text-gray-700'
                    }`}>{t(`profile.${user.role?.replace('_', '')}`) || user.role?.replace('_', ' ').toUpperCase()}</p>
                  </div>
                  {user.tenant_id && (
                    <div>
                      <span className={`text-xs font-medium uppercase tracking-wider ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-400'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-400'
                          : 'text-gray-500'
                      }`}>{t('profile.tenantId')}</span>
                      <p className={`text-sm mt-1 font-mono ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-300'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-300'
                          : 'text-gray-700'
                      }`}>{user.tenant_id}</p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Footer */}
          <div className={`px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse ${
            resolvedTheme === 'cosmic'
              ? 'bg-cyan-900/30 border-t border-cyan-500/30'
              : resolvedTheme === 'dark'
              ? 'bg-gray-800 border-t border-gray-700'
              : 'bg-gray-50'
          }`}>
            <button
              type="button"
              onClick={onClose}
              className={`w-full inline-flex justify-center rounded-md border border-transparent shadow-sm px-4 py-2 text-base font-medium focus:outline-none focus:ring-2 focus:ring-offset-2 sm:ml-3 sm:w-auto sm:text-sm transition-colors ${
                resolvedTheme === 'cosmic'
                  ? 'bg-gradient-to-r from-cyan-600 to-purple-600 hover:from-cyan-700 hover:to-purple-700 text-white focus:ring-cyan-500 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 text-white focus:ring-indigo-500'
                  : 'bg-indigo-600 hover:bg-indigo-700 text-white focus:ring-indigo-500'
              }`}
            >
              {t('common.close')}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default UserProfileModal;