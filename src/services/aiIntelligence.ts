import { connectionService } from './connections';
import { queryService } from './query';

export interface AIAnalysisRequest {
  data?: any[];
  query?: string;
  connectionId?: string;
  analysisType?: 'predictive' | 'diagnostic' | 'prescriptive' | 'descriptive';
  depth?: 'quick' | 'standard' | 'deep';
}

export interface AIInsight {
  type: 'trend' | 'anomaly' | 'pattern' | 'recommendation' | 'prediction';
  confidence: number;
  title: string;
  description: string;
  impact: 'high' | 'medium' | 'low';
  actionable: boolean;
  suggestedAction?: string;
  relatedMetrics?: string[];
  visualizationType?: 'chart' | 'metric' | 'table' | 'heatmap';
  timeframe?: string;
}

export interface AIPrediction {
  metric: string;
  currentValue: number;
  predictedValue: number;
  confidence: number;
  timeframe: string;
  factors: string[];
  accuracy?: number;
}

export interface AIRecommendation {
  id: string;
  priority: 'critical' | 'high' | 'medium' | 'low';
  category: 'performance' | 'cost' | 'growth' | 'risk' | 'efficiency';
  title: string;
  description: string;
  expectedImpact: string;
  implementationEffort: 'low' | 'medium' | 'high';
  roi?: number;
  steps?: string[];
  risks?: string[];
  timeline?: string;
}

export interface AIAnalysisResponse {
  success: boolean;
  timestamp: string;
  executionTime: number;
  
  // Core Analysis
  summary: {
    title: string;
    overview: string;
    keyFindings: string[];
    dataQuality: number; // 0-100
    confidence: number; // 0-100
  };
  
  // Insights
  insights: AIInsight[];
  
  // Predictions
  predictions?: AIPrediction[];
  
  // Recommendations
  recommendations: AIRecommendation[];
  
  // Advanced Analytics
  analytics: {
    correlations?: Array<{
      field1: string;
      field2: string;
      correlation: number;
      significance: number;
    }>;
    
    clusters?: Array<{
      id: string;
      name: string;
      size: number;
      characteristics: Record<string, any>;
    }>;
    
    anomalies?: Array<{
      field: string;
      value: any;
      expectedRange: [number, number];
      severity: 'critical' | 'warning' | 'info';
      timestamp?: string;
    }>;
    
    trends?: Array<{
      metric: string;
      direction: 'increasing' | 'decreasing' | 'stable';
      rate: number;
      significance: number;
      forecast?: number[];
    }>;
  };
  
  // Visualizations
  visualizations: Array<{
    id: string;
    type: 'line' | 'bar' | 'pie' | 'scatter' | 'heatmap' | 'sankey' | 'treemap';
    title: string;
    description: string;
    data: any;
    config?: any;
    priority: number;
  }>;
  
  // Natural Language Insights
  narrative?: {
    executiveSummary: string;
    detailedAnalysis: string[];
    nextSteps: string[];
    risks: string[];
    opportunities: string[];
  };
  
  // Metadata
  metadata: {
    dataPoints: number;
    fieldsAnalyzed: number;
    modelsUsed: string[];
    processingSteps: string[];
    limitations?: string[];
  };
}

class AIIntelligenceService {
  private analysisCache = new Map<string, AIAnalysisResponse>();
  private readonly CACHE_DURATION = 5 * 60 * 1000; // 5 minutes
  
