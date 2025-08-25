import { DatabaseSchema, Table, Column, Relationship } from './schema.js';

export interface GeneratedQuery {
  sql: string;
  description: string;
  complexity: 'simple' | 'medium' | 'complex';
  estimatedRows?: string;
  tablesUsed: string[];
  type: 'SELECT' | 'COUNT' | 'AGGREGATE' | 'JOIN' | 'SUBQUERY';
}

export interface BusinessContext {
  domainType: string;
  entities: BusinessEntity[];
  relationships: BusinessRelationship[];
  commonQueries: string[];
  kpiSuggestions: string[];
  insights: string[];
}

export interface BusinessEntity {
  tableName: string;
  businessName: string;
  purpose: string;
  keyFields: string[];
  category: 'transaction' | 'master' | 'reference' | 'audit' | 'configuration';
}

export interface BusinessRelationship {
  description: string;
  tables: string[];
  type: 'one-to-many' | 'many-to-many' | 'one-to-one';
}

export class QueryGenerator {
  
  async generateQueries(
    description: string, 
    schema: DatabaseSchema, 
    complexity: string = 'medium'
  ): Promise<GeneratedQuery[]> {
    const queries: GeneratedQuery[] = [];
    
    // Analyze the description to understand intent
    const intent = this.analyzeIntent(description);
    const relevantTables = this.findRelevantTables(description, schema);
    
    switch (intent.type) {
      case 'COUNT':
        queries.push(...this.generateCountQueries(intent, relevantTables, schema));
        break;
      case 'AGGREGATE':
        queries.push(...this.generateAggregateQueries(intent, relevantTables, schema));
        break;
      case 'FILTER':
        queries.push(...this.generateFilterQueries(intent, relevantTables, schema));
        break;
      case 'JOIN':
        queries.push(...this.generateJoinQueries(intent, relevantTables, schema));
        break;
      case 'TREND':
        queries.push(...this.generateTrendQueries(intent, relevantTables, schema));
        break;
      default:
        queries.push(...this.generateGenericQueries(description, relevantTables, schema));
    }

    // Sort by complexity and relevance
    return queries
      .filter(q => complexity === 'simple' ? q.complexity !== 'complex' : true)
      .slice(0, complexity === 'simple' ? 3 : 5);
  }

  private analyzeIntent(description: string): { type: string; keywords: string[]; timeframe?: string } {
    const lowerDesc = description.toLowerCase();
    const keywords = lowerDesc.split(/\s+/);

    // Count intentions
    if (keywords.some(k => ['count', 'how many', 'number of', 'total'].includes(k))) {
      return { type: 'COUNT', keywords };
    }

    // Aggregate intentions
    if (keywords.some(k => ['sum', 'average', 'avg', 'max', 'min', 'total', 'revenue', 'sales'].includes(k))) {
      return { type: 'AGGREGATE', keywords };
    }

    // Filter intentions
    if (keywords.some(k => ['where', 'filter', 'show', 'get', 'find', 'with'].includes(k))) {
      return { type: 'FILTER', keywords };
    }

    // Join intentions
    if (keywords.some(k => ['join', 'combine', 'with', 'and', 'related', 'associated'].includes(k))) {
      return { type: 'JOIN', keywords };
    }

    // Trend intentions
    if (keywords.some(k => ['trend', 'over time', 'monthly', 'daily', 'yearly', 'growth', 'change'].includes(k))) {
      return { type: 'TREND', keywords };
    }

    return { type: 'GENERIC', keywords };
  }

  private findRelevantTables(description: string, schema: DatabaseSchema): Table[] {
    const lowerDesc = description.toLowerCase();
    const relevantTables: Table[] = [];

    for (const table of schema.tables) {
      const tableName = table.name.toLowerCase();
      
      // Direct table name match
      if (lowerDesc.includes(tableName)) {
        relevantTables.push(table);
        continue;
      }

      // Business entity matching
      const businessTerms = this.getBusinessTerms(tableName);
      if (businessTerms.some(term => lowerDesc.includes(term))) {
        relevantTables.push(table);
        continue;
      }

      // Column name matching
      const hasRelevantColumns = table.columns.some(col => 
        lowerDesc.includes(col.name.toLowerCase())
      );
      
      if (hasRelevantColumns) {
        relevantTables.push(table);
      }
    }

    return relevantTables.length > 0 ? relevantTables : schema.tables.slice(0, 3);
  }

