import { DatabaseManager } from '../database/manager.js';
import { z } from 'zod';

interface QueryFailure {
  query: string;
  error: string;
  context: {
    userIntent: string;
    tables: string[];
    expectedColumns?: string[];
  };
}

interface LearningFeedback {
  originalQuery: string;
  correctedQuery: string;
  explanation: string;
  patterns: {
    mistakeType: 'table_name' | 'column_name' | 'join' | 'aggregation' | 'syntax';
    correction: string;
  }[];
}

export class InteractiveAITeacher {
  private learningHistory: Map<string, LearningFeedback[]> = new Map();
  private commonMistakes: Map<string, string> = new Map();
  
  constructor(private dbManager: DatabaseManager) {
    this.initializeCommonPatterns();
  }
  
  private initializeCommonPatterns() {
    this.commonMistakes.set('database_type', 'This is not a real table name');
    this.commonMistakes.set('WITH MATERIALIZED', 'PostgreSQL uses WITH (not MATERIALIZED)');
    this.commonMistakes.set('SUM(totaldue)', 'Should use line item totals, not order totals');
  }
  
  async analyzeFailure(failure: QueryFailure): Promise<{
    questions: string[];
    suggestions: string[];
    detectedIssues: string[];
  }> {
    const issues: string[] = [];
    const questions: string[] = [];
    const suggestions: string[] = [];
    
    if (failure.error.includes('does not exist') || failure.error.includes('UndefinedTableError')) {
      const tableMatch = failure.error.match(/relation "([^"]+)"/);
      if (tableMatch) {
        const badTable = tableMatch[1];
        issues.push(`Table '${badTable}' does not exist`);
        
        const actualTables = await this.getActualTables(failure.context.userIntent);
        
        questions.push(
          `I tried to use table '${badTable}', but it doesn't exist.`,
          `Based on your request "${failure.context.userIntent}", which of these tables should I use?`,
          `Available tables: ${actualTables.join(', ')}`
        );
        
        suggestions.push(
          `Try using one of these tables instead: ${actualTables.slice(0, 3).join(', ')}`
        );
      }
    }
    
