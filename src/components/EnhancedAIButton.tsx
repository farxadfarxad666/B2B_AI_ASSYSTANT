import React, { useState, useEffect } from 'react';
import { 
  SparklesIcon,
  ArrowPathIcon,
  QuestionMarkCircleIcon,
  BoltIcon,
  ChartBarIcon,
  LightBulbIcon,
  DocumentMagnifyingGlassIcon,
  ChatBubbleBottomCenterTextIcon
} from '@heroicons/react/24/outline';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { cn } from '@/lib/utils';

interface EnhancedAIButtonProps {
  onClick: () => void;
  loading?: boolean;
  disabled?: boolean;
  dataAvailable?: boolean;
  analysisReady?: boolean;
}

const EnhancedAIButton: React.FC<EnhancedAIButtonProps> = ({
  onClick,
  loading = false,
  disabled = false,
  dataAvailable = true,
  analysisReady = false
}) => {
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
  const [isHovered, setIsHovered] = useState(false);
  const [showHelp, setShowHelp] = useState(false);
  const [animationStep, setAnimationStep] = useState(0);
  const [progress, setProgress] = useState(0);

  // Simulate progress when loading
  useEffect(() => {
    if (loading) {
      const interval = setInterval(() => {
        setProgress(prev => {
          if (prev >= 90) return prev;
          return prev + Math.random() * 15;
        });
      }, 500);
      return () => clearInterval(interval);
    } else {
      setProgress(0);
    }
  }, [loading]);

  // Animation cycle for the icon
  useEffect(() => {
    const interval = setInterval(() => {
      setAnimationStep(prev => (prev + 1) % 4);
    }, 2000);
    return () => clearInterval(interval);
  }, []);

  // Keyboard accessibility
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if ((e.key === 'Enter' || e.key === ' ') && !disabled && !loading) {
      e.preventDefault();
      onClick();
    }
    if (e.key === 'Escape' && showHelp) {
      setShowHelp(false);
    }
  };

  const getButtonIcon = () => {
    if (loading) {
      return <ArrowPathIcon className="w-5 h-5 animate-spin" />;
    }
    
    switch (animationStep) {
      case 0:
        return <SparklesIcon className="w-5 h-5" />;
      case 1:
        return <ChartBarIcon className="w-5 h-5" />;
      case 2:
        return <LightBulbIcon className="w-5 h-5" />;
      case 3:
        return <DocumentMagnifyingGlassIcon className="w-5 h-5" />;
      default:
        return <SparklesIcon className="w-5 h-5" />;
    }
  };

  const getStatusMessage = () => {
    if (loading) {
      if (progress < 30) return t('dynamicInsights.analyzingPhase');
      if (progress < 60) return t('dynamicInsights.generatingPhase');
      if (progress < 90) return t('dynamicInsights.creatingPhase');
      return t('dynamicInsights.finalizingPhase');
    }
    
    if (!dataAvailable) {
      return t('dynamicInsights.noDataAvailable');
    }
    
    if (analysisReady) {
      return t('dynamicInsights.analysisReady');
    }
    
    return t('dynamicInsights.readyToAnalyze');
  };

  return (
    <div className="relative inline-block">
      {/* Main Button */}
      <button
        onClick={onClick}
        onKeyDown={handleKeyDown}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
        disabled={disabled || loading || !dataAvailable}
        aria-label={t('dynamicInsights.intelligentAnalysis')}
        aria-busy={loading}
        aria-describedby="ai-analysis-status"
        role="button"
        tabIndex={0}
        className={cn(
          "relative px-6 py-3 rounded-xl font-semibold transition-all duration-300",
          "transform hover:scale-105 active:scale-95",
          "flex items-center space-x-3",
          "shadow-lg hover:shadow-2xl",
          "focus:outline-none focus:ring-4",
          resolvedTheme === 'cosmic' ? [
            "bg-gradient-to-r from-purple-600 via-violet-600 to-pink-600",
            "text-white",
            "hover:from-purple-700 hover:via-violet-700 hover:to-pink-700",
            "focus:ring-purple-400/50",
            disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer cosmic-glow"
          ] : resolvedTheme === 'dark' ? [
            "bg-gradient-to-r from-purple-600 to-pink-600",
            "text-white",
            "hover:from-purple-700 hover:to-pink-700",
            "focus:ring-purple-400/50",
            disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"
          ] : [
            "bg-gradient-to-r from-purple-500 to-pink-500",
            "text-white",
            "hover:from-purple-600 hover:to-pink-600",
            "focus:ring-purple-400/50",
            disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"
          ]
        )}
      >
        {/* Loading Progress Bar */}
        {loading && (
          <div className="absolute inset-0 overflow-hidden rounded-xl">
            <div 
              className="h-full bg-white/20 transition-all duration-500 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>
        )}

        {/* Button Content */}
        <div className="relative z-10 flex items-center space-x-3">
          <div className={cn(
            "transition-transform duration-300",
            isHovered && !loading ? "rotate-12 scale-110" : ""
          )}>
            {getButtonIcon()}
          </div>
          
          <span className="whitespace-nowrap">
            {loading ? t('dynamicInsights.processing') : t('dynamicInsights.intelligentAnalysis')}
          </span>

          {/* Status Indicator */}
          {!loading && dataAvailable && (
            <div className={cn(
              "w-2 h-2 rounded-full animate-pulse",
              analysisReady ? "bg-green-300" : "bg-yellow-300"
            )} />
          )}
        </div>

        {/* Pulse Animation */}
        {!loading && !disabled && (
          <div className="absolute inset-0 rounded-xl animate-ping opacity-30">
            <div className={cn(
              "h-full w-full rounded-xl",
              resolvedTheme === 'cosmic' 
                ? "bg-gradient-to-r from-purple-400 to-pink-400"
                : "bg-gradient-to-r from-purple-300 to-pink-300"
            )} />
          </div>
        )}
      </button>

      {/* Help Icon */}
      <button
        onClick={() => setShowHelp(!showHelp)}
        className={cn(
          "absolute -top-2 -right-2 w-6 h-6 rounded-full",
          "flex items-center justify-center",
          "transition-all duration-200",
          "hover:scale-110",
          resolvedTheme === 'cosmic'
            ? "bg-cyan-500 text-white hover:bg-cyan-400"
            : resolvedTheme === 'dark'
            ? "bg-gray-600 text-white hover:bg-gray-500"
            : "bg-blue-500 text-white hover:bg-blue-400"
        )}
        aria-label={t('dynamicInsights.help')}
      >
        <QuestionMarkCircleIcon className="w-4 h-4" />
      </button>

      {/* Status Message */}
      <div 
        id="ai-analysis-status"
        className={cn(
          "absolute top-full mt-2 left-0 right-0",
          "text-xs text-center whitespace-nowrap",
          "transition-opacity duration-200",
          isHovered || loading ? "opacity-100" : "opacity-0",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : 
          resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
        )}
      >
        {getStatusMessage()}
      </div>

      {/* Help Tooltip */}
      {showHelp && (
        <div className={cn(
          "absolute top-full mt-4 left-1/2 transform -translate-x-1/2",
          "w-80 p-4 rounded-xl shadow-2xl",
          "z-[9999] animate-fadeIn",
          resolvedTheme === 'cosmic'
            ? "bg-gray-900/95 border border-cyan-500/30 text-cyan-100"
            : resolvedTheme === 'dark'
            ? "bg-gray-800 border border-gray-600 text-gray-100"
            : "bg-white border border-gray-200 text-gray-800"
        )}>
          <div className="flex items-start space-x-3">
            <BoltIcon className="w-5 h-5 text-yellow-500 flex-shrink-0 mt-0.5" />
            <div className="space-y-2">
              <h4 className="font-semibold">{t('dynamicInsights.aiAnalysisTitle')}</h4>
              <p className="text-sm opacity-90">
                {t('dynamicInsights.aiAnalysisDescription')}
              </p>
              <ul className="text-sm space-y-1 mt-2">
                <li className="flex items-start space-x-2">
                  <ChartBarIcon className="w-4 h-4 text-purple-500 flex-shrink-0 mt-0.5" />
                  <span>{t('dynamicInsights.feature1')}</span>
                </li>
                <li className="flex items-start space-x-2">
                  <LightBulbIcon className="w-4 h-4 text-yellow-500 flex-shrink-0 mt-0.5" />
                  <span>{t('dynamicInsights.feature2')}</span>
                </li>
                <li className="flex items-start space-x-2">
                  <ChatBubbleBottomCenterTextIcon className="w-4 h-4 text-blue-500 flex-shrink-0 mt-0.5" />
                  <span>{t('dynamicInsights.feature3')}</span>
                </li>
              </ul>
              <div className="mt-3 pt-3 border-t border-gray-600">
                <p className="text-xs opacity-75">
                  {t('dynamicInsights.shortcut')}: <kbd className="px-1.5 py-0.5 bg-gray-700 rounded">Ctrl</kbd> + <kbd className="px-1.5 py-0.5 bg-gray-700 rounded">I</kbd>
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Mobile Touch Feedback */}
      <style jsx>{`
        @media (hover: none) {
          button:active {
            transform: scale(0.95);
          }
        }
        
        @keyframes fadeIn {
          from {
            opacity: 0;
            transform: translateX(-50%) translateY(-10px);
          }
          to {
            opacity: 1;
            transform: translateX(-50%) translateY(0);
          }
        }
        
        .animate-fadeIn {
          animation: fadeIn 0.3s ease-out;
        }
        
        .cosmic-glow {
          box-shadow: 
            0 0 20px rgba(147, 51, 234, 0.3),
            0 0 40px rgba(236, 72, 153, 0.2),
            0 0 60px rgba(59, 130, 246, 0.1);
        }
      `}</style>
    </div>
  );
};

export default EnhancedAIButton;