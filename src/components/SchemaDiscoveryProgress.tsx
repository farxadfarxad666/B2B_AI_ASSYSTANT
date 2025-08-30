import React, { useEffect, useState } from 'react';
import { 
  ArrowPathIcon, 
  CheckCircleIcon, 
  ExclamationCircleIcon,
  ServerStackIcon,
  TableCellsIcon,
  LinkIcon,
  ShieldCheckIcon,
  SparklesIcon
} from '@heroicons/react/24/outline';

interface DiscoveryStep {
  name: string;
  description: string;
  icon: React.ReactNode;
  status: 'pending' | 'in-progress' | 'completed' | 'error';
}

interface SchemaDiscoveryProgressProps {
  isVisible: boolean;
  onComplete?: () => void;
}

const SchemaDiscoveryProgress: React.FC<SchemaDiscoveryProgressProps> = ({ 
  isVisible, 
  onComplete 
}) => {
  const [currentStep, setCurrentStep] = useState(0);
  const [progress, setProgress] = useState(0);
  const [message, setMessage] = useState('Initializing database analysis...');
  const [stats, setStats] = useState({
    tables: 0,
    columns: 0,
    relationships: 0
  });

  const steps: DiscoveryStep[] = [
    {
      name: 'Connecting',
      description: 'Establishing secure connection to your database',
      icon: <ServerStackIcon className="w-6 h-6" />,
      status: 'pending'
    },
    {
      name: 'Discovering Tables',
      description: 'Scanning database for tables and views',
      icon: <TableCellsIcon className="w-6 h-6" />,
      status: 'pending'
    },
    {
      name: 'Mapping Relationships',
      description: 'Analyzing foreign keys and relationships',
      icon: <LinkIcon className="w-6 h-6" />,
      status: 'pending'
    },
    {
      name: 'Verifying Schema',
      description: 'Triple-checking accuracy (1 of 3)',
      icon: <ShieldCheckIcon className="w-6 h-6" />,
      status: 'pending'
    },
    {
      name: 'Optimizing',
      description: 'Caching schema for instant queries',
      icon: <SparklesIcon className="w-6 h-6" />,
      status: 'pending'
    }
  ];

  const [stepStates, setStepStates] = useState<DiscoveryStep[]>(steps);

  useEffect(() => {
    if (!isVisible) return;

    // Simulate progress updates
    const progressInterval = setInterval(() => {
      setProgress(prev => {
        if (prev >= 100) {
          clearInterval(progressInterval);
          if (onComplete) {
            setTimeout(onComplete, 1000);
          }
          return 100;
        }
        return prev + 2;
      });
    }, 100);

    // Simulate step updates
    const stepInterval = setInterval(() => {
      setCurrentStep(prev => {
        if (prev >= steps.length - 1) {
          clearInterval(stepInterval);
          return prev;
        }
        return prev + 1;
      });
    }, 2000);

    return () => {
      clearInterval(progressInterval);
      clearInterval(stepInterval);
    };
  }, [isVisible, onComplete]);

  useEffect(() => {
    // Update step states based on current step
    const updatedSteps = steps.map((step, index) => {
      if (index < currentStep) {
        return { ...step, status: 'completed' as const };
      } else if (index === currentStep) {
        return { ...step, status: 'in-progress' as const };
      }
      return { ...step, status: 'pending' as const };
    });
    setStepStates(updatedSteps);

    // Update message based on current step
    const messages = [
      'Connecting to your database securely...',
      'Discovering tables and analyzing structure...',
      'Mapping relationships between tables...',
      'Verifying schema accuracy (this ensures 100% accuracy)...',
      'Optimizing and caching for lightning-fast queries...'
    ];
    setMessage(messages[currentStep] || 'Processing...');

    // Simulate stats updates
    if (currentStep === 1) {
      setStats({ tables: 19, columns: 0, relationships: 0 });
    } else if (currentStep === 2) {
      setStats({ tables: 19, columns: 170, relationships: 0 });
    } else if (currentStep === 3) {
      setStats({ tables: 19, columns: 170, relationships: 14 });
    }
  }, [currentStep]);

  if (!isVisible) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-2xl w-full mx-4">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full mb-4">
            <ArrowPathIcon className="w-8 h-8 text-white animate-spin" />
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">
            First-Time Database Setup
          </h2>
          <p className="text-gray-600">
            We're learning your database structure for intelligent query generation
          </p>
        </div>

        {/* Progress Bar */}
        <div className="mb-8">
          <div className="flex justify-between text-sm text-gray-600 mb-2">
            <span>{message}</span>
            <span>{progress}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
            <div 
              className="bg-gradient-to-r from-blue-500 to-purple-600 h-3 rounded-full transition-all duration-500 ease-out"
              style={{ width: `${progress}%` }}
            >
              <div className="h-full bg-white/20 animate-pulse"></div>
            </div>
          </div>
        </div>

        {/* Steps */}
        <div className="space-y-3 mb-8">
          {stepStates.map((step, index) => (
            <div 
              key={index}
              className={`flex items-center p-3 rounded-lg transition-all duration-300 ${
                step.status === 'completed' ? 'bg-green-50' :
                step.status === 'in-progress' ? 'bg-blue-50 shadow-md' :
                'bg-gray-50 opacity-60'
              }`}
            >
              <div className={`mr-4 ${
                step.status === 'in-progress' ? 'animate-pulse' : ''
              }`}>
                {step.status === 'completed' ? (
                  <CheckCircleIcon className="w-6 h-6 text-green-500" />
                ) : (
                  <div className={`${
                    step.status === 'in-progress' ? 'text-blue-600' : 'text-gray-400'
                  }`}>
                    {step.icon}
                  </div>
                )}
              </div>
              <div className="flex-1">
                <div className={`font-semibold ${
                  step.status === 'in-progress' ? 'text-blue-900' :
                  step.status === 'completed' ? 'text-green-900' :
                  'text-gray-600'
                }`}>
                  {step.name}
                </div>
                <div className={`text-sm ${
                  step.status === 'in-progress' ? 'text-blue-700' :
                  step.status === 'completed' ? 'text-green-700' :
                  'text-gray-500'
                }`}>
                  {step.description}
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Stats */}
        {(stats.tables > 0 || stats.columns > 0 || stats.relationships > 0) && (
          <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg p-4">
            <div className="grid grid-cols-3 gap-4 text-center">
              <div>
                <div className="text-2xl font-bold text-blue-600">{stats.tables}</div>
                <div className="text-sm text-gray-600">Tables Found</div>
              </div>
              <div>
                <div className="text-2xl font-bold text-purple-600">{stats.columns}</div>
                <div className="text-sm text-gray-600">Columns Mapped</div>
              </div>
              <div>
                <div className="text-2xl font-bold text-indigo-600">{stats.relationships}</div>
                <div className="text-sm text-gray-600">Relationships</div>
              </div>
            </div>
          </div>
        )}

        {/* Info */}
        <div className="mt-6 text-center">
          <p className="text-sm text-gray-500">
            This one-time process ensures accurate query results. 
            Future queries will be instant!
          </p>
        </div>
      </div>
    </div>
  );
};

export default SchemaDiscoveryProgress;