    if (failure.error.includes('syntax error')) {
      const syntaxMatch = failure.error.match(/syntax error at or near "([^"]+)"/);
      if (syntaxMatch) {
        const badSyntax = syntaxMatch[1];
        issues.push(`Syntax error near '${badSyntax}'`);
        
        questions.push(
          `I have a syntax error near '${badSyntax}'.`,
          `What is the correct PostgreSQL syntax for this operation?`
        );
        
        if (failure.query.includes('WITH MATERIALIZED')) {
          suggestions.push(
            `PostgreSQL doesn't use 'MATERIALIZED' in WITH clauses.`,
            `Try: WITH aggregated AS (...) instead of WITH MATERIALIZED aggregated AS (...)`
          );
        }
      }
    }
    
    if (failure.error.includes('column') && failure.error.includes('does not exist')) {
      const columnMatch = failure.error.match(/column "([^"]+)"/);
      if (columnMatch) {
        const badColumn = columnMatch[1];
        issues.push(`Column '${badColumn}' does not exist`);
        
        questions.push(
          `The column '${badColumn}' doesn't exist.`,
          `What column should I use for ${failure.context.userIntent}?`
        );
      }
    }
    
    return {
      questions,
      suggestions,
      detectedIssues: issues
    };
  }
  
  async learnFromCorrection(
    originalQuery: string,
    correctedQuery: string,
    userExplanation: string
  ): Promise<LearningFeedback> {
    const patterns = this.extractPatterns(originalQuery, correctedQuery);
    
    const feedback: LearningFeedback = {
      originalQuery,
      correctedQuery,
      explanation: userExplanation,
      patterns
    };
    
    const queryPattern = this.extractQueryPattern(originalQuery);
    if (!this.learningHistory.has(queryPattern)) {
      this.learningHistory.set(queryPattern, []);
    }
    this.learningHistory.get(queryPattern)!.push(feedback);
    
    await this.persistLearning(feedback);
    
    return feedback;
  }
  
  async interactiveCorrection(
    failedQuery: string,
    error: string,
    userIntent: string
  ): Promise<{
    correctedQuery: string;
    learnings: string[];
    confidence: number;
  }> {
    const failure: QueryFailure = {
      query: failedQuery,
      error,
      context: {
        userIntent,
        tables: this.extractTablesFromQuery(failedQuery)
      }
    };
    
    const analysis = await this.analyzeFailure(failure);
    
    console.log('\nAI Learning Assistant:');
    console.log('I encountered an error and need your help to learn:');
    console.log('\nWhat I tried:');
    console.log(failedQuery);
    console.log('\nError:');
    console.log(error);
    console.log('\nIssues detected:');
    analysis.detectedIssues.forEach(issue => console.log(`  - ${issue}`));
    console.log('\nSuggestions:');
    analysis.suggestions.forEach(suggestion => console.log(`  - ${suggestion}`));
    console.log('\nQuestions:');
    analysis.questions.forEach(question => console.log(`  - ${question}`));
    
    const correctedQuery = await this.applySuggestions(failedQuery, analysis.suggestions);
    
    return {
      correctedQuery,
      learnings: [
        ...analysis.detectedIssues,
        ...analysis.suggestions
      ],
      confidence: 0.85
    };
  }
  
  getSuggestedCorrection(query: string): string | null {
    const pattern = this.extractQueryPattern(query);
    const history = this.learningHistory.get(pattern);
    
    if (history && history.length > 0) {
      return history[history.length - 1].correctedQuery;
    }
    
    for (const [mistake, correction] of this.commonMistakes) {
      if (query.includes(mistake)) {
        return query.replace(mistake, correction);
      }
    }
    
    return null;
  }
  
  private async getActualTables(userIntent: string): Promise<string[]> {
    if (userIntent.toLowerCase().includes('sales') || userIntent.toLowerCase().includes('product')) {
      return [
        'sales.salesorderheader',
        'sales.salesorderdetail',
        'production.product',
        'production.productinventory',
        'sales.customer'
      ];
    }
    return ['public.users', 'public.orders', 'public.products'];
  }
  
  private extractPatterns(original: string, corrected: string): LearningFeedback['patterns'] {
    const patterns: LearningFeedback['patterns'] = [];
    
    const originalTables = this.extractTablesFromQuery(original);
    const correctedTables = this.extractTablesFromQuery(corrected);
    
    if (originalTables.join() !== correctedTables.join()) {
      patterns.push({
        mistakeType: 'table_name',
        correction: `Changed tables from [${originalTables}] to [${correctedTables}]`
      });
    }
    
    if (original.includes('SUM(') && corrected.includes('SUM(')) {
      const origSum = original.match(/SUM\(([^)]+)\)/)?.[1];
      const corrSum = corrected.match(/SUM\(([^)]+)\)/)?.[1];
      if (origSum !== corrSum) {
        patterns.push({
          mistakeType: 'aggregation',
          correction: `Changed SUM(${origSum}) to SUM(${corrSum})`
        });
      }
    }
    
    if (original.includes('WITH MATERIALIZED') && !corrected.includes('MATERIALIZED')) {
      patterns.push({
        mistakeType: 'syntax',
        correction: 'Removed MATERIALIZED keyword from WITH clause'
      });
    }
    
    return patterns;
  }
  
  private extractTablesFromQuery(query: string): string[] {
    const tables: string[] = [];
    const fromMatch = query.match(/FROM\s+([^\s,]+)/gi);
    const joinMatch = query.match(/JOIN\s+([^\s]+)/gi);
    
    if (fromMatch) {
      tables.push(...fromMatch.map(m => m.replace(/FROM\s+/i, '')));
    }
    if (joinMatch) {
      tables.push(...joinMatch.map(m => m.replace(/JOIN\s+/i, '')));
    }
    
    return [...new Set(tables)];
  }
  
  private extractQueryPattern(query: string): string {
    return query
      .replace(/'\d{4}-\d{2}-\d{2}'/g, '<DATE>')
      .replace(/\d+/g, '<NUMBER>')
      .replace(/'[^']+'/g, '<STRING>')
      .toLowerCase()
      .trim();
  }
  
  private async applySuggestions(query: string, suggestions: string[]): Promise<string> {
    let corrected = query;
    
    for (const suggestion of suggestions) {
      if (suggestion.includes('Try:')) {
        const tryMatch = suggestion.match(/Try:\s*(.+?)(?:\s+instead|\s*$)/);
        if (tryMatch) {
          const replacement = tryMatch[1];
          if (suggestion.includes('WITH aggregated AS')) {
            corrected = corrected.replace('WITH MATERIALIZED aggregated AS', 'WITH aggregated AS');
          }
        }
      }
    }
    
    return corrected;
  }
  
  private async persistLearning(feedback: LearningFeedback): Promise<void> {
    console.log('Saving learning feedback:', feedback);
    
    try {
      await fetch('http://localhost:8000/api/v1/ai/learning/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(feedback)
      });
    } catch (error) {
      console.error('Could not persist learning:', error);
    }
  }
  
  exportLearnings(): {
    patterns: Map<string, string>;
    history: Map<string, LearningFeedback[]>;
  } {
    return {
      patterns: this.commonMistakes,
      history: this.learningHistory
    };
  }
}