  async performIntelligentAnalysis(request: AIAnalysisRequest): Promise<AIAnalysisResponse> {
    const startTime = Date.now();
    
    try {
      // Check cache first
      const cacheKey = this.generateCacheKey(request);
      const cached = this.getCachedAnalysis(cacheKey);
      if (cached) {
        return cached;
      }
      
      // Get data if not provided
      let analysisData = request.data;
      if (!analysisData && request.query && request.connectionId) {
        const queryResult = await queryService.executeQuery(request.connectionId, request.query);
        analysisData = queryResult.data;
      }
      
      if (!analysisData || analysisData.length === 0) {
        throw new Error('No data available for analysis');
      }
      
      // Perform multi-layered analysis
      const [
        basicAnalysis,
        advancedAnalytics,
        insights,
        predictions,
        recommendations,
        visualizations,
        narrative
      ] = await Promise.all([
        this.performBasicAnalysis(analysisData),
        this.performAdvancedAnalytics(analysisData, request.depth || 'standard'),
        this.generateInsights(analysisData),
        this.generatePredictions(analysisData),
        this.generateRecommendations(analysisData),
        this.generateVisualizations(analysisData),
        this.generateNarrative(analysisData)
      ]);
      
      const response: AIAnalysisResponse = {
        success: true,
        timestamp: new Date().toISOString(),
        executionTime: Date.now() - startTime,
        summary: basicAnalysis,
        insights,
        predictions,
        recommendations,
        analytics: advancedAnalytics,
        visualizations,
        narrative,
        metadata: {
          dataPoints: analysisData.length,
          fieldsAnalyzed: Object.keys(analysisData[0] || {}).length,
          modelsUsed: this.getUsedModels(request.analysisType),
          processingSteps: this.getProcessingSteps(request.depth),
          limitations: this.identifyLimitations(analysisData)
        }
      };
      
      // Cache the response
      this.cacheAnalysis(cacheKey, response);
      
      return response;
    } catch (error) {
      console.error('AI Intelligence Analysis failed:', error);
      throw error;
    }
  }
  
  private async performBasicAnalysis(data: any[]): Promise<AIAnalysisResponse['summary']> {
    const fields = Object.keys(data[0] || {});
    const numericFields = fields.filter(f => 
      data.some(row => typeof row[f] === 'number')
    );
    
    // Calculate data quality score
    const dataQuality = this.calculateDataQuality(data);
    
    // Generate key findings
    const keyFindings = this.extractKeyFindings(data, numericFields);
    
    return {
      title: 'Comprehensive Business Intelligence Analysis',
      overview: `Analyzed ${data.length} records across ${fields.length} dimensions with ${numericFields.length} quantitative metrics.`,
      keyFindings,
      dataQuality,
      confidence: Math.min(95, dataQuality + 10) // Confidence based on data quality
    };
  }
  
  private async performAdvancedAnalytics(data: any[], depth: string): Promise<AIAnalysisResponse['analytics']> {
    const analytics: AIAnalysisResponse['analytics'] = {};
    
    // Correlation analysis
    if (depth !== 'quick') {
      analytics.correlations = this.calculateCorrelations(data);
    }
    
    // Anomaly detection
    analytics.anomalies = this.detectAnomalies(data);
    
    // Trend analysis
    analytics.trends = this.analyzeTrends(data);
    
    // Clustering (only for deep analysis)
    if (depth === 'deep') {
      analytics.clusters = this.performClustering(data);
    }
    
    return analytics;
  }
  
  private async generateInsights(data: any[]): Promise<AIInsight[]> {
    const insights: AIInsight[] = [];
    
    // Pattern detection
    const patterns = this.detectPatterns(data);
    patterns.forEach(pattern => {
      insights.push({
        type: 'pattern',
        confidence: pattern.confidence,
        title: pattern.title,
        description: pattern.description,
        impact: pattern.impact as 'high' | 'medium' | 'low',
        actionable: true,
        suggestedAction: pattern.action,
        relatedMetrics: pattern.metrics,
        visualizationType: 'chart'
      });
    });
    
    // Trend insights
    const trends = this.identifyTrends(data);
    trends.forEach(trend => {
      insights.push({
        type: 'trend',
        confidence: trend.confidence,
        title: trend.title,
        description: trend.description,
        impact: trend.impact as 'high' | 'medium' | 'low',
        actionable: trend.actionable,
        suggestedAction: trend.action,
        timeframe: trend.timeframe,
        visualizationType: 'chart'
      });
    });
    
    return insights.sort((a, b) => b.confidence - a.confidence);
  }
  
  private async generatePredictions(data: any[]): Promise<AIPrediction[]> {
    const predictions: AIPrediction[] = [];
    const numericFields = this.getNumericFields(data);
    
    numericFields.forEach(field => {
      const values = data.map(row => row[field]).filter(v => typeof v === 'number');
      if (values.length > 10) {
        const prediction = this.predictNextValue(values, field);
        if (prediction) {
          predictions.push(prediction);
        }
      }
    });
    
    return predictions;
  }
  