  private getBusinessTerms(tableName: string): string[] {
    const terms = [tableName];
    
    // Common business term mappings
    const businessMappings: { [key: string]: string[] } = {
      'users': ['user', 'customer', 'client', 'person', 'people'],
      'orders': ['order', 'purchase', 'transaction', 'sale'],
      'products': ['product', 'item', 'merchandise', 'goods'],
      'customers': ['customer', 'client', 'user', 'buyer'],
      'sales': ['sale', 'revenue', 'income', 'earnings'],
      'invoices': ['invoice', 'bill', 'receipt'],
      'employees': ['employee', 'staff', 'worker', 'personnel']
    };

    for (const [key, synonyms] of Object.entries(businessMappings)) {
      if (tableName.includes(key)) {
        terms.push(...synonyms);
      }
    }

    return terms;
  }

  private generateCountQueries(intent: any, tables: Table[], schema: DatabaseSchema): GeneratedQuery[] {
    const queries: GeneratedQuery[] = [];

    for (const table of tables.slice(0, 2)) {
      queries.push({
        sql: `SELECT COUNT(*) as total_${table.name} FROM ${table.name};`,
        description: `Count total number of records in ${table.name}`,
        complexity: 'simple',
        tablesUsed: [table.name],
        type: 'COUNT',
        estimatedRows: '1'
      });

      // Count by status/type columns
      const statusColumns = table.columns.filter(col => 
        ['status', 'type', 'category', 'state'].some(term => 
          col.name.toLowerCase().includes(term)
        )
      );

      for (const col of statusColumns.slice(0, 1)) {
        queries.push({
          sql: `SELECT ${col.name}, COUNT(*) as count FROM ${table.name} GROUP BY ${col.name} ORDER BY count DESC;`,
          description: `Count of records by ${col.name} in ${table.name}`,
          complexity: 'simple',
          tablesUsed: [table.name],
          type: 'COUNT'
        });
      }
    }

    return queries;
  }

  private generateAggregateQueries(intent: any, tables: Table[], schema: DatabaseSchema): GeneratedQuery[] {
    const queries: GeneratedQuery[] = [];

    for (const table of tables.slice(0, 2)) {
      const numericColumns = table.columns.filter(col => 
        ['int', 'integer', 'decimal', 'numeric', 'float', 'double', 'money'].some(type =>
          col.type.toLowerCase().includes(type)
        )
      );

      for (const col of numericColumns.slice(0, 2)) {
        // Sum query
        queries.push({
          sql: `SELECT SUM(${col.name}) as total_${col.name} FROM ${table.name};`,
          description: `Total sum of ${col.name} from ${table.name}`,
          complexity: 'simple',
          tablesUsed: [table.name],
          type: 'AGGREGATE',
          estimatedRows: '1'
        });

        // Average query
        queries.push({
          sql: `SELECT AVG(${col.name}) as avg_${col.name} FROM ${table.name};`,
          description: `Average ${col.name} from ${table.name}`,
          complexity: 'simple',
          tablesUsed: [table.name],
          type: 'AGGREGATE',
          estimatedRows: '1'
        });
      }
    }

    return queries;
  }

  private generateFilterQueries(intent: any, tables: Table[], schema: DatabaseSchema): GeneratedQuery[] {
    const queries: GeneratedQuery[] = [];

    for (const table of tables.slice(0, 2)) {
      // Basic SELECT
      queries.push({
        sql: `SELECT * FROM ${table.name} LIMIT 100;`,
        description: `Get first 100 records from ${table.name}`,
        complexity: 'simple',
        tablesUsed: [table.name],
        type: 'SELECT',
        estimatedRows: '100'
      });

      // Date-based filters
      const dateColumns = table.columns.filter(col => 
        ['date', 'time', 'created', 'updated', 'modified'].some(term =>
          col.name.toLowerCase().includes(term)
        )
      );

      for (const col of dateColumns.slice(0, 1)) {
        queries.push({
          sql: `SELECT * FROM ${table.name} WHERE ${col.name} >= CURRENT_DATE - INTERVAL '30 days' ORDER BY ${col.name} DESC LIMIT 100;`,
          description: `Recent records from ${table.name} (last 30 days)`,
          complexity: 'medium',
          tablesUsed: [table.name],
          type: 'SELECT'
        });
      }
    }

    return queries;
  }

