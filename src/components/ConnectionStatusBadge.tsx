import React from 'react';
import { 
  CheckCircleIcon, 
  XCircleIcon, 
  ClockIcon,
  SparklesIcon
} from '@heroicons/react/24/outline';

interface ConnectionStatusBadgeProps {
  isActive: boolean;
  isTesting?: boolean;
  className?: string;
}

const ConnectionStatusBadge: React.FC<ConnectionStatusBadgeProps> = ({
  isActive,
  isTesting = false,
  className = ""
}) => {
  if (isTesting) {
    return (
      <div className={`inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-gradient-to-r from-blue-400 to-indigo-500 text-white text-sm font-medium shadow-lg animate-pulse ${className}`}>
        <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
        <span>Testing...</span>
        <SparklesIcon className="w-4 h-4 animate-bounce" />
      </div>
    );
  }

  if (isActive) {
    return (
      <div className={`inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-gradient-to-r from-emerald-400 to-green-500 text-white text-sm font-medium shadow-lg ${className}`}>
        <CheckCircleIcon className="w-4 h-4" />
        <span>Active</span>
        <div className="w-2 h-2 bg-white rounded-full animate-pulse"></div>
      </div>
    );
  }

  return (
    <div className={`inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-gradient-to-r from-gray-400 to-gray-500 text-white text-sm font-medium shadow-lg ${className}`}>
      <XCircleIcon className="w-4 h-4" />
      <span>Inactive</span>
      <div className="w-2 h-2 bg-gray-300 rounded-full"></div>
    </div>
  );
};

export default ConnectionStatusBadge;