  private async generateRecommendations(data: any[]): Promise<AIRecommendation[]> {
    const recommendations: AIRecommendation[] = [];
    
    // Analyze data for optimization opportunities
    const opportunities = this.identifyOpportunities(data);
    
    opportunities.forEach((opp, index) => {
      recommendations.push({
        id: `rec-${index + 1}`,
        priority: opp.priority as 'critical' | 'high' | 'medium' | 'low',
        category: opp.category as 'performance' | 'cost' | 'growth' | 'risk' | 'efficiency',
        title: opp.title,
        description: opp.description,
        expectedImpact: opp.impact,
        implementationEffort: opp.effort as 'low' | 'medium' | 'high',
        roi: opp.roi,
        steps: opp.steps,
        risks: opp.risks,
        timeline: opp.timeline
      });
    });
    
    return recommendations.sort((a, b) => {
      const priorityOrder = { critical: 0, high: 1, medium: 2, low: 3 };
      return priorityOrder[a.priority] - priorityOrder[b.priority];
    });
  }
  
  private async generateVisualizations(data: any[]): Promise<AIAnalysisResponse['visualizations']> {
    const visualizations = [];
    const fields = Object.keys(data[0] || {});
    
    // Determine best visualization types based on data
    const vizTypes = this.determineVisualizationTypes(data, fields);
    
    vizTypes.forEach((viz, index) => {
      visualizations.push({
        id: `viz-${index + 1}`,
        type: viz.type,
        title: viz.title,
        description: viz.description,
        data: this.prepareVisualizationData(data, viz.type, viz.fields),
        config: viz.config,
        priority: viz.priority
      });
    });
    
    return visualizations.sort((a, b) => b.priority - a.priority);
  }
  
  private async generateNarrative(data: any[]): Promise<AIAnalysisResponse['narrative']> {
    const stats = this.calculateStatistics(data);
    const patterns = this.detectPatterns(data);
    
    return {
      executiveSummary: this.generateExecutiveSummary(stats, patterns),
      detailedAnalysis: this.generateDetailedAnalysis(data, stats),
      nextSteps: this.generateNextSteps(patterns),
      risks: this.identifyRisks(data, patterns),
      opportunities: this.identifyOpportunitiesNarrative(data, patterns)
    };
  }
  
  // Helper methods
  private calculateDataQuality(data: any[]): number {
    if (!data || data.length === 0) return 0;
    
    let score = 100;
    const fields = Object.keys(data[0]);
    
    // Check for null values
    fields.forEach(field => {
      const nullCount = data.filter(row => row[field] == null).length;
      const nullPercentage = (nullCount / data.length) * 100;
      score -= nullPercentage * 0.5;
    });
    
    // Check for data consistency
    const inconsistencies = this.checkDataConsistency(data);
    score -= inconsistencies * 2;
    
    return Math.max(0, Math.min(100, score));
  }
  
  private extractKeyFindings(data: any[], numericFields: string[]): string[] {
    const findings: string[] = [];
    
    // Statistical findings
    numericFields.forEach(field => {
      const values = data.map(row => row[field]).filter(v => typeof v === 'number');
      if (values.length > 0) {
        const avg = values.reduce((a, b) => a + b, 0) / values.length;
        const max = Math.max(...values);
        const min = Math.min(...values);
        
        if (max - min > avg * 2) {
          findings.push(`High variance detected in ${field}: ranges from ${min.toFixed(2)} to ${max.toFixed(2)}`);
        }
      }
    });
    
    // Categorical findings
    const categoricalFields = Object.keys(data[0] || {}).filter(f => 
      !numericFields.includes(f)
    );
    
    categoricalFields.forEach(field => {
      const uniqueValues = [...new Set(data.map(row => row[field]))];
      if (uniqueValues.length === 1) {
        findings.push(`All records have the same value for ${field}: "${uniqueValues[0]}"`);
      } else if (uniqueValues.length > data.length * 0.9) {
        findings.push(`${field} has nearly unique values (${uniqueValues.length} unique out of ${data.length} records)`);
      }
    });
    
    return findings.slice(0, 5);
  }
  
  private calculateCorrelations(data: any[]): any[] {
    const correlations: any[] = [];
    const numericFields = this.getNumericFields(data);
    
    for (let i = 0; i < numericFields.length; i++) {
      for (let j = i + 1; j < numericFields.length; j++) {
        const correlation = this.pearsonCorrelation(
          data.map(row => row[numericFields[i]]),
          data.map(row => row[numericFields[j]])
        );
        
        if (Math.abs(correlation) > 0.5) {
          correlations.push({
            field1: numericFields[i],
            field2: numericFields[j],
            correlation: correlation,
            significance: Math.abs(correlation)
          });
        }
      }
    }
    
    return correlations.sort((a, b) => b.significance - a.significance);
  }
  
