import React from 'react';
import ShadcnMiniChart from './ShadcnMiniChart';
import { 
  BuildingOffice2Icon, 
  UserGroupIcon, 
  CurrencyDollarIcon,
  ChartBarIcon,
  ClockIcon,
  EyeIcon,
  ChartPieIcon,
  CalendarIcon,
  DocumentTextIcon,
  SparklesIcon,
  ArrowTrendingUpIcon
} from '@heroicons/react/24/outline';

interface ChatDataPreviewProps {
  queryResult: any;
  onViewFullInsights: () => void;
  executionTime?: number;
  rowCount?: number;
}

const ChatDataPreview: React.FC<ChatDataPreviewProps> = ({ 
  queryResult, 
  onViewFullInsights,
  executionTime,
  rowCount 
}) => {
  
  // Analyze the actual data structure
  const analyzeDataStructure = (data: any[]) => {
    if (!data || !data.length) return null;
    
    const firstRow = data[0];
    const fields = Object.keys(firstRow);
    
    // Detect field types and patterns
    const fieldInfo = fields.map(field => {
      const values = data.map(row => row[field]);
      const sampleValue = values[0];
      
      let fieldType = 'text';
      if (field.toLowerCase().includes('date') || field.toLowerCase().includes('time')) {
        fieldType = 'date';
      } else if (field.toLowerCase().includes('price') || field.toLowerCase().includes('cost') || 
                 field.toLowerCase().includes('total') || field.toLowerCase().includes('amount')) {
        fieldType = 'money';
      } else if (field.toLowerCase().includes('count') || field.toLowerCase().includes('quantity') || 
                 field.toLowerCase().includes('id') || typeof sampleValue === 'number') {
        fieldType = 'number';
      }
      
      return {
        field,
        fieldType,
        sampleValues: values.slice(0, 3),
        uniqueCount: new Set(values).size
      };
    });
    
    return {
      totalRecords: data.length,
      fields: fieldInfo,
      summary: generateDataSummary(data, fieldInfo)
    };
  };
  
  // Generate smart summary based on actual data
  const generateDataSummary = (data: any[], fieldInfo: any[]) => {
    const summary: any = {};
    
    // Find the main identifier field
    const nameFields = fieldInfo.filter(f => 
      f.field.toLowerCase().includes('name') || 
      f.field.toLowerCase().includes('title') ||
      f.field.toLowerCase().includes('description')
    );
    
    const mainNameField = nameFields[0]?.field || fieldInfo[0]?.field;
    
    // Count occurrences of each unique value
    const valueCounts: { [key: string]: number } = {};
    data.forEach(row => {
      const value = row[mainNameField];
      if (value) {
        valueCounts[value] = (valueCounts[value] || 0) + 1;
      }
    });
    
    // Create distribution data
    const distribution = Object.entries(valueCounts)
      .sort((a, b) => b[1] - a[1])
      .map(([label, count]) => ({
        label: label.toString().substring(0, 25),
        value: count,
        percentage: (count / data.length) * 100
      }));
    
    summary.distribution = distribution;
    summary.mainField = mainNameField;
    
    // Check for numeric aggregations
    const numericFields = fieldInfo.filter(f => f.fieldType === 'number' || f.fieldType === 'money');
    if (numericFields.length > 0) {
      summary.aggregates = {};
      numericFields.forEach(field => {
        const values = data.map(r => parseFloat(r[field.field]) || 0);
        summary.aggregates[field.field] = {
          sum: values.reduce((a, b) => a + b, 0),
          avg: values.reduce((a, b) => a + b, 0) / values.length,
          min: Math.min(...values),
          max: Math.max(...values)
        };
      });
    }
    
    return summary;
  };
  
  // Log the actual data we're receiving
  console.log('ChatDataPreview received data:', queryResult);
  console.log('Data length:', queryResult?.length);
  
  const dataStructure = analyzeDataStructure(queryResult);
  
  if (!dataStructure) {
    return (
      <div className="mt-4 p-4 bg-gray-50 rounded-xl border border-gray-200">
        <p className="text-gray-500">No data to display</p>
      </div>
    );
  }
  
  // Create charts based on actual data
  const charts = [];
  
  // Main distribution chart (pie chart for categorical data)
  if (dataStructure.summary.distribution && dataStructure.summary.distribution.length > 0) {
    const dist = dataStructure.summary.distribution;
    
    // If we have many unique values, show top items as bar chart
    if (dist.length > 8) {
      charts.push({
        title: `${dataStructure.summary.mainField} Distribution`,
        type: 'bar' as const,
        data: dist.slice(0, 10).map((item, idx) => ({
          ...item,
          color: getColorForIndex(idx)
        })),
        icon: <ChartBarIcon className="w-4 h-4" />
      });
    } else {
      // For fewer items, show as pie chart
      charts.push({
        title: `${dataStructure.summary.mainField} Breakdown`,
        type: 'pie' as const,
        data: dist.map((item, idx) => ({
          ...item,
          color: getColorForIndex(idx)
        })),
        icon: <ChartPieIcon className="w-4 h-4" />
      });
    }
  }
  
  // Add numeric aggregations as metrics
  if (dataStructure.summary.aggregates) {
    const metrics = Object.entries(dataStructure.summary.aggregates).slice(0, 4).map(([field, stats]: [string, any]) => ({
      label: field,
      value: stats.sum > 1000 ? `${(stats.sum / 1000).toFixed(1)}K` : stats.sum.toFixed(0),
      subtitle: `Avg: ${stats.avg.toFixed(1)}`,
      color: getColorForIndex(0)
    }));
    
    if (metrics.length > 0) {
      charts.push({
        title: 'Key Metrics',
        type: 'metric' as const,
        data: metrics,
        icon: <ArrowTrendingUpIcon className="w-4 h-4" />
      });
    }
  }
  
  // Helper function for colors
  function getColorForIndex(index: number): string {
    const colors = [
      'bg-blue-500', 'bg-green-500', 'bg-purple-500', 'bg-yellow-500', 
      'bg-red-500', 'bg-indigo-500', 'bg-pink-500', 'bg-orange-500',
      'bg-teal-500', 'bg-cyan-500', 'bg-emerald-500', 'bg-rose-500',
      'bg-violet-500', 'bg-fuchsia-500', 'bg-lime-500', 'bg-amber-500',
      'bg-sky-500', 'bg-slate-500', 'bg-gray-500', 'bg-zinc-500'
    ];
    return colors[index % colors.length];
  }
  
  return (
    <div className="mt-4 space-y-4">
      {/* Data Overview Header */}
      <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl p-4 border border-blue-200">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center space-x-2">
            <SparklesIcon className="w-5 h-5 text-indigo-600" />
            <h3 className="text-lg font-semibold text-gray-900">Data Analysis Results</h3>
          </div>
          <div className="flex items-center space-x-4 text-sm">
            <span className="flex items-center text-gray-600">
              <DocumentTextIcon className="w-4 h-4 mr-1" />
              {dataStructure.totalRecords} records
            </span>
            {executionTime && (
              <span className="flex items-center text-gray-600">
                <ClockIcon className="w-4 h-4 mr-1" />
                {executionTime}ms
              </span>
            )}
          </div>
        </div>
        
        {/* Field Information */}
        <div className="grid grid-cols-2 md:grid-cols-3 gap-2 mb-4">
          {dataStructure.fields.slice(0, 6).map((field, idx) => (
            <div key={idx} className={`px-3 py-2 rounded-lg text-sm ${
              field.fieldType === 'date' ? 'bg-blue-100 text-blue-700' :
              field.fieldType === 'money' ? 'bg-green-100 text-green-700' :
              field.fieldType === 'number' ? 'bg-purple-100 text-purple-700' :
              'bg-gray-100 text-gray-700'
            }`}>
              <div className="font-medium">{field.field}</div>
              <div className="text-xs opacity-75">
                {field.fieldType === 'date' ? '📅 Date' :
                 field.fieldType === 'money' ? '💰 Currency' :
                 field.fieldType === 'number' ? '🔢 Number' :
                 '📝 Text'} • {field.uniqueCount} unique
              </div>
            </div>
          ))}
        </div>
        
        {/* Charts */}
        <div className={`grid ${charts.length > 1 ? 'md:grid-cols-2' : ''} gap-4`}>
          {charts.map((chart, index) => (
            <div key={index} className="bg-white rounded-lg p-4 border border-gray-200">
              <div className="flex items-center space-x-2 mb-3">
                {chart.icon}
                <h4 className="font-semibold text-gray-800">{chart.title}</h4>
              </div>
              <ShadcnMiniChart 
                type={chart.type}
                data={chart.data}
                title=""
              />
            </div>
          ))}
        </div>
        
        {/* Sample Data Preview */}
        <div className="mt-4">
          <div className="text-sm font-medium text-gray-700 mb-2">Sample Records:</div>
          <div className="bg-white rounded-lg p-3 text-xs font-mono overflow-x-auto">
            <table className="min-w-full">
              <thead>
                <tr className="border-b">
                  {dataStructure.fields.slice(0, 5).map((field, idx) => (
                    <th key={idx} className="px-2 py-1 text-left text-gray-600">{field.field}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {queryResult.slice(0, 3).map((row: any, idx: number) => (
                  <tr key={idx} className="border-b">
                    {dataStructure.fields.slice(0, 5).map((field, fidx) => (
                      <td key={fidx} className="px-2 py-1 text-gray-800">
                        {formatCellValue(row[field.field], field.fieldType)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        
        {/* View Full Dashboard Button */}
        <button
          onClick={onViewFullInsights}
          className="mt-4 w-full bg-gradient-to-r from-indigo-600 to-blue-600 text-white px-4 py-3 rounded-lg font-medium hover:from-indigo-700 hover:to-blue-700 transition-all transform hover:scale-[1.02] shadow-lg flex items-center justify-center space-x-2"
        >
          <EyeIcon className="w-5 h-5" />
          <span>View Full Analysis Dashboard</span>
        </button>
      </div>
    </div>
  );
};

// Format cell values based on type
function formatCellValue(value: any, fieldType: string): string {
  if (value === null || value === undefined) return '-';
  
  if (fieldType === 'date') {
    try {
      return new Date(value).toLocaleDateString();
    } catch {
      return value.toString();
    }
  }
  
  if (fieldType === 'money') {
    return `$${parseFloat(value).toFixed(2)}`;
  }
  
  if (fieldType === 'number') {
    return parseFloat(value).toLocaleString();
  }
  
  return value.toString().substring(0, 50);
}

export default ChatDataPreview;