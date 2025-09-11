import React, { useEffect, useState } from 'react';
import { 
  CheckCircleIcon, 
  XCircleIcon, 
  ClockIcon,
  SignalIcon,
  CpuChipIcon,
  ServerIcon,
  SparklesIcon
} from '@heroicons/react/24/outline';
import { useLanguage } from '../contexts/LanguageContext';

interface ConnectionTestResult {
  success: boolean;
  message: string;
  connection_time_ms?: number;
  database_info?: {
    host: string;
    database: string;
    user: string;
    version?: string;
    size?: string;
  };
}

interface ConnectionTestModalProps {
  isOpen: boolean;
  onClose: () => void;
  result: ConnectionTestResult | null;
  isLoading: boolean;
}

const ConnectionTestModal: React.FC<ConnectionTestModalProps> = ({
  isOpen,
  onClose,
  result,
  isLoading
}) => {
  const { t } = useLanguage();
  const [showStats, setShowStats] = useState(false);
  const [animateSuccess, setAnimateSuccess] = useState(false);

  useEffect(() => {
    if (result?.success && isOpen) {
      const timer = setTimeout(() => {
        setAnimateSuccess(true);
        setShowStats(true);
      }, 500);
      return () => clearTimeout(timer);
    }
  }, [result, isOpen]);

  useEffect(() => {
    if (!isOpen) {
      setShowStats(false);
      setAnimateSuccess(false);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const getConnectionSpeed = (timeMs?: number) => {
    if (!timeMs) return { label: t('connection.speedUnknown'), color: 'text-gray-400', bgColor: 'bg-gray-100' };
    if (timeMs < 50) return { label: t('connection.speedLightning'), color: 'text-emerald-600', bgColor: 'bg-emerald-50' };
    if (timeMs < 200) return { label: t('connection.speedVeryFast'), color: 'text-blue-600', bgColor: 'bg-blue-50' };
    if (timeMs < 500) return { label: t('connection.speedGood'), color: 'text-green-600', bgColor: 'bg-green-50' };
    if (timeMs < 1000) return { label: t('connection.speedAverage'), color: 'text-yellow-600', bgColor: 'bg-yellow-50' };
    return { label: t('connection.speedSlow'), color: 'text-red-600', bgColor: 'bg-red-50' };
  };

  const speedInfo = getConnectionSpeed(result?.connection_time_ms);

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* Backdrop */}
      <div className="fixed inset-0 bg-black/60 backdrop-blur-sm transition-opacity duration-300"></div>
      
      {/* Modal */}
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative w-full max-w-lg transform rounded-2xl bg-white shadow-2xl transition-all duration-500 ease-out scale-100 opacity-100">
          
          {/* Loading State */}
          {isLoading && (
            <div className="p-8 text-center">
              <div className="relative mx-auto w-20 h-20 mb-6">
                <div className="absolute inset-0 rounded-full border-4 border-blue-100"></div>
                <div className="absolute inset-0 rounded-full border-4 border-blue-500 border-t-transparent animate-spin"></div>
                <div className="absolute inset-4 rounded-full bg-gradient-to-br from-blue-400 to-indigo-600 flex items-center justify-center">
                  <SignalIcon className="w-6 h-6 text-white animate-pulse" />
                </div>
              </div>
              <h3 className="text-xl font-semibold text-gray-800 mb-2">{t('connection.testing')}</h3>
              <p className="text-gray-600">{t('connection.establishingConnection')}</p>
              <div className="mt-4 w-full bg-gray-200 rounded-full h-1.5">
                <div className="bg-gradient-to-r from-blue-500 to-indigo-600 h-1.5 rounded-full animate-pulse" style={{ width: '70%' }}></div>
              </div>
            </div>
          )}

          {/* Success State */}
          {!isLoading && result?.success && (
            <div className="p-8">
              {/* Success Header */}
              <div className="text-center mb-6">
                <div className={`relative mx-auto w-20 h-20 mb-4 transition-all duration-1000 ${animateSuccess ? 'scale-110' : 'scale-100'}`}>
                  <div className="absolute inset-0 rounded-full bg-gradient-to-br from-emerald-400 via-green-500 to-teal-600 shadow-lg animate-pulse"></div>
                  <div className="absolute inset-2 rounded-full bg-white flex items-center justify-center">
                    <CheckCircleIcon className={`w-12 h-12 text-emerald-600 transition-all duration-700 ${animateSuccess ? 'scale-125' : 'scale-100'}`} />
                  </div>
                  {animateSuccess && (
                    <div className="absolute -inset-2 rounded-full border-2 border-emerald-400 animate-ping"></div>
                  )}
                </div>
                
                <h3 className="text-2xl font-bold bg-gradient-to-r from-emerald-600 to-teal-600 bg-clip-text text-transparent mb-2">
                  {t('connection.successful')}
                </h3>
                <p className="text-gray-600">{t('connection.databaseReady')}</p>
              </div>

              {/* Connection Stats */}
              {showStats && (
                <div className="space-y-4 animate-fade-in">
                  {/* Response Time */}
                  <div className={`p-4 rounded-xl border ${speedInfo.bgColor} transition-all duration-500 transform hover:scale-105`}>
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-3">
                        <div className="w-10 h-10 bg-white rounded-lg flex items-center justify-center shadow-sm">
                          <ClockIcon className={`w-5 h-5 ${speedInfo.color}`} />
                        </div>
                        <div>
                          <p className="font-semibold text-gray-800">{t('connection.responseTime')}</p>
                          <p className={`text-sm font-medium ${speedInfo.color}`}>{speedInfo.label}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="text-2xl font-bold text-gray-800">{result.connection_time_ms || 0}ms</p>
                        <div className="flex items-center space-x-1">
                          {[...Array(5)].map((_, i) => (
                            <div 
                              key={i}
                              className={`w-1 h-4 rounded-full ${
                                i < Math.ceil(5 - (result.connection_time_ms || 0) / 200) 
                                  ? 'bg-emerald-500' 
                                  : 'bg-gray-200'
                              }`}
                            />
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Database Info */}
                  {result.database_info && (
                    <div className="grid grid-cols-2 gap-3">
                      <div className="p-3 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl border border-blue-100">
                        <div className="flex items-center space-x-2 mb-1">
                          <ServerIcon className="w-4 h-4 text-blue-600" />
                          <span className="text-xs font-medium text-blue-700">{t('connection.host')}</span>
                        </div>
                        <p className="text-sm font-semibold text-gray-800">{result.database_info.host}</p>
                      </div>
                      
                      <div className="p-3 bg-gradient-to-br from-purple-50 to-pink-50 rounded-xl border border-purple-100">
                        <div className="flex items-center space-x-2 mb-1">
                          <CpuChipIcon className="w-4 h-4 text-purple-600" />
                          <span className="text-xs font-medium text-purple-700">{t('connection.database')}</span>
                        </div>
                        <p className="text-sm font-semibold text-gray-800">{result.database_info.database}</p>
                      </div>
                    </div>
                  )}

                  {/* Performance Indicators */}
                  <div className="flex items-center justify-center space-x-6 py-4 bg-gradient-to-r from-emerald-50 via-teal-50 to-blue-50 rounded-xl border border-emerald-100">
                    <div className="text-center">
                      <div className="w-8 h-8 bg-emerald-500 rounded-full flex items-center justify-center mx-auto mb-1">
                        <SparklesIcon className="w-4 h-4 text-white" />
                      </div>
                      <p className="text-xs font-medium text-emerald-700">{t('connection.sslSecure')}</p>
                    </div>
                    <div className="text-center">
                      <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center mx-auto mb-1">
                        <SignalIcon className="w-4 h-4 text-white" />
                      </div>
                      <p className="text-xs font-medium text-blue-700">{t('connection.lowLatency')}</p>
                    </div>
                    <div className="text-center">
                      <div className="w-8 h-8 bg-teal-500 rounded-full flex items-center justify-center mx-auto mb-1">
                        <CheckCircleIcon className="w-4 h-4 text-white" />
                      </div>
                      <p className="text-xs font-medium text-teal-700">{t('connection.ready')}</p>
                    </div>
                  </div>
                </div>
              )}

              {/* Action Button */}
              <div className="mt-6 flex justify-center">
                <button
                  onClick={onClose}
                  className="px-8 py-3 bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-600 hover:to-teal-700 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transform hover:scale-105 transition-all duration-200 flex items-center space-x-2"
                >
                  <SparklesIcon className="w-5 h-5" />
                  <span>{t('connection.awesome')}</span>
                </button>
              </div>
            </div>
          )}

          {/* Error State */}
          {!isLoading && result && !result.success && (
            <div className="p-8 text-center">
              <div className="relative mx-auto w-20 h-20 mb-4">
                <div className="absolute inset-0 rounded-full bg-gradient-to-br from-red-400 to-rose-600 shadow-lg"></div>
                <div className="absolute inset-2 rounded-full bg-white flex items-center justify-center">
                  <XCircleIcon className="w-12 h-12 text-red-600" />
                </div>
              </div>
              <h3 className="text-xl font-semibold text-gray-800 mb-2">{t('connection.failed')}</h3>
              <p className="text-gray-600 mb-6">{result.message}</p>
              <button
                onClick={onClose}
                className="px-6 py-2 bg-gray-600 hover:bg-gray-700 text-white font-semibold rounded-lg transition-colors duration-200"
              >
                {t('common.close')}
              </button>
            </div>
          )}
        </div>
      </div>

      <style>{`
        @keyframes fade-in {
          from {
            opacity: 0;
            transform: translateY(10px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        
        .animate-fade-in {
          animation: fade-in 0.5s ease-out;
        }
      `}</style>
    </div>
  );
};

export default ConnectionTestModal;