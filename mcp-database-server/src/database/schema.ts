import { DatabaseConnection, DatabaseManager } from './manager.js';

export interface Column {
  name: string;
  type: string;
  nullable: boolean;
  primaryKey: boolean;
  foreignKey?: {
    table: string;
    column: string;
  };
  defaultValue?: any;
  maxLength?: number;
  precision?: number;
  scale?: number;
}

export interface Index {
  name: string;
  columns: string[];
  unique: boolean;
  primary: boolean;
}

export interface Table {
  name: string;
  schema?: string;
  columns: Column[];
  indexes?: Index[];
  rowCount?: number;
  constraints?: Constraint[];
}

export interface Constraint {
  name: string;
  type: 'PRIMARY KEY' | 'FOREIGN KEY' | 'UNIQUE' | 'CHECK';
  columns: string[];
  referencedTable?: string;
  referencedColumns?: string[];
}

export interface Relationship {
  fromTable: string;
  fromColumn: string;
  toTable: string;
  toColumn: string;
  constraintName: string;
}

export interface DatabaseSchema {
  tables: Table[];
  relationships: Relationship[];
  views?: any[];
  functions?: any[];
  procedures?: any[];
}

export interface DataAnalysis {
  sampleRows: any[];
  columnStats: {
    [columnName: string]: {
      uniqueValues: number;
      nullCount: number;
      dataType: string;
      minValue?: any;
      maxValue?: any;
      avgLength?: number;
      commonValues?: { value: any; count: number }[];
    };
  };
  insights: string[];
}

export class SchemaInspector {
  private dbManager: DatabaseManager;

  constructor(dbManager: DatabaseManager) {
    this.dbManager = dbManager;
  }

  async inspectSchema(connection: DatabaseConnection): Promise<DatabaseSchema> {
    switch (connection.type) {
      case 'postgresql':
        return await this.inspectPostgreSQLSchema(connection);
      case 'mysql':
        return await this.inspectMySQLSchema(connection);
      case 'sqlite':
        return await this.inspectSQLiteSchema(connection);
      default:
        throw new Error(`Schema inspection not supported for ${connection.type}`);
    }
  }

  private async inspectPostgreSQLSchema(connection: DatabaseConnection): Promise<DatabaseSchema> {
    const tables: Table[] = [];
    const relationships: Relationship[] = [];

    // Get all tables
    const tablesQuery = `
      SELECT table_name, table_schema
      FROM information_schema.tables 
      WHERE table_schema NOT IN ('information_schema', 'pg_catalog')
      AND table_type = 'BASE TABLE'
      ORDER BY table_name;
    `;
    
    const tablesResult = await this.dbManager.executeQuery(connection, tablesQuery);
    
    for (const tableRow of tablesResult.rows) {
      const table = await this.getPostgreSQLTableInfo(connection, tableRow.table_name, tableRow.table_schema);
      tables.push(table);
    }

    // Get relationships
    const relationshipsQuery = `
      SELECT
        tc.constraint_name,
        kcu.table_name AS from_table,
        kcu.column_name AS from_column,
        ccu.table_name AS to_table,
        ccu.column_name AS to_column
      FROM information_schema.table_constraints AS tc
      JOIN information_schema.key_column_usage AS kcu
        ON tc.constraint_name = kcu.constraint_name
      JOIN information_schema.constraint_column_usage AS ccu
        ON ccu.constraint_name = tc.constraint_name
      WHERE tc.constraint_type = 'FOREIGN KEY';
    `;

    const relationshipsResult = await this.dbManager.executeQuery(connection, relationshipsQuery);
    
    for (const rel of relationshipsResult.rows) {
      relationships.push({
        fromTable: rel.from_table,
        fromColumn: rel.from_column,
        toTable: rel.to_table,
        toColumn: rel.to_column,
        constraintName: rel.constraint_name
      });
    }

    return { tables, relationships };
  }

