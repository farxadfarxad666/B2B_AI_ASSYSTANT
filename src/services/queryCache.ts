interface CachedQueryResult {
  queryId: string;
  question: string;
  result: any[];
  generatedSql: string;
  rowCount: number;
  executionTime: number;
  timestamp: Date;
  connectionId?: string;
  status: 'completed' | 'failed' | 'processing';
}

class QueryCacheService {
  private cache: Map<string, CachedQueryResult> = new Map();
  private maxCacheSize = 50; // Keep last 50 queries
  private maxCacheAge = 1000 * 60 * 30; // 30 minutes

  storeResult(queryId: string, queryResult: {
    question: string;
    result: any[];
    generatedSql?: string;
    rowCount?: number;
    executionTime?: number;
    connectionId?: string;
    status?: 'completed' | 'failed' | 'processing';
  }): void {
    const cachedResult: CachedQueryResult = {
      queryId,
      question: queryResult.question,
      result: queryResult.result || [],
      generatedSql: queryResult.generatedSql || '',
      rowCount: queryResult.rowCount || queryResult.result?.length || 0,
      executionTime: queryResult.executionTime || 0,
      connectionId: queryResult.connectionId,
      status: queryResult.status || 'completed',
      timestamp: new Date()
    };

    this.cache.set(queryId, cachedResult);
    
    this.cleanOldEntries();

    console.log(`Cached query result: ${queryId} (${cachedResult.rowCount} records)`);
  }

  private getResult(queryId: string): CachedQueryResult | null {
    const cached = this.cache.get(queryId);
    
    if (!cached) {
      return null;
    }

    const age = Date.now() - cached.timestamp.getTime();
    if (age > this.maxCacheAge) {
      this.cache.delete(queryId);
      console.log(`Removed expired cache entry: ${queryId}`);
      return null;
    }

    console.log(`Using cached data for query: ${queryId}`);
    return cached;
  }

  private getLatestForConnection(connectionId?: string): CachedQueryResult | null {
    const entries = Array.from(this.cache.values())
      .filter(entry => !connectionId || entry.connectionId === connectionId)
      .sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime());

    return entries.length > 0 ? entries[0] : null;
  }

  getCachedDataForInsights(queryId?: string, connectionId?: string): {
    data: any[];
    query: string;
    metadata: {
      rowCount: number;
      executionTime: number;
      timestamp: Date;
    };
  } | null {
    let cached: CachedQueryResult | null = null;

    if (queryId) {
      cached = this.getResult(queryId);
    } else if (connectionId) {
      cached = this.getLatestForConnection(connectionId);
    }

    if (!cached) {
      return null;
    }

    return {
      data: cached.result,
      query: cached.question,
      metadata: {
        rowCount: cached.rowCount,
        executionTime: cached.executionTime,
        timestamp: cached.timestamp
      }
    };
  }


  private cleanOldEntries(): void {
    if (this.cache.size <= this.maxCacheSize) {
      return;
    }

    const entries = Array.from(this.cache.entries())
      .sort(([, a], [, b]) => a.timestamp.getTime() - b.timestamp.getTime());

    const toRemove = entries.slice(0, this.cache.size - this.maxCacheSize);
    toRemove.forEach(([queryId]) => {
      this.cache.delete(queryId);
    });

    if (toRemove.length > 0) {
      console.log(`Cleaned ${toRemove.length} old cache entries`);
    }
  }

  private getApproximateCacheSize(): number {
    let size = 0;
    this.cache.forEach((entry) => {
      size += JSON.stringify(entry).length * 2; // Rough char to byte conversion
    });
    return size;
  }
}

export const queryCache = new QueryCacheService();
export type { CachedQueryResult };