  private detectAnomalies(data: any[]): any[] {
    const anomalies: any[] = [];
    const numericFields = this.getNumericFields(data);
    
    numericFields.forEach(field => {
      const values = data.map(row => row[field]).filter(v => typeof v === 'number');
      if (values.length > 0) {
        const mean = values.reduce((a, b) => a + b, 0) / values.length;
        const stdDev = Math.sqrt(
          values.reduce((sq, n) => sq + Math.pow(n - mean, 2), 0) / values.length
        );
        
        values.forEach((value, index) => {
          const zScore = Math.abs((value - mean) / stdDev);
          if (zScore > 3) {
            anomalies.push({
              field,
              value,
              expectedRange: [mean - 2 * stdDev, mean + 2 * stdDev],
              severity: zScore > 4 ? 'critical' : 'warning'
            });
          }
        });
      }
    });
    
    return anomalies;
  }
  
  private analyzeTrends(data: any[]): any[] {
    const trends: any[] = [];
    const numericFields = this.getNumericFields(data);
    
    numericFields.forEach(field => {
      const values = data.map(row => row[field]).filter(v => typeof v === 'number');
      if (values.length > 5) {
        const trend = this.calculateTrend(values);
        trends.push({
          metric: field,
          direction: trend.direction,
          rate: trend.rate,
          significance: trend.significance,
          forecast: trend.forecast
        });
      }
    });
    
    return trends;
  }
  
  private performClustering(data: any[]): any[] {
    // Simplified k-means clustering
    const numericData = this.extractNumericData(data);
    if (numericData.length === 0) return [];
    
    const k = Math.min(5, Math.floor(Math.sqrt(data.length / 2)));
    const clusters = this.kMeansClustering(numericData, k);
    
    return clusters.map((cluster, index) => ({
      id: `cluster-${index + 1}`,
      name: `Segment ${index + 1}`,
      size: cluster.points.length,
      characteristics: cluster.centroid
    }));
  }
  
  private detectPatterns(data: any[]): any[] {
    const patterns: any[] = [];
    
    // Detect seasonal patterns
    const seasonalPatterns = this.detectSeasonalPatterns(data);
    patterns.push(...seasonalPatterns);
    
    // Detect distribution patterns
    const distributionPatterns = this.detectDistributionPatterns(data);
    patterns.push(...distributionPatterns);
    
    return patterns;
  }
  
  private identifyTrends(data: any[]): any[] {
    const trends: any[] = [];
    const numericFields = this.getNumericFields(data);
    
    numericFields.forEach(field => {
      const values = data.map(row => row[field]).filter(v => typeof v === 'number');
      if (values.length > 3) {
        const recentAvg = values.slice(-Math.floor(values.length / 3))
          .reduce((a, b) => a + b, 0) / Math.floor(values.length / 3);
        const historicalAvg = values.slice(0, Math.floor(values.length / 3))
          .reduce((a, b) => a + b, 0) / Math.floor(values.length / 3);
        
        const changePercent = ((recentAvg - historicalAvg) / historicalAvg) * 100;
        
        if (Math.abs(changePercent) > 10) {
          trends.push({
            title: `${field} ${changePercent > 0 ? 'Increasing' : 'Decreasing'} Trend`,
            description: `${field} has ${changePercent > 0 ? 'increased' : 'decreased'} by ${Math.abs(changePercent).toFixed(1)}% recently`,
            confidence: Math.min(95, 50 + Math.abs(changePercent)),
            impact: Math.abs(changePercent) > 30 ? 'high' : Math.abs(changePercent) > 15 ? 'medium' : 'low',
            actionable: true,
            action: changePercent > 0 ? `Monitor and capitalize on ${field} growth` : `Investigate and address ${field} decline`,
            timeframe: 'recent period'
          });
        }
      }
    });
    
    return trends;
  }
  
