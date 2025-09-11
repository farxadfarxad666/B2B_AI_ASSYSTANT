export interface AIUsageEvent {
  id: string;
  timestamp: string;
  userId: string;
  sessionId: string;
  eventType: 'analysis_started' | 'analysis_completed' | 'analysis_failed' | 
             'insight_viewed' | 'recommendation_applied' | 'prediction_generated' |
             'visualization_created' | 'export_initiated' | 'feedback_provided';
  eventData: {
    feature?: string;
    duration?: number;
    dataSize?: number;
    analysisDepth?: 'quick' | 'standard' | 'deep';
    resultQuality?: number; // 1-5 rating
    errorMessage?: string;
    userAction?: string;
    metadata?: Record<string, any>;
  };
  context: {
    browser?: string;
    os?: string;
    screenResolution?: string;
    locale?: string;
    connectionSpeed?: string;
  };
}

export interface AIUsageMetrics {
  totalAnalyses: number;
  successRate: number;
  averageDuration: number;
  mostUsedFeatures: Array<{ feature: string; count: number }>;
  userSatisfaction: number;
  peakUsageTimes: Array<{ hour: number; count: number }>;
  dataProcessed: number;
  insightsGenerated: number;
  recommendationsAccepted: number;
  errors: Array<{ type: string; count: number }>;
}

export interface UserFeedback {
  id: string;
  timestamp: string;
  userId: string;
  analysisId: string;
  rating: number; // 1-5
  feedback: string;
  suggestions?: string;
  wouldRecommend: boolean;
}

class AIUsageTrackingService {
  private events: AIUsageEvent[] = [];
  private feedback: UserFeedback[] = [];
  private readonly MAX_EVENTS = 1000;
  private readonly STORAGE_KEY = 'ai_usage_events';
  private readonly FEEDBACK_KEY = 'ai_usage_feedback';
  private sessionId: string;
  
  constructor() {
    this.sessionId = this.generateSessionId();
    this.loadFromStorage();
    this.setupPeriodicSync();
  }
  
  /**
   * Track an AI usage event
   */
  trackEvent(
    eventType: AIUsageEvent['eventType'],
    eventData: AIUsageEvent['eventData'] = {},
    userId?: string
  ): void {
    const event: AIUsageEvent = {
      id: this.generateEventId(),
      timestamp: new Date().toISOString(),
      userId: userId || this.getCurrentUserId(),
      sessionId: this.sessionId,
      eventType,
      eventData,
      context: this.getContext()
    };
    
    this.events.push(event);
    
    // Trim events if exceeding max
    if (this.events.length > this.MAX_EVENTS) {
      this.events = this.events.slice(-this.MAX_EVENTS);
    }
    
    this.saveToStorage();
    
    // Send to analytics in background
    this.sendToAnalytics(event);
  }
  
  /**
   * Track analysis start
   */
  trackAnalysisStart(depth: 'quick' | 'standard' | 'deep', dataSize: number): string {
    const analysisId = this.generateEventId();
    
    this.trackEvent('analysis_started', {
      feature: 'intelligent_analysis',
      analysisDepth: depth,
      dataSize,
      metadata: { analysisId }
    });
    
    return analysisId;
  }
  
  /**
   * Track analysis completion
   */
  trackAnalysisComplete(
    analysisId: string,
    duration: number,
    insightsCount: number,
    recommendationsCount: number
  ): void {
    this.trackEvent('analysis_completed', {
      duration,
      metadata: {
        analysisId,
        insightsCount,
        recommendationsCount,
        successRate: 100
      }
    });
  }
  
  /**
   * Track analysis failure
   */
  trackAnalysisFailure(analysisId: string, error: string): void {
    this.trackEvent('analysis_failed', {
      errorMessage: error,
      metadata: { analysisId }
    });
  }
  
  /**
   * Track user feedback
   */
  trackFeedback(
    analysisId: string,
    rating: number,
    feedback: string,
    suggestions?: string
  ): void {
    const feedbackEntry: UserFeedback = {
      id: this.generateEventId(),
      timestamp: new Date().toISOString(),
      userId: this.getCurrentUserId(),
      analysisId,
      rating,
      feedback,
      suggestions,
      wouldRecommend: rating >= 4
    };
    
    this.feedback.push(feedbackEntry);
    this.saveFeedbackToStorage();
    
    // Track as event
    this.trackEvent('feedback_provided', {
      resultQuality: rating,
      metadata: { feedbackId: feedbackEntry.id }
    });
  }
  