  private async getPostgreSQLTableInfo(connection: DatabaseConnection, tableName: string, schemaName: string = 'public'): Promise<Table> {
    // Get columns
    const columnsQuery = `
      SELECT 
        column_name,
        data_type,
        is_nullable,
        column_default,
        character_maximum_length,
        numeric_precision,
        numeric_scale
      FROM information_schema.columns 
      WHERE table_name = $1 AND table_schema = $2
      ORDER BY ordinal_position;
    `;

    const columnsResult = await connection.client.query(columnsQuery, [tableName, schemaName]);
    
    const columns: Column[] = columnsResult.rows.map((row: any) => ({
      name: row.column_name,
      type: row.data_type,
      nullable: row.is_nullable === 'YES',
      primaryKey: false, // Will be updated below
      defaultValue: row.column_default,
      maxLength: row.character_maximum_length,
      precision: row.numeric_precision,
      scale: row.numeric_scale
    }));

    // Get primary keys
    const pkQuery = `
      SELECT kcu.column_name
      FROM information_schema.table_constraints tc
      JOIN information_schema.key_column_usage kcu 
        ON tc.constraint_name = kcu.constraint_name
      WHERE tc.table_name = $1 AND tc.table_schema = $2 AND tc.constraint_type = 'PRIMARY KEY';
    `;

    const pkResult = await connection.client.query(pkQuery, [tableName, schemaName]);
    const primaryKeys = new Set(pkResult.rows.map((row: any) => row.column_name));

    // Update primary key flags
    columns.forEach(col => {
      if (primaryKeys.has(col.name)) {
        col.primaryKey = true;
      }
    });

    // Get row count
    const countQuery = `SELECT COUNT(*) as count FROM ${schemaName}.${tableName};`;
    const countResult = await connection.client.query(countQuery);
    const rowCount = parseInt(countResult.rows[0].count);

    return {
      name: tableName,
      schema: schemaName,
      columns,
      rowCount
    };
  }

  private async inspectMySQLSchema(connection: DatabaseConnection): Promise<DatabaseSchema> {
    const tables: Table[] = [];
    const relationships: Relationship[] = [];

    // Get all tables
    const [tablesResult] = await connection.client.execute(
      'SELECT TABLE_NAME, TABLE_SCHEMA FROM information_schema.TABLES WHERE TABLE_TYPE = "BASE TABLE" AND TABLE_SCHEMA = ?',
      [connection.config.database]
    );

    for (const tableRow of tablesResult as any[]) {
      const table = await this.getMySQLTableInfo(connection, tableRow.TABLE_NAME);
      tables.push(table);
    }

    return { tables, relationships };
  }

  private async getMySQLTableInfo(connection: DatabaseConnection, tableName: string): Promise<Table> {
    // Get columns
    const [columnsResult] = await connection.client.execute(`
      SELECT 
        COLUMN_NAME,
        DATA_TYPE,
        IS_NULLABLE,
        COLUMN_DEFAULT,
        CHARACTER_MAXIMUM_LENGTH,
        NUMERIC_PRECISION,
        NUMERIC_SCALE,
        COLUMN_KEY
      FROM information_schema.COLUMNS 
      WHERE TABLE_NAME = ? AND TABLE_SCHEMA = ?
      ORDER BY ORDINAL_POSITION
    `, [tableName, connection.config.database]);

    const columns: Column[] = (columnsResult as any[]).map(row => ({
      name: row.COLUMN_NAME,
      type: row.DATA_TYPE,
      nullable: row.IS_NULLABLE === 'YES',
      primaryKey: row.COLUMN_KEY === 'PRI',
      defaultValue: row.COLUMN_DEFAULT,
      maxLength: row.CHARACTER_MAXIMUM_LENGTH,
      precision: row.NUMERIC_PRECISION,
      scale: row.NUMERIC_SCALE
    }));

    // Get row count
    const [countResult] = await connection.client.execute(
      `SELECT COUNT(*) as count FROM \`${tableName}\``
    );
    const rowCount = (countResult as any[])[0].count;

    return {
      name: tableName,
      columns,
      rowCount: parseInt(rowCount)
    };
  }

