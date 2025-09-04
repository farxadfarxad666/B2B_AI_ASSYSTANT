#!/usr/bin/env node

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { 
  CallToolRequestSchema, 
  ListToolsRequestSchema,
  Tool 
} from '@modelcontextprotocol/sdk/types.js';
import { z } from 'zod';
import { DatabaseManager } from './database/manager.js';
import { SchemaInspector } from './database/schema.js';
import { QueryGenerator } from './database/query-generator.js';
import { InteractiveAITeacher } from './ai-learning/interactive-teacher.js';

// Connection configuration schema
const ConnectionConfigSchema = z.object({
  type: z.enum(['postgresql', 'mysql', 'sqlite']),
  host: z.string().optional(),
  port: z.number().optional(),
  database: z.string(),
  username: z.string().optional(),
  password: z.string().optional(),
  connectionString: z.string().optional()
});

class DatabaseMCPServer {
  private server: Server;
  private dbManager: DatabaseManager;
  private schemaInspector: SchemaInspector;
  private queryGenerator: QueryGenerator;
  private aiTeacher: InteractiveAITeacher;

  constructor() {
    this.server = new Server(
      {
        name: 'database-mcp-server',
        version: '1.0.0'
      },
      {
        capabilities: {
          tools: {}
        }
      }
    );

    this.dbManager = new DatabaseManager();
    this.schemaInspector = new SchemaInspector(this.dbManager);
    this.queryGenerator = new QueryGenerator();
    this.aiTeacher = new InteractiveAITeacher(this.dbManager);

    this.setupHandlers();
  }