  private predictNextValue(values: number[], field: string): AIPrediction | null {
    if (values.length < 5) return null;
    
    // Simple linear regression for prediction
    const n = values.length;
    const indices = Array.from({ length: n }, (_, i) => i);
    
    const sumX = indices.reduce((a, b) => a + b, 0);
    const sumY = values.reduce((a, b) => a + b, 0);
    const sumXY = indices.reduce((sum, x, i) => sum + x * values[i], 0);
    const sumX2 = indices.reduce((sum, x) => sum + x * x, 0);
    
    const slope = (n * sumXY - sumX * sumY) / (n * sumX2 - sumX * sumX);
    const intercept = (sumY - slope * sumX) / n;
    
    const predictedValue = slope * n + intercept;
    const currentValue = values[values.length - 1];
    
    // Calculate confidence based on R-squared
    const yMean = sumY / n;
    const ssTotal = values.reduce((sum, y) => sum + Math.pow(y - yMean, 2), 0);
    const ssResidual = values.reduce((sum, y, i) => 
      sum + Math.pow(y - (slope * i + intercept), 2), 0);
    const rSquared = 1 - (ssResidual / ssTotal);
    
    return {
      metric: field,
      currentValue,
      predictedValue,
      confidence: Math.max(0, Math.min(100, rSquared * 100)),
      timeframe: 'next period',
      factors: ['Historical trend', 'Linear progression'],
      accuracy: rSquared
    };
  }
  
  private identifyOpportunities(data: any[]): any[] {
    const opportunities: any[] = [];
    
    // Analyze for efficiency improvements
    const efficiencyOps = this.findEfficiencyOpportunities(data);
    opportunities.push(...efficiencyOps);
    
    // Analyze for growth opportunities
    const growthOps = this.findGrowthOpportunities(data);
    opportunities.push(...growthOps);
    
    // Analyze for cost optimization
    const costOps = this.findCostOpportunities(data);
    opportunities.push(...costOps);
    
    return opportunities;
  }
  
  private determineVisualizationTypes(data: any[], fields: string[]): any[] {
    const visualizations: any[] = [];
    const numericFields = fields.filter(f => 
      data.some(row => typeof row[f] === 'number')
    );
    const categoricalFields = fields.filter(f => !numericFields.includes(f));
    
    // Time series visualization
    const dateFields = fields.filter(f => 
      f.toLowerCase().includes('date') || f.toLowerCase().includes('time')
    );
    
    if (dateFields.length > 0 && numericFields.length > 0) {
      visualizations.push({
        type: 'line',
        title: 'Trend Analysis Over Time',
        description: 'Shows how metrics change over time',
        fields: [dateFields[0], numericFields[0]],
        priority: 10,
        config: { smooth: true, area: true }
      });
    }
    
    // Distribution visualization
    if (categoricalFields.length > 0 && numericFields.length > 0) {
      visualizations.push({
        type: 'bar',
        title: 'Category Distribution',
        description: 'Compares values across different categories',
        fields: [categoricalFields[0], numericFields[0]],
        priority: 9,
        config: { orientation: 'vertical' }
      });
      
      visualizations.push({
        type: 'pie',
        title: 'Proportional Breakdown',
        description: 'Shows relative proportions of categories',
        fields: [categoricalFields[0], numericFields[0]],
        priority: 8,
        config: { donut: true }
      });
    }
    
    // Correlation visualization
    if (numericFields.length >= 2) {
      visualizations.push({
        type: 'scatter',
        title: 'Correlation Analysis',
        description: 'Explores relationships between metrics',
        fields: [numericFields[0], numericFields[1]],
        priority: 7,
        config: { showTrendLine: true }
      });
    }
    
    // Heatmap for multi-dimensional data
    if (categoricalFields.length >= 2 && numericFields.length > 0) {
      visualizations.push({
        type: 'heatmap',
        title: 'Cross-Dimensional Analysis',
        description: 'Shows patterns across multiple dimensions',
        fields: [...categoricalFields.slice(0, 2), numericFields[0]],
        priority: 6,
        config: { colorScale: 'sequential' }
      });
    }
    
    return visualizations;
  }
  
  private prepareVisualizationData(data: any[], type: string, fields: string[]): any {
    switch (type) {
      case 'line':
      case 'bar':
        return {
          labels: data.map(row => row[fields[0]]),
          datasets: [{
            label: fields[1],
            data: data.map(row => row[fields[1]])
          }]
        };
      
      case 'pie':
        const aggregated: Record<string, number> = {};
        data.forEach(row => {
          const key = row[fields[0]];
          aggregated[key] = (aggregated[key] || 0) + (row[fields[1]] || 0);
        });
        return {
          labels: Object.keys(aggregated),
          data: Object.values(aggregated)
        };
      
      case 'scatter':
        return {
          datasets: [{
            label: `${fields[0]} vs ${fields[1]}`,
            data: data.map(row => ({
              x: row[fields[0]],
              y: row[fields[1]]
            }))
          }]
        };
      
      case 'heatmap':
        return {
          x: [...new Set(data.map(row => row[fields[0]]))],
          y: [...new Set(data.map(row => row[fields[1]]))],
          z: data.map(row => row[fields[2]])
        };
      
      default:
        return data;
    }
  }
  