  private async inspectSQLiteSchema(connection: DatabaseConnection): Promise<DatabaseSchema> {
    const tables: Table[] = [];
    const relationships: Relationship[] = [];

    // Get all tables
    const tablesResult = await this.dbManager.executeQuery(
      connection, 
      "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    );

    for (const tableRow of tablesResult.rows) {
      const table = await this.getSQLiteTableInfo(connection, tableRow.name);
      tables.push(table);
    }

    return { tables, relationships };
  }

  private async getSQLiteTableInfo(connection: DatabaseConnection, tableName: string): Promise<Table> {
    // Get columns
    const columnsResult = await this.dbManager.executeQuery(
      connection,
      `PRAGMA table_info("${tableName}")`
    );

    const columns: Column[] = columnsResult.rows.map((row: any) => ({
      name: row.name,
      type: row.type,
      nullable: row.notnull === 0,
      primaryKey: row.pk === 1,
      defaultValue: row.dflt_value
    }));

    // Get row count
    const countResult = await this.dbManager.executeQuery(
      connection,
      `SELECT COUNT(*) as count FROM "${tableName}"`
    );
    const rowCount = countResult.rows[0].count;

    return {
      name: tableName,
      columns,
      rowCount
    };
  }

  async analyzeSampleData(connection: DatabaseConnection, tableName: string, sampleSize: number = 100): Promise<DataAnalysis> {
    // Handle schema.table format
    const tableRef = tableName.includes('.') ? tableName : `"${tableName}"`;
    const sampleQuery = `SELECT * FROM ${tableRef} LIMIT ${sampleSize}`;
    const result = await this.dbManager.executeQuery(connection, sampleQuery);
    
    if (!result.rows.length) {
      return {
        sampleRows: [],
        columnStats: {},
        insights: ['No data found in table']
      };
    }

    const columnStats: any = {};
    const insights: string[] = [];

    // Analyze each column
    for (const columnName of Object.keys(result.rows[0])) {
      const values = result.rows.map(row => row[columnName]);
      const nonNullValues = values.filter(v => v !== null && v !== undefined);
      
      columnStats[columnName] = {
        uniqueValues: new Set(nonNullValues).size,
        nullCount: values.length - nonNullValues.length,
        dataType: typeof nonNullValues[0],
        avgLength: typeof nonNullValues[0] === 'string' ? 
          nonNullValues.reduce((sum, v) => sum + String(v).length, 0) / nonNullValues.length : undefined
      };

      // Generate insights
      if (columnStats[columnName].uniqueValues === nonNullValues.length && nonNullValues.length > 1) {
        insights.push(`Column '${columnName}' appears to contain unique values (possible ID field)`);
      }

      if (columnStats[columnName].nullCount > 0) {
        const nullPercentage = (columnStats[columnName].nullCount / values.length) * 100;
        insights.push(`Column '${columnName}' has ${nullPercentage.toFixed(1)}% null values`);
      }
    }

    return {
      sampleRows: result.rows.slice(0, 10), // Return first 10 rows for preview
      columnStats,
      insights
    };
  }

  async getTableInfo(connection: DatabaseConnection, tableName: string): Promise<Table> {
    switch (connection.type) {
      case 'postgresql':
        return await this.getPostgreSQLTableInfo(connection, tableName);
      case 'mysql':
        return await this.getMySQLTableInfo(connection, tableName);
      case 'sqlite':
        return await this.getSQLiteTableInfo(connection, tableName);
      default:
        throw new Error(`Table info not supported for ${connection.type}`);
    }
  }

  async getRelationships(connection: DatabaseConnection): Promise<Relationship[]> {
    const schema = await this.inspectSchema(connection);
    return schema.relationships;
  }
}