import React, { useState, useEffect } from 'react';
import { Progress, Alert, Button, Card, Statistic, Badge, Timeline } from 'antd';
import { 
  RobotOutlined, 
  CheckCircleOutlined, 
  LoadingOutlined,
  ExperimentOutlined,
  ThunderboltOutlined,
  BookOutlined,
  WarningOutlined
} from '@ant-design/icons';
import axios from 'axios';

interface LearningStatusProps {
  connectionId: string;
  connectionName: string;
  onComplete?: () => void;
}

interface LearningSession {
  session_id: string;
  status: string;
  readiness_score: number;
  progress: {
    queries_executed: number;
    successful_queries: number;
    failed_queries: number;
    patterns_learned: number;
  };
  time_remaining_seconds: number;
  estimated_completion: string;
}

const ConnectionLearningStatus: React.FC<LearningStatusProps> = ({ 
  connectionId, 
  connectionName,
  onComplete 
}) => {
  const [learningActive, setLearningActive] = useState(false);
  const [session, setSession] = useState<LearningSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Fetch learning status
  const fetchStatus = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const response = await axios.get(
        `${import.meta.env.VITE_API_URL}/api/v1/learning/status/${connectionId}`,
        {
          headers: { Authorization: `Bearer ${token}` }
        }
      );

      setLearningActive(response.data.learning_active);
      if (response.data.session) {
        setSession(response.data.session);
        
        // Check if learning is complete
        if (response.data.session.status === 'ready' && onComplete) {
          onComplete();
        }
      }
      setError(null);
    } catch (err) {
      console.error('Failed to fetch learning status:', err);
      setError('Failed to fetch learning status');
    } finally {
      setLoading(false);
    }
  };

  // Start learning manually
  const startLearning = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('access_token');
      await axios.post(
        `${import.meta.env.VITE_API_URL}/api/v1/learning/start/${connectionId}`,
        {},
        {
          headers: { Authorization: `Bearer ${token}` }
        }
      );
      
      // Refresh status
      await fetchStatus();
    } catch (err) {
      console.error('Failed to start learning:', err);
      setError('Failed to start learning phase');
    } finally {
      setLoading(false);
    }
  };

  // Force ready (admin only)
  const forceReady = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('access_token');
      await axios.post(
        `${import.meta.env.VITE_API_URL}/api/v1/learning/force-ready/${connectionId}`,
        {},
        {
          headers: { Authorization: `Bearer ${token}` }
        }
      );
      
      if (onComplete) {
        onComplete();
      }
    } catch (err) {
      console.error('Failed to force ready:', err);
      setError('Failed to force connection ready');
    } finally {
      setLoading(false);
    }
  };

  // Poll for status updates
  useEffect(() => {
    fetchStatus();
    
    // Poll every 5 seconds if learning is active
    const interval = setInterval(() => {
      if (learningActive) {
        fetchStatus();
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [connectionId, learningActive]);

  // Calculate progress percentage
  const calculateProgress = () => {
    if (!session) return 0;
    return Math.round(session.readiness_score * 100);
  };

  // Format time remaining
  const formatTimeRemaining = (seconds: number) => {
    const minutes = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${minutes}m ${secs}s`;
  };

  // Render learning phases
  const renderLearningPhases = () => {
    if (!session) return null;

    const phases = [
      {
        label: 'Schema Exploration',
        icon: <BookOutlined />,
        status: session.progress.queries_executed > 0 ? 'finish' : 'wait',
        description: 'Learning database structure'
      },
      {
        label: 'Pattern Testing',
        icon: <ExperimentOutlined />,
        status: session.progress.queries_executed > 30 ? 'finish' : 
                session.progress.queries_executed > 0 ? 'process' : 'wait',
        description: 'Testing common query patterns'
      },
      {
        label: 'Complex Queries',
        icon: <RobotOutlined />,
        status: session.progress.queries_executed > 70 ? 'finish' : 
                session.progress.queries_executed > 30 ? 'process' : 'wait',
        description: 'Learning advanced analytics'
      },
      {
        label: 'Error Recovery',
        icon: <WarningOutlined />,
        status: session.progress.queries_executed > 90 ? 'finish' : 
                session.progress.queries_executed > 70 ? 'process' : 'wait',
        description: 'Learning from errors'
      }
    ];

    return (
      <Timeline className="mt-4">
        {phases.map((phase, index) => (
          <Timeline.Item
            key={index}
            dot={phase.status === 'finish' ? 
              <CheckCircleOutlined style={{ color: '#52c41a' }} /> :
              phase.status === 'process' ? 
              <LoadingOutlined style={{ color: '#1890ff' }} /> :
              phase.icon
            }
            color={phase.status === 'finish' ? 'green' : 
                   phase.status === 'process' ? 'blue' : 'gray'}
          >
            <div>
              <strong>{phase.label}</strong>
              <div className="text-sm text-gray-500">{phase.description}</div>
            </div>
          </Timeline.Item>
        ))}
      </Timeline>
    );
  };

  if (loading && !session) {
    return (
      <Card className="text-center p-8">
        <LoadingOutlined style={{ fontSize: 32 }} />
        <div className="mt-2">Loading learning status...</div>
      </Card>
    );
  }

  if (error) {
    return (
      <Alert
        message="Error"
        description={error}
        type="error"
        showIcon
        action={
          <Button size="small" onClick={fetchStatus}>
            Retry
          </Button>
        }
      />
    );
  }

  if (!learningActive && !session) {
    return (
      <Card>
        <div className="text-center p-8">
          <RobotOutlined style={{ fontSize: 48, color: '#1890ff' }} />
          <h3 className="mt-4 mb-2">AI Learning Available</h3>
          <p className="text-gray-600 mb-4">
            Start the automated learning process to optimize AI Intelligence for {connectionName}
          </p>
          <Button 
            type="primary" 
            icon={<ThunderboltOutlined />}
            onClick={startLearning}
            loading={loading}
          >
            Start AI Learning (4 minutes)
          </Button>
        </div>
      </Card>
    );
  }

  return (
    <Card>
      <div className="space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <RobotOutlined style={{ fontSize: 24, color: '#1890ff' }} />
            <h3 className="text-lg font-semibold m-0">AI Learning in Progress</h3>
            <Badge 
              status={session?.status === 'ready' ? 'success' : 'processing'} 
              text={session?.status || 'Learning'} 
            />
          </div>
          {session && session.time_remaining_seconds > 0 && (
            <div className="text-sm text-gray-500">
              {formatTimeRemaining(session.time_remaining_seconds)} remaining
            </div>
          )}
        </div>

        {/* Progress Bar */}
        <div>
          <div className="flex justify-between mb-1">
            <span>Readiness Score</span>
            <span>{calculateProgress()}%</span>
          </div>
          <Progress 
            percent={calculateProgress()} 
            status={session?.status === 'ready' ? 'success' : 'active'}
            strokeColor={{
              '0%': '#108ee9',
              '100%': '#87d068',
            }}
          />
        </div>

        {/* Statistics */}
        {session && (
          <div className="grid grid-cols-4 gap-4">
            <Statistic
              title="Queries Executed"
              value={session.progress.queries_executed}
              prefix={<ExperimentOutlined />}
            />
            <Statistic
              title="Success Rate"
              value={Math.round((session.progress.successful_queries / 
                Math.max(1, session.progress.queries_executed)) * 100)}
              suffix="%"
              valueStyle={{ 
                color: session.progress.successful_queries > session.progress.failed_queries ? 
                  '#3f8600' : '#cf1322' 
              }}
            />
            <Statistic
              title="Patterns Learned"
              value={session.progress.patterns_learned}
              prefix={<BookOutlined />}
            />
            <Statistic
              title="Failed Queries"
              value={session.progress.failed_queries}
              valueStyle={{ color: '#cf1322' }}
            />
          </div>
        )}

        {/* Learning Phases Timeline */}
        {session && (
          <div>
            <h4 className="text-sm font-semibold mb-2">Learning Phases</h4>
            {renderLearningPhases()}
          </div>
        )}

        {/* Actions */}
        {session && session.status !== 'ready' && (
          <Alert
            message="AI is learning your database"
            description={`The AI is analyzing ${connectionName} to understand its structure and optimize query generation. This typically takes 3-4 minutes.`}
            type="info"
            showIcon
            icon={<LoadingOutlined />}
            action={
              <Button 
                size="small" 
                danger
                onClick={forceReady}
              >
                Skip Learning (Admin)
              </Button>
            }
          />
        )}

        {session && session.status === 'ready' && (
          <Alert
            message="Learning Complete!"
            description={`AI Intelligence is now optimized for ${connectionName} with a readiness score of ${Math.round(session.readiness_score * 100)}%`}
            type="success"
            showIcon
            icon={<CheckCircleOutlined />}
          />
        )}
      </div>
    </Card>
  );
};

export default ConnectionLearningStatus;