  private generateJoinQueries(intent: any, tables: Table[], schema: DatabaseSchema): GeneratedQuery[] {
    const queries: GeneratedQuery[] = [];

    // Find relationships between tables
    const relationships = schema.relationships.filter(rel =>
      tables.some(t => t.name === rel.fromTable) && 
      tables.some(t => t.name === rel.toTable)
    );

    for (const rel of relationships.slice(0, 2)) {
      const fromTable = tables.find(t => t.name === rel.fromTable);
      const toTable = tables.find(t => t.name === rel.toTable);

      if (fromTable && toTable) {
        queries.push({
          sql: `SELECT f.*, t.* FROM ${rel.fromTable} f JOIN ${rel.toTable} t ON f.${rel.fromColumn} = t.${rel.toColumn} LIMIT 100;`,
          description: `Join ${rel.fromTable} with ${rel.toTable}`,
          complexity: 'medium',
          tablesUsed: [rel.fromTable, rel.toTable],
          type: 'JOIN'
        });
      }
    }

    return queries;
  }

  private generateTrendQueries(intent: any, tables: Table[], schema: DatabaseSchema): GeneratedQuery[] {
    const queries: GeneratedQuery[] = [];

    for (const table of tables.slice(0, 1)) {
      const dateColumns = table.columns.filter(col => 
        ['date', 'time', 'created'].some(term => col.name.toLowerCase().includes(term))
      );

      for (const dateCol of dateColumns.slice(0, 1)) {
        queries.push({
          sql: `SELECT DATE(${dateCol.name}) as date, COUNT(*) as count FROM ${table.name} WHERE ${dateCol.name} >= CURRENT_DATE - INTERVAL '30 days' GROUP BY DATE(${dateCol.name}) ORDER BY date;`,
          description: `Daily trend of ${table.name} records (last 30 days)`,
          complexity: 'medium',
          tablesUsed: [table.name],
          type: 'AGGREGATE'
        });
      }
    }

    return queries;
  }

  private generateGenericQueries(description: string, tables: Table[], schema: DatabaseSchema): GeneratedQuery[] {
    const queries: GeneratedQuery[] = [];

    // Generate basic exploration queries
    for (const table of tables.slice(0, 2)) {
      queries.push({
        sql: `SELECT * FROM ${table.name} LIMIT 10;`,
        description: `Sample data from ${table.name}`,
        complexity: 'simple',
        tablesUsed: [table.name],
        type: 'SELECT',
        estimatedRows: '10'
      });
    }

    return queries;
  }

  async generateBusinessContext(schema: DatabaseSchema): Promise<BusinessContext> {
    const entities = this.identifyBusinessEntities(schema);
    const relationships = this.identifyBusinessRelationships(schema);
    const domainType = this.identifyDomainType(schema);
    
    return {
      domainType,
      entities,
      relationships,
      commonQueries: this.generateCommonQueries(schema),
      kpiSuggestions: this.generateKPISuggestions(schema),
      insights: this.generateBusinessInsights(schema)
    };
  }

  private identifyBusinessEntities(schema: DatabaseSchema): BusinessEntity[] {
    const entities: BusinessEntity[] = [];

    for (const table of schema.tables) {
      const entity = this.analyzeTableForBusinessEntity(table);
      entities.push(entity);
    }

    return entities;
  }