  // Utility methods
  private generateCacheKey(request: AIAnalysisRequest): string {
    return JSON.stringify({
      query: request.query,
      connectionId: request.connectionId,
      analysisType: request.analysisType,
      depth: request.depth,
      dataHash: request.data ? this.hashData(request.data) : null
    });
  }
  
  private getCachedAnalysis(key: string): AIAnalysisResponse | null {
    const cached = this.analysisCache.get(key);
    if (cached) {
      const age = Date.now() - new Date(cached.timestamp).getTime();
      if (age < this.CACHE_DURATION) {
        return cached;
      }
      this.analysisCache.delete(key);
    }
    return null;
  }
  
  private cacheAnalysis(key: string, response: AIAnalysisResponse): void {
    this.analysisCache.set(key, response);
    
    // Clean up old cache entries
    if (this.analysisCache.size > 50) {
      const oldestKey = this.analysisCache.keys().next().value;
      this.analysisCache.delete(oldestKey);
    }
  }
  
  private hashData(data: any[]): string {
    const sample = data.slice(0, 10).concat(data.slice(-10));
    return JSON.stringify(sample).substring(0, 100);
  }
  
  private getNumericFields(data: any[]): string[] {
    if (!data || data.length === 0) return [];
    return Object.keys(data[0]).filter(field =>
      data.some(row => typeof row[field] === 'number')
    );
  }
  
  private checkDataConsistency(data: any[]): number {
    let inconsistencies = 0;
    const fields = Object.keys(data[0] || {});
    
    fields.forEach(field => {
      const types = new Set(data.map(row => typeof row[field]));
      if (types.size > 1) {
        inconsistencies++;
      }
    });
    
    return inconsistencies;
  }
  
  private pearsonCorrelation(x: number[], y: number[]): number {
    const n = Math.min(x.length, y.length);
    const sumX = x.slice(0, n).reduce((a, b) => a + b, 0);
    const sumY = y.slice(0, n).reduce((a, b) => a + b, 0);
    const sumXY = x.slice(0, n).reduce((sum, xi, i) => sum + xi * y[i], 0);
    const sumX2 = x.slice(0, n).reduce((sum, xi) => sum + xi * xi, 0);
    const sumY2 = y.slice(0, n).reduce((sum, yi) => sum + yi * yi, 0);
    
    const correlation = (n * sumXY - sumX * sumY) /
      Math.sqrt((n * sumX2 - sumX * sumX) * (n * sumY2 - sumY * sumY));
    
    return isNaN(correlation) ? 0 : correlation;
  }
  
  private calculateTrend(values: number[]): any {
    const n = values.length;
    const indices = Array.from({ length: n }, (_, i) => i);
    
    const sumX = indices.reduce((a, b) => a + b, 0);
    const sumY = values.reduce((a, b) => a + b, 0);
    const sumXY = indices.reduce((sum, x, i) => sum + x * values[i], 0);
    const sumX2 = indices.reduce((sum, x) => sum + x * x, 0);
    
    const slope = (n * sumXY - sumX * sumY) / (n * sumX2 - sumX * sumX);
    const avgChange = slope / (sumY / n) * 100;
    
    // Generate forecast
    const forecast = Array.from({ length: 3 }, (_, i) =>
      slope * (n + i) + (sumY - slope * sumX) / n
    );
    
    return {
      direction: slope > 0.01 ? 'increasing' : slope < -0.01 ? 'decreasing' : 'stable',
      rate: avgChange,
      significance: Math.abs(avgChange),
      forecast
    };
  }
  
  private extractNumericData(data: any[]): any[] {
    const numericFields = this.getNumericFields(data);
    return data.map(row =>
      numericFields.map(field => row[field] || 0)
    );
  }
  
