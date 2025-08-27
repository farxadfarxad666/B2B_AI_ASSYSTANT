import pg from 'pg';
import mysql from 'mysql2/promise';
import sqlite3 from 'sqlite3';
import { Database } from 'sqlite3';

export interface ConnectionConfig {
  type: 'postgresql' | 'mysql' | 'sqlite';
  host?: string;
  port?: number;
  database: string;
  username?: string;
  password?: string;
  connectionString?: string;
}

export interface DatabaseConnection {
  type: 'postgresql' | 'mysql' | 'sqlite';
  client: any;
  config: ConnectionConfig;
}

export interface QueryResult {
  rows: any[];
  fields: any[];
  rowCount: number;
  executionTimeMs: number;
}

export class DatabaseManager {
  private connections: Map<string, DatabaseConnection> = new Map();

  async connect(connectionId: string, config: ConnectionConfig): Promise<{ success: boolean; message: string }> {
    try {
      let client: any;

      switch (config.type) {
        case 'postgresql':
          client = new pg.Client(
            config.connectionString || {
              host: config.host,
              port: config.port || 5432,
              database: config.database,
              user: config.username,
              password: config.password,
              connectionTimeoutMillis: 5000, // 5 second timeout
            }
          );
          await Promise.race([
            client.connect(),
            new Promise((_, reject) => 
              setTimeout(() => reject(new Error('Connection timeout after 5 seconds')), 5000)
            )
          ]);
          break;

        case 'mysql':
          client = await mysql.createConnection({
            host: config.host,
            port: config.port || 3306,
            database: config.database,
            user: config.username,
            password: config.password,
          });
          break;

        case 'sqlite':
          client = await this.connectSqlite(config.database);
          break;

        default:
          throw new Error(`Unsupported database type: ${config.type}`);
      }

      this.connections.set(connectionId, {
        type: config.type,
        client,
        config
      });

      return {
        success: true,
        message: `Successfully connected to ${config.type} database`
      };
    } catch (error) {
      return {
        success: false,
        message: `Failed to connect: ${error instanceof Error ? error.message : String(error)}`
      };
    }
  }

  private connectSqlite(dbPath: string): Promise<Database> {
    return new Promise((resolve, reject) => {
      const db = new sqlite3.Database(dbPath, (err) => {
        if (err) {
          reject(err);
        } else {
          resolve(db);
        }
      });
    });
  }

  getConnection(connectionId: string): DatabaseConnection | undefined {
    return this.connections.get(connectionId);
  }

  async executeQuery(connection: DatabaseConnection, query: string, limit: number = 1000): Promise<QueryResult> {
    const startTime = Date.now();
    
    try {
      // Add LIMIT if not present and not a destructive operation
      const limitedQuery = this.addLimitToQuery(query, limit);
      console.error('🔍 Executing query:', limitedQuery);
      
      let result: any;
      
      switch (connection.type) {
        case 'postgresql':
          result = await connection.client.query(limitedQuery);
          return {
            rows: result.rows,
            fields: result.fields || [],
            rowCount: result.rowCount || result.rows.length,
            executionTimeMs: Date.now() - startTime
          };

        case 'mysql':
          const [rows, fields] = await connection.client.execute(limitedQuery);
          return {
            rows: Array.isArray(rows) ? rows : [],
            fields: fields || [],
            rowCount: Array.isArray(rows) ? rows.length : 0,
            executionTimeMs: Date.now() - startTime
          };

        case 'sqlite':
          result = await this.executeSqliteQuery(connection.client, limitedQuery);
          return {
            rows: result,
            fields: [],
            rowCount: result.length,
            executionTimeMs: Date.now() - startTime
          };

        default:
          throw new Error(`Unsupported database type: ${connection.type}`);
      }
    } catch (error) {
      throw new Error(`Query execution failed: ${error instanceof Error ? error.message : String(error)}`);
    }
  }

  private executeSqliteQuery(db: Database, query: string): Promise<any[]> {
    return new Promise((resolve, reject) => {
      db.all(query, [], (err, rows) => {
        if (err) {
          reject(err);
        } else {
          resolve(rows || []);
        }
      });
    });
  }

  private addLimitToQuery(query: string, limit: number): string {
    const upperQuery = query.toUpperCase().trim();
    
    // Don't add LIMIT to queries that already have it or are not SELECT statements
    if (upperQuery.includes('LIMIT') || !upperQuery.startsWith('SELECT')) {
      return query;
    }
    
    // Remove trailing semicolon before adding LIMIT
    const cleanQuery = query.trim().replace(/;$/, '');
    return `${cleanQuery} LIMIT ${limit}`;
  }

  async disconnect(connectionId: string): Promise<void> {
    const connection = this.connections.get(connectionId);
    if (!connection) {
      return;
    }

    try {
      switch (connection.type) {
        case 'postgresql':
          await connection.client.end();
          break;
        case 'mysql':
          await connection.client.end();
          break;
        case 'sqlite':
          connection.client.close();
          break;
      }
    } catch (error) {
      console.error(`Error disconnecting ${connectionId}:`, error);
    }

    this.connections.delete(connectionId);
  }

  async disconnectAll(): Promise<void> {
    const connectionIds = Array.from(this.connections.keys());
    await Promise.all(connectionIds.map(id => this.disconnect(id)));
  }
}