  private analyzeTableForBusinessEntity(table: Table): BusinessEntity {
    const tableName = table.name.toLowerCase();
    
    // Identify category
    let category: 'transaction' | 'master' | 'reference' | 'audit' | 'configuration' = 'master';
    
    if (['orders', 'transactions', 'sales', 'payments', 'invoices'].some(t => tableName.includes(t))) {
      category = 'transaction';
    } else if (['logs', 'audit', 'history'].some(t => tableName.includes(t))) {
      category = 'audit';
    } else if (['config', 'settings', 'parameters'].some(t => tableName.includes(t))) {
      category = 'configuration';
    } else if (['types', 'categories', 'statuses', 'codes'].some(t => tableName.includes(t))) {
      category = 'reference';
    }

    // Identify key fields
    const keyFields = table.columns
      .filter(col => col.primaryKey || 
        ['id', 'name', 'title', 'code', 'status', 'type'].some(term => 
          col.name.toLowerCase().includes(term)
        ))
      .map(col => col.name);

    return {
      tableName: table.name,
      businessName: this.humanizeTableName(table.name),
      purpose: this.inferTablePurpose(table),
      keyFields,
      category
    };
  }

  private humanizeTableName(tableName: string): string {
    return tableName
      .replace(/_/g, ' ')
      .replace(/([A-Z])/g, ' $1')
      .toLowerCase()
      .split(' ')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  }

  private inferTablePurpose(table: Table): string {
    const tableName = table.name.toLowerCase();
    const columnNames = table.columns.map(c => c.name.toLowerCase());

    if (['user', 'customer', 'client'].some(t => tableName.includes(t))) {
      return 'Manages user/customer information and profiles';
    } else if (['order', 'sale', 'transaction'].some(t => tableName.includes(t))) {
      return 'Records business transactions and orders';
    } else if (['product', 'item', 'inventory'].some(t => tableName.includes(t))) {
      return 'Catalog of products or items';
    } else if (columnNames.includes('email') || columnNames.includes('phone')) {
      return 'Contact and communication management';
    } else {
      return `Data storage for ${this.humanizeTableName(table.name)}`;
    }
  }

  private identifyBusinessRelationships(schema: DatabaseSchema): BusinessRelationship[] {
    return schema.relationships.map(rel => ({
      description: `${this.humanizeTableName(rel.fromTable)} is linked to ${this.humanizeTableName(rel.toTable)}`,
      tables: [rel.fromTable, rel.toTable],
      type: 'one-to-many' as const
    }));
  }

  private identifyDomainType(schema: DatabaseSchema): string {
    const tableNames = schema.tables.map(t => t.name.toLowerCase()).join(' ');
    
    if (['ecommerce', 'shop', 'product', 'order', 'cart'].some(term => tableNames.includes(term))) {
      return 'E-commerce/Retail';
    } else if (['crm', 'customer', 'lead', 'contact'].some(term => tableNames.includes(term))) {
      return 'CRM/Sales';
    } else if (['hr', 'employee', 'payroll', 'department'].some(term => tableNames.includes(term))) {
      return 'Human Resources';
    } else if (['finance', 'accounting', 'invoice', 'payment'].some(term => tableNames.includes(term))) {
      return 'Financial/Accounting';
    } else {
      return 'General Business';
    }
  }

  private generateCommonQueries(schema: DatabaseSchema): string[] {
    return [
      "Show me recent activity",
      "What are the top performing items?",
      "Count records by status",
      "Show monthly trends",
      "Find records with specific criteria"
    ];
  }

  private generateKPISuggestions(schema: DatabaseSchema): string[] {
    const suggestions = ["Total record counts"];
    
    const transactionTables = schema.tables.filter(t => 
      ['order', 'sale', 'transaction', 'invoice'].some(term => 
        t.name.toLowerCase().includes(term)
      )
    );

    if (transactionTables.length > 0) {
      suggestions.push(
        "Monthly revenue trends",
        "Average order value",
        "Transaction completion rates"
      );
    }

    return suggestions;
  }

  private generateBusinessInsights(schema: DatabaseSchema): string[] {
    const insights = [
      `Database contains ${schema.tables.length} main entities`,
      `${schema.relationships.length} relationships identified between tables`
    ];

    const largestTable = schema.tables.reduce((max, table) => 
      (table.rowCount || 0) > (max.rowCount || 0) ? table : max
    );

    if (largestTable.rowCount) {
      insights.push(`Largest table: ${largestTable.name} with ${largestTable.rowCount} records`);
    }

    return insights;
  }
}