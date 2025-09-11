import React from 'react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from './ui/dialog';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { ScrollArea } from './ui/scroll-area';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Separator } from './ui/separator';
import { 
  X, 
  Download, 
  Share2, 
  TrendingUp, 
  Info,
  BarChart3,
  FileText,
  Lightbulb,
  Target,
  AlertCircle,
  CheckCircle,
  ChevronRight
} from 'lucide-react';

interface InsightsSummaryProps {
  insights: any;
  onClose: () => void;
}

const InsightsSummary: React.FC<InsightsSummaryProps> = ({ insights, onClose }) => {
  // Extract key insights
  const extractKeyInsights = () => {
    if (!insights) return [];
    
    const keyInsights = 
      insights?.analysis?.keyInsights || 
      insights?.keyInsights || 
      insights?.insights || 
      [];
    
    if (Array.isArray(keyInsights)) return keyInsights;
    
    // Convert object insights to array
    if (typeof keyInsights === 'object') {
      return Object.entries(keyInsights).map(([key, value]) => ({
        title: key,
        description: value
      }));
    }
    
    return [];
  };

  // Extract recommendations
  const extractRecommendations = () => {
    return insights?.analysis?.recommendations || 
           insights?.recommendations || 
           [];
  };

  // Extract metrics
  const extractMetrics = () => {
    const metrics = 
      insights?.analysis?.keyMetrics || 
      insights?.keyMetrics || 
      insights?.metrics || 
      {};
    
    if (Array.isArray(metrics)) {
      return metrics;
    }
    
    // Convert object to array
    return Object.entries(metrics).map(([key, value]) => ({
      label: key,
      value: value
    }));
  };

  const keyInsights = extractKeyInsights();
  const recommendations = extractRecommendations();
  const metrics = extractMetrics();

  return (
    <Dialog open={true} onOpenChange={onClose}>
      <DialogContent className="max-w-4xl max-h-[80vh] overflow-hidden">
        <DialogHeader className="border-b pb-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-purple-100 to-blue-100 rounded-lg flex items-center justify-center">
                <Lightbulb className="w-5 h-5 text-purple-600" />
              </div>
              <div>
                <DialogTitle className="text-xl">Business Intelligence Insights</DialogTitle>
                <DialogDescription className="text-sm">
                  Comprehensive analysis and recommendations
                </DialogDescription>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Button variant="outline" size="sm">
                <Share2 className="w-4 h-4 mr-2" />
                Share
              </Button>
              <Button variant="outline" size="sm">
                <Download className="w-4 h-4 mr-2" />
                Export
              </Button>
              <Button variant="ghost" size="sm" onClick={onClose}>
                <X className="w-4 h-4" />
              </Button>
            </div>
          </div>
        </DialogHeader>

        <Tabs defaultValue="overview" className="mt-4">
          <TabsList className="grid grid-cols-4 w-full">
            <TabsTrigger value="overview">
              <Info className="w-4 h-4 mr-2" />
              Overview
            </TabsTrigger>
            <TabsTrigger value="insights">
              <Lightbulb className="w-4 h-4 mr-2" />
              Key Insights
            </TabsTrigger>
            <TabsTrigger value="recommendations">
              <Target className="w-4 h-4 mr-2" />
              Recommendations
            </TabsTrigger>
            <TabsTrigger value="data">
              <BarChart3 className="w-4 h-4 mr-2" />
              Raw Data
            </TabsTrigger>
          </TabsList>

          <ScrollArea className="h-[500px] mt-4">
            <TabsContent value="overview" className="space-y-4">
              {/* Metrics Grid */}
              {metrics.length > 0 && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  {metrics.slice(0, 4).map((metric: any, index: number) => (
                    <Card key={index}>
                      <CardHeader className="pb-2">
                        <CardDescription className="text-xs">
                          {metric.label}
                        </CardDescription>
                      </CardHeader>
                      <CardContent>
                        <p className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                          {metric.value || '—'}
                        </p>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              )}

              {/* Summary Card */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <TrendingUp className="w-5 h-5 mr-2 text-purple-600" />
                    Analysis Summary
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-gray-600">
                    Based on the comprehensive analysis of your data, several key patterns and opportunities have been identified.
                  </p>
                  <div className="flex flex-wrap gap-2">
                    <Badge className="bg-green-100 text-green-700">
                      <CheckCircle className="w-3 h-3 mr-1" />
                      Data Quality: Good
                    </Badge>
                    <Badge className="bg-blue-100 text-blue-700">
                      <Info className="w-3 h-3 mr-1" />
                      Patterns Detected
                    </Badge>
                    <Badge className="bg-purple-100 text-purple-700">
                      <Target className="w-3 h-3 mr-1" />
                      {recommendations.length} Recommendations
                    </Badge>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="insights" className="space-y-4">
              {keyInsights.length > 0 ? (
                keyInsights.map((insight: any, index: number) => (
                  <Card key={index} className="hover:shadow-lg transition-shadow">
                    <CardHeader>
                      <CardTitle className="text-base flex items-start">
                        <ChevronRight className="w-5 h-5 mr-2 text-purple-600 flex-shrink-0 mt-0.5" />
                        <span>{insight.title || `Insight ${index + 1}`}</span>
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <p className="text-gray-600 text-sm">
                        {insight.description || insight}
                      </p>
                      {insight.impact && (
                        <div className="mt-3">
                          <Badge variant="outline" className="text-xs">
                            Impact: {insight.impact}
                          </Badge>
                        </div>
                      )}
                    </CardContent>
                  </Card>
                ))
              ) : (
                <Card>
                  <CardContent className="flex flex-col items-center justify-center py-12">
                    <AlertCircle className="w-12 h-12 text-gray-400 mb-3" />
                    <p className="text-gray-500">No insights available</p>
                  </CardContent>
                </Card>
              )}
            </TabsContent>

            <TabsContent value="recommendations" className="space-y-4">
              {recommendations.length > 0 ? (
                recommendations.map((rec: any, index: number) => (
                  <Card key={index} className="hover:shadow-lg transition-shadow">
                    <CardHeader>
                      <CardTitle className="text-base flex items-start">
                        <Target className="w-5 h-5 mr-2 text-blue-600 flex-shrink-0 mt-0.5" />
                        <span>{rec.title || `Action ${index + 1}`}</span>
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <p className="text-gray-600 text-sm">
                        {rec.description || rec}
                      </p>
                      <div className="flex items-center space-x-2 mt-3">
                        {rec.priority && (
                          <Badge 
                            variant="outline" 
                            className={`text-xs ${
                              rec.priority === 'high' ? 'border-red-200 text-red-700' :
                              rec.priority === 'medium' ? 'border-yellow-200 text-yellow-700' :
                              'border-green-200 text-green-700'
                            }`}
                          >
                            Priority: {rec.priority}
                          </Badge>
                        )}
                        {rec.effort && (
                          <Badge variant="outline" className="text-xs">
                            Effort: {rec.effort}
                          </Badge>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                ))
              ) : (
                <Card>
                  <CardContent className="flex flex-col items-center justify-center py-12">
                    <AlertCircle className="w-12 h-12 text-gray-400 mb-3" />
                    <p className="text-gray-500">No recommendations available</p>
                  </CardContent>
                </Card>
              )}
            </TabsContent>

            <TabsContent value="data" className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">
                    <FileText className="w-5 h-5 mr-2 inline" />
                    Raw Data Structure
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-96 w-full rounded border p-4 bg-gray-50">
                    <pre className="text-xs text-gray-700">
                      {JSON.stringify(insights, null, 2)}
                    </pre>
                  </ScrollArea>
                </CardContent>
              </Card>
            </TabsContent>
          </ScrollArea>
        </Tabs>
      </DialogContent>
    </Dialog>
  );
};

export default InsightsSummary;