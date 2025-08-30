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

  /**
   * Store query result in cache
   */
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
    
    // Clean old entries if cache is too large
    this.cleanOldEntries();

    console.log(`🗄️ Cached query result: ${queryId} (${cachedResult.rowCount} records)`);
  }

  /**
   * Get cached query result
   */
  getResult(queryId: string): CachedQueryResult | null {
    const cached = this.cache.get(queryId);
    
    if (!cached) {
      return null;
    }

    // Check if cache entry is too old
    const age = Date.now() - cached.timestamp.getTime();
    if (age > this.maxCacheAge) {
      this.cache.delete(queryId);
      console.log(`🗑️ Removed expired cache entry: ${queryId}`);
      return null;
    }

    console.log(`💾 Using cached data for query: ${queryId}`);
    return cached;
  }

  /**
   * Get the most recent query result for a connection
   */
  getLatestForConnection(connectionId?: string): CachedQueryResult | null {
    const entries = Array.from(this.cache.values())
      .filter(entry => !connectionId || entry.connectionId === connectionId)
      .sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime());

    return entries.length > 0 ? entries[0] : null;
  }

  /**
   * Check if query result is cached and fresh
   */
  isCached(queryId: string): boolean {
    return this.getResult(queryId) !== null;
  }

  /**
   * Get cached data for View Insights dashboard
   */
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

  /**
   * Search cached queries by question similarity
   */
  findSimilarQuery(question: string, connectionId?: string): CachedQueryResult | null {
    const entries = Array.from(this.cache.values())
      .filter(entry => entry.status === 'completed')
      .filter(entry => !connectionId || entry.connectionId === connectionId);

    // Simple similarity check - could be enhanced with better algorithms
    const questionWords = question.toLowerCase().split(' ');
    
    for (const entry of entries) {
      const entryWords = entry.question.toLowerCase().split(' ');
      const commonWords = questionWords.filter(word => entryWords.includes(word));
      
      // If 70% of words match, consider it similar
      if (commonWords.length / questionWords.length >= 0.7) {
        console.log(`🔍 Found similar cached query: "${entry.question}"`);
        return entry;
      }
    }

    return null;
  }

  /**
   * Clear specific query from cache
   */
  clearQuery(queryId: string): boolean {
    const deleted = this.cache.delete(queryId);
    if (deleted) {
      console.log(`🗑️ Cleared cache for query: ${queryId}`);
    }
    return deleted;
  }

  /**
   * Clear all cached data
   */
  clearAll(): void {
    this.cache.clear();
    console.log('🗑️ Cleared all cached query results');
  }

  /**
   * Get cache statistics
   */
  getStats(): {
    totalQueries: number;
    cacheSize: number;
    oldestEntry?: Date;
    newestEntry?: Date;
  } {
    const entries = Array.from(this.cache.values());
    const timestamps = entries.map(e => e.timestamp);
    
    return {
      totalQueries: entries.length,
      cacheSize: this.getApproximateCacheSize(),
      oldestEntry: timestamps.length > 0 ? new Date(Math.min(...timestamps.map(d => d.getTime()))) : undefined,
      newestEntry: timestamps.length > 0 ? new Date(Math.max(...timestamps.map(d => d.getTime()))) : undefined
    };
  }

  private cleanOldEntries(): void {
    if (this.cache.size <= this.maxCacheSize) {
      return;
    }

    // Convert to array and sort by timestamp (oldest first)
    const entries = Array.from(this.cache.entries())
      .sort(([, a], [, b]) => a.timestamp.getTime() - b.timestamp.getTime());

    // Remove oldest entries until we're within the limit
    const toRemove = entries.slice(0, this.cache.size - this.maxCacheSize);
    toRemove.forEach(([queryId]) => {
      this.cache.delete(queryId);
    });

    if (toRemove.length > 0) {
      console.log(`🗑️ Cleaned ${toRemove.length} old cache entries`);
    }
  }

  private getApproximateCacheSize(): number {
    // Rough estimation of cache size in bytes
    let size = 0;
    this.cache.forEach((entry) => {
      size += JSON.stringify(entry).length * 2; // Rough char to byte conversion
    });
    return size;
  }
}

export const queryCache = new QueryCacheService();
export type { CachedQueryResult };