  /**
   * Get usage metrics
   */
  getMetrics(timeRange?: { start: Date; end: Date }): AIUsageMetrics {
    let filteredEvents = this.events;
    
    if (timeRange) {
      filteredEvents = this.events.filter(event => {
        const eventDate = new Date(event.timestamp);
        return eventDate >= timeRange.start && eventDate <= timeRange.end;
      });
    }
    
    const totalAnalyses = filteredEvents.filter(e => 
      e.eventType === 'analysis_started'
    ).length;
    
    const completedAnalyses = filteredEvents.filter(e => 
      e.eventType === 'analysis_completed'
    ).length;
    
    const successRate = totalAnalyses > 0 
      ? (completedAnalyses / totalAnalyses) * 100 
      : 0;
    
    // Calculate average duration
    const durations = filteredEvents
      .filter(e => e.eventType === 'analysis_completed' && e.eventData.duration)
      .map(e => e.eventData.duration!);
    
    const averageDuration = durations.length > 0
      ? durations.reduce((a, b) => a + b, 0) / durations.length
      : 0;
    
    // Calculate most used features
    const featureUsage: Record<string, number> = {};
    filteredEvents.forEach(event => {
      if (event.eventData.feature) {
        featureUsage[event.eventData.feature] = 
          (featureUsage[event.eventData.feature] || 0) + 1;
      }
    });
    
    const mostUsedFeatures = Object.entries(featureUsage)
      .map(([feature, count]) => ({ feature, count }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 5);
    
    // Calculate user satisfaction
    const ratings = this.feedback.map(f => f.rating);
    const userSatisfaction = ratings.length > 0
      ? ratings.reduce((a, b) => a + b, 0) / ratings.length
      : 0;
    
    // Calculate peak usage times
    const hourlyUsage: Record<number, number> = {};
    filteredEvents.forEach(event => {
      const hour = new Date(event.timestamp).getHours();
      hourlyUsage[hour] = (hourlyUsage[hour] || 0) + 1;
    });
    
    const peakUsageTimes = Object.entries(hourlyUsage)
      .map(([hour, count]) => ({ hour: parseInt(hour), count }))
      .sort((a, b) => b.count - a.count);
    
    // Calculate data processed
    const dataProcessed = filteredEvents
      .filter(e => e.eventData.dataSize)
      .reduce((sum, e) => sum + (e.eventData.dataSize || 0), 0);
    
    // Calculate insights generated
    const insightsGenerated = filteredEvents
      .filter(e => e.eventType === 'analysis_completed')
      .reduce((sum, e) => sum + (e.eventData.metadata?.insightsCount || 0), 0);
    
    // Calculate recommendations accepted
    const recommendationsAccepted = filteredEvents
      .filter(e => e.eventType === 'recommendation_applied')
      .length;
    
    // Calculate errors
    const errorTypes: Record<string, number> = {};
    filteredEvents
      .filter(e => e.eventType === 'analysis_failed')
      .forEach(event => {
        const errorType = event.eventData.errorMessage || 'Unknown';
        errorTypes[errorType] = (errorTypes[errorType] || 0) + 1;
      });
    
    const errors = Object.entries(errorTypes)
      .map(([type, count]) => ({ type, count }))
      .sort((a, b) => b.count - a.count);
    
    return {
      totalAnalyses,
      successRate,
      averageDuration,
      mostUsedFeatures,
      userSatisfaction,
      peakUsageTimes,
      dataProcessed,
      insightsGenerated,
      recommendationsAccepted,
      errors
    };
  }
  
  /**
   * Get user-specific metrics
   */
  getUserMetrics(userId: string): AIUsageMetrics {
    const userEvents = this.events.filter(e => e.userId === userId);
    
    // Create temporary service with user events
    const tempService = new AIUsageTrackingService();
    tempService.events = userEvents;
    tempService.feedback = this.feedback.filter(f => f.userId === userId);
    
    return tempService.getMetrics();
  }
  
  /**
   * Export usage data
   */
  exportData(format: 'json' | 'csv' = 'json'): string {
    if (format === 'json') {
      return JSON.stringify({
        events: this.events,
        feedback: this.feedback,
        metrics: this.getMetrics()
      }, null, 2);
    } else {
      // CSV export
      const headers = ['Timestamp', 'User ID', 'Event Type', 'Feature', 'Duration', 'Data Size', 'Rating'];
      const rows = this.events.map(event => [
        event.timestamp,
        event.userId,
        event.eventType,
        event.eventData.feature || '',
        event.eventData.duration || '',
        event.eventData.dataSize || '',
        event.eventData.resultQuality || ''
      ]);
      
      return [headers, ...rows].map(row => row.join(',')).join('\n');
    }
  }
  
  /**
   * Clear all tracking data
   */
  clearData(): void {
    this.events = [];
    this.feedback = [];
    localStorage.removeItem(this.STORAGE_KEY);
    localStorage.removeItem(this.FEEDBACK_KEY);
  }
  
  // Private methods
  
  private generateSessionId(): string {
    return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
  
  private generateEventId(): string {
    return `event_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
  
  private getCurrentUserId(): string {
    // Get from auth context or localStorage
    try {
      const authData = localStorage.getItem('auth');
      if (authData) {
        const parsed = JSON.parse(authData);
        return parsed.user?.user_id || 'anonymous';
      }
    } catch {
      // Ignore errors
    }
    return 'anonymous';
  }
  
  private getContext(): AIUsageEvent['context'] {
    return {
      browser: this.getBrowser(),
      os: this.getOS(),
      screenResolution: `${window.screen.width}x${window.screen.height}`,
      locale: navigator.language,
      connectionSpeed: this.getConnectionSpeed()
    };
  }
  
  private getBrowser(): string {
    const userAgent = navigator.userAgent;
    if (userAgent.includes('Chrome')) return 'Chrome';
    if (userAgent.includes('Firefox')) return 'Firefox';
    if (userAgent.includes('Safari')) return 'Safari';
    if (userAgent.includes('Edge')) return 'Edge';
    return 'Other';
  }
  
  private getOS(): string {
    const userAgent = navigator.userAgent;
    if (userAgent.includes('Windows')) return 'Windows';
    if (userAgent.includes('Mac')) return 'macOS';
    if (userAgent.includes('Linux')) return 'Linux';
    if (userAgent.includes('Android')) return 'Android';
    if (userAgent.includes('iOS')) return 'iOS';
    return 'Other';
  }
  
  private getConnectionSpeed(): string {
    const connection = (navigator as any).connection;
    if (!connection) return 'Unknown';
    
    const effectiveType = connection.effectiveType;
    const downlink = connection.downlink;
    
    if (effectiveType) return effectiveType;
    if (downlink > 10) return '4g';
    if (downlink > 2) return '3g';
    return '2g';
  }
  
  private saveToStorage(): void {
    try {
      localStorage.setItem(this.STORAGE_KEY, JSON.stringify(this.events));
    } catch (error) {
      console.error('Failed to save usage events:', error);
      // If storage is full, keep only recent events
      this.events = this.events.slice(-100);
      try {
        localStorage.setItem(this.STORAGE_KEY, JSON.stringify(this.events));
      } catch {
        // Ignore if still failing
      }
    }
  }
  
  private saveFeedbackToStorage(): void {
    try {
      localStorage.setItem(this.FEEDBACK_KEY, JSON.stringify(this.feedback));
    } catch (error) {
      console.error('Failed to save feedback:', error);
    }
  }
  
  private loadFromStorage(): void {
    try {
      const eventsData = localStorage.getItem(this.STORAGE_KEY);
      if (eventsData) {
        this.events = JSON.parse(eventsData);
      }
      
      const feedbackData = localStorage.getItem(this.FEEDBACK_KEY);
      if (feedbackData) {
        this.feedback = JSON.parse(feedbackData);
      }
    } catch (error) {
      console.error('Failed to load usage data:', error);
    }
  }
  
  private setupPeriodicSync(): void {
    // Sync data every 5 minutes
    setInterval(() => {
      this.syncToServer();
    }, 5 * 60 * 1000);
    
    // Also sync on page unload
    window.addEventListener('beforeunload', () => {
      this.syncToServer();
    });
  }
  
  private async syncToServer(): Promise<void> {
    // This would send data to your analytics server
    // For now, just save to localStorage
    this.saveToStorage();
    this.saveFeedbackToStorage();
  }
  
  private async sendToAnalytics(event: AIUsageEvent): Promise<void> {
    // Send to analytics service (Google Analytics, Mixpanel, etc.)
    if (typeof window !== 'undefined' && (window as any).gtag) {
      (window as any).gtag('event', event.eventType, {
        event_category: 'AI Usage',
        event_label: event.eventData.feature,
        value: event.eventData.duration
      });
    }
  }
}

// Export singleton instance
export const aiUsageTracking = new AIUsageTrackingService();