  private setupHandlers() {
    // List available tools
    this.server.setRequestHandler(ListToolsRequestSchema, async () => {
      return {
        tools: [
          {
            name: 'connect_database',
            description: 'Connect to an external database',
            inputSchema: {
              type: 'object',
              properties: {
                connectionId: { type: 'string', description: 'Unique identifier for this connection' },
                config: {
                  type: 'object',
                  properties: {
                    type: { type: 'string', enum: ['postgresql', 'mysql', 'sqlite'] },
                    host: { type: 'string' },
                    port: { type: 'number' },
                    database: { type: 'string' },
                    username: { type: 'string' },
                    password: { type: 'string' },
                    connectionString: { type: 'string' }
                  },
                  required: ['type', 'database']
                }
              },
              required: ['connectionId', 'config']
            }
          },
          {
            name: 'inspect_schema',
            description: 'Inspect database schema and return complete structure',
            inputSchema: {
              type: 'object',
              properties: {
                connectionId: { type: 'string', description: 'Database connection identifier' }
              },
              required: ['connectionId']
            }
          },
          {
            name: 'analyze_sample_data',
            description: 'Analyze sample data from tables to understand data patterns',
            inputSchema: {
              type: 'object',
              properties: {
                connectionId: { type: 'string' },
                tableName: { type: 'string' },
                sampleSize: { type: 'number', default: 100 }
              },
              required: ['connectionId', 'tableName']
            }
          },
          {
            name: 'suggest_queries',
            description: 'Generate SQL queries based on natural language description',
            inputSchema: {
              type: 'object',
              properties: {
                connectionId: { type: 'string' },
                description: { type: 'string', description: 'Natural language description of what data you want' },
                complexity: { type: 'string', enum: ['simple', 'medium', 'complex'], default: 'medium' }
              },
              required: ['connectionId', 'description']
            }
          },
          {
            name: 'execute_query',
            description: 'Execute a SQL query and return results',
            inputSchema: {
              type: 'object',
              properties: {
                connectionId: { type: 'string' },
                query: { type: 'string', description: 'SQL query to execute' },
                limit: { type: 'number', default: 1000 }
              },
              required: ['connectionId', 'query']
            }
          },
          {
            name: 'get_table_info',
            description: 'Get detailed information about a specific table',
            inputSchema: {
              type: 'object',
              properties: {
                connectionId: { type: 'string' },
                tableName: { type: 'string' }
              },
              required: ['connectionId', 'tableName']
            }
          },
          {
            name: 'get_relationships',
            description: 'Get foreign key relationships and table connections',
            inputSchema: {
              type: 'object',
              properties: {
                connectionId: { type: 'string' }
              },
              required: ['connectionId']
            }
          },
          {
            name: 'generate_business_context',
            description: 'Analyze database structure to generate business context and insights',
            inputSchema: {
              type: 'object',
              properties: {
                connectionId: { type: 'string' }
              },
              required: ['connectionId']
            }
          },
          {
            name: 'learn_from_query_failure',
            description: 'Interactive learning when a query fails - AI asks questions to understand the correct approach',
            inputSchema: {
              type: 'object',
              properties: {
                failedQuery: { type: 'string', description: 'The SQL query that failed' },
                error: { type: 'string', description: 'The error message' },
                userIntent: { type: 'string', description: 'What the user was trying to achieve' },
                connectionId: { type: 'string' }
              },
              required: ['failedQuery', 'error', 'userIntent']
            }
          },
          {
            name: 'teach_correct_query',
            description: 'Teach the AI the correct query for a given intent',
            inputSchema: {
              type: 'object',
              properties: {
                originalQuery: { type: 'string', description: 'The incorrect query' },
                correctedQuery: { type: 'string', description: 'The correct query' },
                explanation: { type: 'string', description: 'Explanation of what was wrong and why' }
              },
              required: ['originalQuery', 'correctedQuery', 'explanation']
            }
          },
          {
            name: 'get_learning_suggestions',
            description: 'Get AI suggestions for fixing a query based on past learnings',
            inputSchema: {
              type: 'object',
              properties: {
                query: { type: 'string', description: 'The query to get suggestions for' }
              },
              required: ['query']
            }
          }
        ]
      };
    });

    // Handle tool calls
    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      const { name, arguments: args } = request.params;
      
      console.error(`[DEBUG] Handling tool call: ${name} with args:`, JSON.stringify(args));

      try {
        switch (name) {
          case 'connect_database':
            return await this.handleConnectDatabase(args);
          
          case 'inspect_schema':
            return await this.handleInspectSchema(args);
          
          case 'analyze_sample_data':
            return await this.handleAnalyzeSampleData(args);
          
          case 'suggest_queries':
            return await this.handleSuggestQueries(args);
          
          case 'execute_query':
            return await this.handleExecuteQuery(args);
          
          case 'get_table_info':
            return await this.handleGetTableInfo(args);
          
          case 'get_relationships':
            return await this.handleGetRelationships(args);
          
          case 'generate_business_context':
            return await this.handleGenerateBusinessContext(args);
          
          case 'learn_from_query_failure':
            return await this.handleLearnFromFailure(args);
          
          case 'teach_correct_query':
            return await this.handleTeachCorrectQuery(args);
          
          case 'get_learning_suggestions':
            return await this.handleGetLearningSuggestions(args);
          
          default:
            throw new Error(`Unknown tool: ${name}`);
        }
      } catch (error) {
        console.error(`[ERROR] Tool call failed:`, error);
        return {
          content: [
            {
              type: 'text',
              text: `Error: ${error instanceof Error ? error.message : String(error)}`
            }
          ],
          isError: true
        };
      }
    });
  }

  private async handleConnectDatabase(args: any) {
    const { connectionId, config } = args;
    console.error(`[DEBUG] Connect database: ${connectionId} to ${config.host}:${config.port}/${config.database}`);
    
    try {
      const validatedConfig = ConnectionConfigSchema.parse(config);
      console.error(`[DEBUG] Config validated, connecting...`);
      
      const result = await this.dbManager.connect(connectionId, validatedConfig);
      console.error(`[DEBUG] Connection result:`, result);
      
      const response = {
        content: [
          {
            type: 'text',
            text: JSON.stringify({
              success: result.success,
              message: result.message,
              connectionId: connectionId,
              databaseType: validatedConfig.type,
              connectedAt: new Date().toISOString()
            }, null, 2)
          }
        ]
      };
      
      console.error(`[DEBUG] Returning response:`, JSON.stringify(response));
      return response;
      
    } catch (error) {
      console.error(`[DEBUG] Connect database error:`, error);
      throw error;
    }
  }

  private async handleInspectSchema(args: any) {
    const { connectionId } = args;
    console.error(`[DEBUG] Inspecting schema for connection: ${connectionId}`);
    
    const connection = this.dbManager.getConnection(connectionId);
    
    if (!connection) {
      console.error(`[DEBUG] Connection ${connectionId} not found`);
      throw new Error(`Connection ${connectionId} not found`);
    }

    console.error(`[DEBUG] Connection found, type: ${connection.type}`);
    const schema = await this.schemaInspector.inspectSchema(connection);
    console.error(`[DEBUG] Schema inspection completed, tables found: ${schema.tables.length}`);
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            connectionId,
            schema,
            inspectedAt: new Date().toISOString(),
            summary: {
              totalTables: schema.tables.length,
              totalColumns: schema.tables.reduce((sum, table) => sum + table.columns.length, 0),
              totalIndexes: schema.tables.reduce((sum, table) => sum + (table.indexes?.length || 0), 0)
            }
          }, null, 2)
        }
      ]
    };
  }

  private async handleAnalyzeSampleData(args: any) {
    const { connectionId, tableName, sampleSize = 100 } = args;
    const connection = this.dbManager.getConnection(connectionId);
    
    if (!connection) {
      throw new Error(`Connection ${connectionId} not found`);
    }

    const analysis = await this.schemaInspector.analyzeSampleData(
      connection, 
      tableName, 
      sampleSize
    );
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            connectionId,
            tableName,
            analysis,
            analyzedAt: new Date().toISOString()
          }, null, 2)
        }
      ]
    };
  }

  private async handleSuggestQueries(args: any) {
    const { connectionId, description, complexity = 'medium' } = args;
    const connection = this.dbManager.getConnection(connectionId);
    
    if (!connection) {
      throw new Error(`Connection ${connectionId} not found`);
    }

    const schema = await this.schemaInspector.inspectSchema(connection);
    const queries = await this.queryGenerator.generateQueries(
      description,
      schema,
      complexity
    );
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            connectionId,
            description,
            queries,
            generatedAt: new Date().toISOString()
          }, null, 2)
        }
      ]
    };
  }

  private async handleExecuteQuery(args: any) {
    const { connectionId, query, limit = 1000 } = args;
    const connection = this.dbManager.getConnection(connectionId);
    
    if (!connection) {
      throw new Error(`Connection ${connectionId} not found`);
    }

    // Safety check for destructive operations
    const destructiveKeywords = ['DROP', 'DELETE', 'TRUNCATE', 'ALTER', 'UPDATE'];
    const uppercaseQuery = query.toUpperCase();
    
    if (destructiveKeywords.some(keyword => uppercaseQuery.includes(keyword))) {
      throw new Error('Destructive operations are not allowed through MCP server');
    }

    const result = await this.dbManager.executeQuery(connection, query, limit);
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            connectionId,
            query,
            result,
            executedAt: new Date().toISOString()
          }, null, 2)
        }
      ]
    };
  }

  private async handleGetTableInfo(args: any) {
    const { connectionId, tableName } = args;
    const connection = this.dbManager.getConnection(connectionId);
    
    if (!connection) {
      throw new Error(`Connection ${connectionId} not found`);
    }

    const tableInfo = await this.schemaInspector.getTableInfo(connection, tableName);
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            connectionId,
            tableName,
            tableInfo,
            retrievedAt: new Date().toISOString()
          }, null, 2)
        }
      ]
    };
  }

  private async handleGetRelationships(args: any) {
    const { connectionId } = args;
    const connection = this.dbManager.getConnection(connectionId);
    
    if (!connection) {
      throw new Error(`Connection ${connectionId} not found`);
    }

    const relationships = await this.schemaInspector.getRelationships(connection);
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            connectionId,
            relationships,
            retrievedAt: new Date().toISOString()
          }, null, 2)
        }
      ]
    };
  }

  private async handleGenerateBusinessContext(args: any) {
    const { connectionId } = args;
    const connection = this.dbManager.getConnection(connectionId);
    
    if (!connection) {
      throw new Error(`Connection ${connectionId} not found`);
    }

    const schema = await this.schemaInspector.inspectSchema(connection);
    const businessContext = await this.queryGenerator.generateBusinessContext(schema);
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            connectionId,
            businessContext,
            generatedAt: new Date().toISOString()
          }, null, 2)
        }
      ]
    };
  }

  private async handleLearnFromFailure(args: any) {
    const { failedQuery, error, userIntent, connectionId } = args;
    
    console.error(`[AI Learning] Query failed: ${failedQuery}`);
    console.error(`[AI Learning] Error: ${error}`);
    console.error(`[AI Learning] User intent: ${userIntent}`);
    
    // Use the interactive teacher to analyze the failure
    const analysis = await this.aiTeacher.analyzeFailure({
      query: failedQuery,
      error: error,
      context: {
        userIntent: userIntent,
        tables: []
      }
    });
    
    // Get interactive correction
    const correction = await this.aiTeacher.interactiveCorrection(
      failedQuery,
      error,
      userIntent
    );
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            originalQuery: failedQuery,
            detectedIssues: analysis.detectedIssues,
            questions: analysis.questions,
            suggestions: analysis.suggestions,
            correctedQuery: correction.correctedQuery,
            learnings: correction.learnings,
            confidence: correction.confidence,
            interactivePrompt: "Please review the corrected query and provide feedback if it's still incorrect."
          }, null, 2)
        }
      ]
    };
  }

  private async handleTeachCorrectQuery(args: any) {
    const { originalQuery, correctedQuery, explanation } = args;
    
    console.error(`[AI Learning] Teaching correct query`);
    console.error(`[AI Learning] Original: ${originalQuery}`);
    console.error(`[AI Learning] Corrected: ${correctedQuery}`);
    console.error(`[AI Learning] Explanation: ${explanation}`);
    
    // Learn from the correction
    const feedback = await this.aiTeacher.learnFromCorrection(
      originalQuery,
      correctedQuery,
      explanation
    );
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            learned: true,
            feedback: feedback,
            message: "Thank you! I've learned from this correction and will apply it in future queries.",
            patternsLearned: feedback.patterns.length
          }, null, 2)
        }
      ]
    };
  }

  private async handleGetLearningSuggestions(args: any) {
    const { query } = args;
    
    const suggestion = this.aiTeacher.getSuggestedCorrection(query);
    const learnings = this.aiTeacher.exportLearnings();
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            query: query,
            suggestedCorrection: suggestion,
            totalLearnings: learnings.history.size,
            commonMistakes: Array.from(learnings.patterns.entries()).map(([mistake, correction]) => ({
              mistake,
              correction
            }))
          }, null, 2)
        }
      ]
    };
  }

  async run() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('Database MCP Server running on stdio');
  }
}

const server = new DatabaseMCPServer();
server.run().catch(console.error);