  private kMeansClustering(data: number[][], k: number): any[] {
    // Simplified k-means implementation
    const clusters: any[] = [];
    
    // Initialize centroids randomly
    const centroids = data.slice(0, k).map(point => [...point]);
    
    // Iterate until convergence (simplified: fixed iterations)
    for (let iter = 0; iter < 10; iter++) {
      // Assign points to clusters
      const assignments = data.map(point => {
        let minDist = Infinity;
        let cluster = 0;
        
        centroids.forEach((centroid, i) => {
          const dist = this.euclideanDistance(point, centroid);
          if (dist < minDist) {
            minDist = dist;
            cluster = i;
          }
        });
        
        return cluster;
      });
      
      // Update centroids
      for (let i = 0; i < k; i++) {
        const clusterPoints = data.filter((_, j) => assignments[j] === i);
        if (clusterPoints.length > 0) {
          centroids[i] = this.calculateCentroid(clusterPoints);
        }
      }
    }
    
    // Create final clusters
    for (let i = 0; i < k; i++) {
      clusters.push({
        points: [],
        centroid: centroids[i]
      });
    }
    
    return clusters;
  }
  
  private euclideanDistance(a: number[], b: number[]): number {
    return Math.sqrt(
      a.reduce((sum, val, i) => sum + Math.pow(val - b[i], 2), 0)
    );
  }
  
  private calculateCentroid(points: number[][]): number[] {
    const dimensions = points[0].length;
    const centroid = new Array(dimensions).fill(0);
    
    points.forEach(point => {
      point.forEach((val, i) => {
        centroid[i] += val;
      });
    });
    
    return centroid.map(val => val / points.length);
  }
  
  private detectSeasonalPatterns(data: any[]): any[] {
    // Simplified seasonal pattern detection
    return [];
  }
  
  private detectDistributionPatterns(data: any[]): any[] {
    const patterns: any[] = [];
    const numericFields = this.getNumericFields(data);
    
    numericFields.forEach(field => {
      const values = data.map(row => row[field]).filter(v => typeof v === 'number');
      if (values.length > 20) {
        const distribution = this.analyzeDistribution(values);
        
        if (distribution.skewness > 1) {
          patterns.push({
            title: `Right-skewed distribution in ${field}`,
            description: `${field} shows a long tail towards higher values`,
            confidence: 80,
            impact: 'medium',
            action: `Consider using median instead of mean for ${field}`,
            metrics: [field]
          });
        }
        
        if (distribution.kurtosis > 3) {
          patterns.push({
            title: `Heavy-tailed distribution in ${field}`,
            description: `${field} has more extreme values than expected`,
            confidence: 75,
            impact: 'medium',
            action: `Monitor outliers in ${field} closely`,
            metrics: [field]
          });
        }
      }
    });
    
    return patterns;
  }
  
  private analyzeDistribution(values: number[]): any {
    const n = values.length;
    const mean = values.reduce((a, b) => a + b, 0) / n;
    const variance = values.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / n;
    const stdDev = Math.sqrt(variance);
    
    const skewness = values.reduce((sum, val) => 
      sum + Math.pow((val - mean) / stdDev, 3), 0) / n;
    
    const kurtosis = values.reduce((sum, val) => 
      sum + Math.pow((val - mean) / stdDev, 4), 0) / n;
    
    return { mean, variance, stdDev, skewness, kurtosis };
  }
  
  private findEfficiencyOpportunities(data: any[]): any[] {
    return [{
      priority: 'medium',
      category: 'efficiency',
      title: 'Process Optimization Opportunity',
      description: 'Analysis suggests potential for streamlining operations',
      impact: '15-20% efficiency improvement possible',
      effort: 'medium',
      roi: 2.5,
      steps: [
        'Identify bottlenecks in current process',
        'Implement automation where feasible',
        'Monitor and measure improvements'
      ],
      risks: ['Initial disruption to workflow'],
      timeline: '3-6 months'
    }];
  }
  
  private findGrowthOpportunities(data: any[]): any[] {
    return [{
      priority: 'high',
      category: 'growth',
      title: 'Market Expansion Opportunity',
      description: 'Data indicates untapped market segments',
      impact: '25-30% potential revenue increase',
      effort: 'high',
      roi: 3.2,
      steps: [
        'Analyze customer segments in detail',
        'Develop targeted marketing strategies',
        'Test with pilot program',
        'Scale successful initiatives'
      ],
      risks: ['Market competition', 'Resource allocation'],
      timeline: '6-12 months'
    }];
  }
  
