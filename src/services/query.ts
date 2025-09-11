import api from './api';

export interface QueryRequest {
  question: string;
  connection_id?: string;
  tenant_id: string;
  auto_visualize?: boolean;  // Enable intelligent chart generation
  session_id?: string;  // For conversation context
}

export interface QueryResponse {
  id: string;  // Backend returns 'id', not 'query_id'
  query_id?: string;  // Keep for backward compatibility
  status: 'processing' | 'completed' | 'failed' | 'pending' | 'discovering_schema';
  question: string;
  generated_sql?: string;
  result_preview?: any[];
  data?: any[];  // Add data field that backend returns
  result?: any[];  // Alternative field name
  columns?: string[];  // Column names
  row_count?: number;
  execution_time_ms?: number;
  error_message?: string;
  message?: string;
  created_at: string;
  cached?: boolean;
  processing_details?: {
    stage?: string;
    progress?: number;
    message?: string;
    professional_message?: string;
    substatus?: string;
  };
  conversational_response?: {
    conversational: boolean;
    intent?: string;
    response: string;
    suggestions?: string[];
    confidence?: number;
  };
  // Advanced visualization data from backend
  visualizations?: Array<{
    primary: {
      type: string;
      data?: any;
      config?: any;
      figure?: any;
      html?: string;
    };
    alternatives: Array<{
      type: string;
      confidence: number;
      reasoning: string;
    }>;
    insights: string[];
    interactive_features?: any;
    confidence?: number;
  }>;
  // Query intent and context
  query_intent?: {
    type: string;
    confidence: number;
  };
  context?: {
    session_id?: string;
    has_context?: boolean;
    conversation_length?: number;
  };
}

export interface QueryResult {
  data: any[];
  columns: string[];
  row_count: number;
  execution_time_ms: number;
  query_id: string;
  cached: boolean;
  created_at: string;
}

export class QueryService {
  async submitQuery(request: QueryRequest): Promise<QueryResponse> {
    const response = await api.post('/queries/ask', request);
    return response.data;
  }

  async getQueryStatus(queryId: string): Promise<QueryResponse> {
    const response = await api.get(`/queries/${queryId}`);
    return response.data;
  }

  async getQueryResult(queryId: string): Promise<QueryResult> {
    const response = await api.get(`/queries/${queryId}/result`);
    return response.data;
  }

  async getUserQueries(limit = 50): Promise<QueryResponse[]> {
    const response = await api.get('/queries/history', {
      params: { limit }
    });
    return response.data;
  }

  async cancelQuery(queryId: string): Promise<void> {
    await api.post(`/queries/${queryId}/cancel`);
  }

  // Real-time query status polling
  async pollQueryStatus(
    queryId: string, 
    onStatusUpdate: (status: QueryResponse) => void,
    intervalMs = 2000,
    maxRetries = 30
  ): Promise<QueryResponse> {
    let retries = 0;
    
    return new Promise((resolve, reject) => {
      const poll = async () => {
        try {
          const status = await this.getQueryStatus(queryId);
          onStatusUpdate(status);

          if (status.status === 'completed' || status.status === 'failed') {
            resolve(status);
            return;
          }

          if (retries >= maxRetries) {
            reject(new Error('Query polling timeout'));
            return;
          }

          retries++;
          setTimeout(poll, intervalMs);
        } catch (error) {
          reject(error);
        }
      };

      poll();
    });
  }
}

export const queryService = new QueryService();