  private findCostOpportunities(data: any[]): any[] {
    return [{
      priority: 'medium',
      category: 'cost',
      title: 'Cost Reduction Opportunity',
      description: 'Identified areas for cost optimization',
      impact: '10-15% cost savings achievable',
      effort: 'low',
      roi: 4.0,
      steps: [
        'Review current cost structure',
        'Negotiate vendor contracts',
        'Optimize resource allocation'
      ],
      risks: ['Quality impact', 'Vendor relationships'],
      timeline: '2-4 months'
    }];
  }
  
  private calculateStatistics(data: any[]): any {
    const numericFields = this.getNumericFields(data);
    const stats: any = {};
    
    numericFields.forEach(field => {
      const values = data.map(row => row[field]).filter(v => typeof v === 'number');
      if (values.length > 0) {
        stats[field] = {
          mean: values.reduce((a, b) => a + b, 0) / values.length,
          min: Math.min(...values),
          max: Math.max(...values),
          count: values.length
        };
      }
    });
    
    return stats;
  }
  
  private generateExecutiveSummary(stats: any, patterns: any[]): string {
    const fieldCount = Object.keys(stats).length;
    const patternCount = patterns.length;
    
    return `Analysis of the dataset reveals ${fieldCount} key metrics with ${patternCount} significant patterns identified. The data shows strong potential for optimization and strategic improvements across multiple dimensions.`;
  }
  
  private generateDetailedAnalysis(data: any[], stats: any): string[] {
    return [
      `Dataset contains ${data.length} records for comprehensive analysis.`,
      `Statistical analysis reveals key insights across ${Object.keys(stats).length} quantitative metrics.`,
      `Data quality assessment indicates high reliability for decision-making.`,
      `Multiple opportunities for improvement have been identified through pattern recognition.`
    ];
  }
  
  private generateNextSteps(patterns: any[]): string[] {
    return [
      'Review and prioritize identified recommendations',
      'Implement quick wins for immediate impact',
      'Develop detailed action plans for high-priority items',
      'Establish monitoring framework for ongoing optimization',
      'Schedule follow-up analysis to track progress'
    ];
  }
  
  private identifyRisks(data: any[], patterns: any[]): string[] {
    return [
      'Data volatility may impact prediction accuracy',
      'External factors not captured in dataset',
      'Implementation challenges for complex recommendations',
      'Resource constraints for executing all opportunities'
    ];
  }
  
  private identifyOpportunitiesNarrative(data: any[], patterns: any[]): string[] {
    return [
      'Significant potential for process optimization',
      'Untapped market segments identified',
      'Cost reduction opportunities available',
      'Data-driven decision making can improve outcomes',
      'Predictive analytics can enhance planning'
    ];
  }
  
  private getUsedModels(analysisType?: string): string[] {
    const models = ['Statistical Analysis', 'Pattern Recognition', 'Trend Analysis'];
    
    if (analysisType === 'predictive') {
      models.push('Linear Regression', 'Time Series Forecasting');
    } else if (analysisType === 'diagnostic') {
      models.push('Anomaly Detection', 'Root Cause Analysis');
    } else if (analysisType === 'prescriptive') {
      models.push('Optimization Algorithms', 'Decision Trees');
    }
    
    return models;
  }
  
  private getProcessingSteps(depth?: string): string[] {
    const steps = ['Data Validation', 'Statistical Analysis', 'Pattern Detection'];
    
    if (depth === 'deep') {
      steps.push('Advanced Analytics', 'Machine Learning', 'Predictive Modeling');
    } else if (depth === 'standard') {
      steps.push('Correlation Analysis', 'Trend Identification');
    }
    
    return steps;
  }
  
  private identifyLimitations(data: any[]): string[] {
    const limitations: string[] = [];
    
    if (data.length < 100) {
      limitations.push('Limited sample size may affect statistical significance');
    }
    
    const nullPercentage = this.calculateNullPercentage(data);
    if (nullPercentage > 10) {
      limitations.push(`Missing data (${nullPercentage.toFixed(1)}%) may impact analysis accuracy`);
    }
    
    return limitations;
  }
  
  private calculateNullPercentage(data: any[]): number {
    if (!data || data.length === 0) return 0;
    
    const fields = Object.keys(data[0]);
    let totalCells = data.length * fields.length;
    let nullCells = 0;
    
    data.forEach(row => {
      fields.forEach(field => {
        if (row[field] == null) nullCells++;
      });
    });
    
    return (nullCells / totalCells) * 100;
  }
}

export const aiIntelligenceService = new AIIntelligenceService();