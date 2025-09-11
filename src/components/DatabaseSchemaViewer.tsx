import React, { useState, useEffect } from 'react';
import { 
  XMarkIcon,
  TableCellsIcon,
  MagnifyingGlassIcon,
  ChevronRightIcon,
  ChevronDownIcon,
  CubeIcon,
  KeyIcon,
  LinkIcon,
  EyeIcon,
  InformationCircleIcon
} from '@heroicons/react/24/outline';
import { connectionService, DatabaseConnection } from '../services/connections';
import { useLanguage } from '../contexts/LanguageContext';

interface Column {
  name: string;
  type: string;
  nullable: boolean;
  isPrimary?: boolean;
  isForeign?: boolean;
  defaultValue?: string;
}

interface Table {
  name: string;
  schema: string;
  columns: Column[];
  rowCount?: number;
  type: 'table' | 'view';
}

interface Schema {
  name: string;
  tables: Table[];
}

interface DatabaseSchemaViewerProps {
  isOpen: boolean;
  onClose: () => void;
  connection: DatabaseConnection;
}

const DatabaseSchemaViewer: React.FC<DatabaseSchemaViewerProps> = ({
  isOpen,
  onClose,
  connection
}) => {
  const { t } = useLanguage();
  const [schemas, setSchemas] = useState<Schema[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedSchemas, setExpandedSchemas] = useState<Set<string>>(new Set());
  const [expandedTables, setExpandedTables] = useState<Set<string>>(new Set());
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedTable, setSelectedTable] = useState<Table | null>(null);
  const [sampleData, setSampleData] = useState<any[]>([]);
  const [loadingSample, setLoadingSample] = useState(false);

  useEffect(() => {
    if (isOpen && connection) {
      loadSchemas();
    }
  }, [isOpen, connection]);

  const loadSchemas = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await connectionService.getConnectionSchemas(connection.id);
      const schemas = response.schemas || [];
      
      setSchemas(schemas);
      // Auto-expand the first schema
      if (schemas.length > 0) {
        setExpandedSchemas(new Set([schemas[0]?.name]));
      }
    } catch (err: any) {
      console.error('Failed to load schemas:', err);
      setError(err.response?.data?.detail || err.message || 'Failed to load database schema');
      
      // Fallback to mock data for demonstration
      const mockSchemas = [
        {
          name: 'person',
          tables: [
            {
              name: 'person',
              schema: 'person',
              type: 'table' as const,
              rowCount: 19972,
              columns: [
                { name: 'businessentityid', type: 'integer', nullable: false, isPrimary: true },
                { name: 'persontype', type: 'character(2)', nullable: false },
                { name: 'namestyle', type: 'boolean', nullable: false, defaultValue: 'false' },
                { name: 'title', type: 'varchar(8)', nullable: true },
                { name: 'firstname', type: 'varchar(50)', nullable: false },
                { name: 'middlename', type: 'varchar(50)', nullable: true },
                { name: 'lastname', type: 'varchar(50)', nullable: false },
                { name: 'suffix', type: 'varchar(10)', nullable: true },
                { name: 'emailpromotion', type: 'integer', nullable: false },
                { name: 'modifieddate', type: 'timestamp', nullable: false }
              ]
            },
            {
              name: 'emailaddress',
              schema: 'person',
              type: 'table' as const,
              rowCount: 19972,
              columns: [
                { name: 'businessentityid', type: 'integer', nullable: false, isPrimary: true, isForeign: true },
                { name: 'emailaddressid', type: 'integer', nullable: false, isPrimary: true },
                { name: 'emailaddress', type: 'varchar(50)', nullable: true },
                { name: 'modifieddate', type: 'timestamp', nullable: false }
              ]
            }
          ]
        },
        {
          name: 'sales',
          tables: [
            {
              name: 'salesorderheader',
              schema: 'sales',
              type: 'table' as const,
              rowCount: 31465,
              columns: [
                { name: 'salesorderid', type: 'integer', nullable: false, isPrimary: true },
                { name: 'revisionnumber', type: 'smallint', nullable: false },
                { name: 'orderdate', type: 'timestamp', nullable: false },
                { name: 'duedate', type: 'timestamp', nullable: false },
                { name: 'shipdate', type: 'timestamp', nullable: true },
                { name: 'status', type: 'smallint', nullable: false },
                { name: 'onlineorderflag', type: 'boolean', nullable: false },
                { name: 'customerid', type: 'integer', nullable: false, isForeign: true },
                { name: 'totaldue', type: 'numeric', nullable: false }
              ]
            },
            {
              name: 'salesorderdetail',
              schema: 'sales',
              type: 'table' as const,
              rowCount: 121317,
              columns: [
                { name: 'salesorderid', type: 'integer', nullable: false, isPrimary: true, isForeign: true },
                { name: 'salesorderdetailid', type: 'integer', nullable: false, isPrimary: true },
                { name: 'carriertrackingnumber', type: 'varchar(25)', nullable: true },
                { name: 'orderqty', type: 'smallint', nullable: false },
                { name: 'productid', type: 'integer', nullable: false, isForeign: true },
                { name: 'unitprice', type: 'numeric', nullable: false },
                { name: 'unitpricediscount', type: 'numeric', nullable: false },
                { name: 'linetotal', type: 'numeric', nullable: false }
              ]
            }
          ]
        },
        {
          name: 'production',
          tables: [
            {
              name: 'product',
              schema: 'production',
              type: 'table' as const,
              rowCount: 504,
              columns: [
                { name: 'productid', type: 'integer', nullable: false, isPrimary: true },
                { name: 'name', type: 'varchar(50)', nullable: false },
                { name: 'productnumber', type: 'varchar(25)', nullable: false },
                { name: 'makeflag', type: 'boolean', nullable: false },
                { name: 'finishedgoodsflag', type: 'boolean', nullable: false },
                { name: 'color', type: 'varchar(15)', nullable: true },
                { name: 'safetystocklevel', type: 'smallint', nullable: false },
                { name: 'reorderpoint', type: 'smallint', nullable: false },
                { name: 'standardcost', type: 'numeric', nullable: false },
                { name: 'listprice', type: 'numeric', nullable: false }
              ]
            }
          ]
        }
      ];
      
      setSchemas(mockSchemas);
      // Auto-expand the first schema
      setExpandedSchemas(new Set([mockSchemas[0]?.name]));
    }
    setLoading(false);
  };

  const loadSampleData = async (table: Table) => {
    setLoadingSample(true);
    try {
      // Try to load real sample data
      const response = await connectionService.getTableSampleData(
        connection.id, 
        table.schema, 
        table.name, 
        100
      );
      setSampleData(response.data || []);
    } catch (err) {
      console.error('Failed to load sample data:', err);
      // Fall back to mock sample data
      const mockData = Array.from({ length: 5 }, (_, i) => {
        const row: any = {};
        table.columns.forEach(col => {
          switch (col.type) {
            case 'integer':
              row[col.name] = i + 1;
              break;
            case 'varchar(50)':
            case 'varchar(25)':
              row[col.name] = `Sample ${col.name} ${i + 1}`;
              break;
            case 'boolean':
              row[col.name] = i % 2 === 0;
              break;
            case 'timestamp':
              row[col.name] = new Date().toISOString();
              break;
            case 'numeric':
              row[col.name] = (Math.random() * 1000).toFixed(2);
              break;
            default:
              row[col.name] = `Value ${i + 1}`;
          }
        });
        return row;
      });
      
      setSampleData(mockData);
    } finally {
      setLoadingSample(false);
    }
  };

  const toggleSchema = (schemaName: string) => {
    const newExpanded = new Set(expandedSchemas);
    if (newExpanded.has(schemaName)) {
      newExpanded.delete(schemaName);
    } else {
      newExpanded.add(schemaName);
    }
    setExpandedSchemas(newExpanded);
  };

  const toggleTable = (tableKey: string) => {
    const newExpanded = new Set(expandedTables);
    if (newExpanded.has(tableKey)) {
      newExpanded.delete(tableKey);
    } else {
      newExpanded.add(tableKey);
    }
    setExpandedTables(newExpanded);
  };

  const handleViewTable = (table: Table) => {
    setSelectedTable(table);
    loadSampleData(table);
  };

  const getColumnIcon = (column: Column) => {
    if (column.isPrimary) return <KeyIcon className="w-4 h-4 text-yellow-500" title="Primary Key" />;
    if (column.isForeign) return <LinkIcon className="w-4 h-4 text-blue-500" title="Foreign Key" />;
    return <TableCellsIcon className="w-4 h-4 text-gray-400" />;
  };

  const formatTableDisplayName = (schema: string, tableName: string) => {
    // Capitalize first letter of each word and add spacing
    const formatWord = (word: string) => {
      return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase();
    };
    
    const formattedSchema = schema.split(/(?=[A-Z])/).map(formatWord).join(' ');
    const formattedTable = tableName.split(/(?=[A-Z])/).map(formatWord).join(' ');
    
    return `${formattedTable} (${formattedSchema})`;
  };

  const filteredSchemas = schemas.map(schema => ({
    ...schema,
    tables: schema.tables.filter(table => 
      searchTerm === '' || 
      table.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      schema.name.toLowerCase().includes(searchTerm.toLowerCase())
    )
  })).filter(schema => schema.tables.length > 0);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* Backdrop */}
      <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose}></div>
      
      {/* Modal */}
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative w-full max-w-7xl bg-white rounded-2xl shadow-2xl max-h-[90vh] overflow-hidden">
          
          {/* Header */}
          <div className="flex items-center justify-between p-6 border-b border-gray-200 bg-gradient-to-r from-blue-50 to-indigo-50">
            <div className="flex items-center space-x-3">
              <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center">
                <CubeIcon className="w-6 h-6 text-white" />
              </div>
              <div>
                <h2 className="text-2xl font-bold text-gray-800">{t('schema.databaseSchema')}</h2>
                <p className="text-sm text-gray-600">{connection.name} • {connection.host}:{connection.port}</p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="w-10 h-10 flex items-center justify-center rounded-full hover:bg-gray-100 transition-colors"
            >
              <XMarkIcon className="w-6 h-6 text-gray-500" />
            </button>
          </div>

          <div className="flex h-[calc(90vh-88px)]">
            {/* Schema Tree */}
            <div className="w-1/2 border-r border-gray-200 flex flex-col">
              {/* Search */}
              <div className="p-4 border-b border-gray-200">
                <div className="relative">
                  <MagnifyingGlassIcon className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
                  <input
                    type="text"
                    placeholder={t('schema.searchPlaceholder')}
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>

              {/* Loading/Error States */}
              {loading && (
                <div className="flex-1 flex items-center justify-center">
                  <div className="text-center">
                    <div className="w-8 h-8 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto mb-4"></div>
                    <p className="text-gray-600">{t('schema.loadingSchema')}</p>
                  </div>
                </div>
              )}

              {error && (
                <div className="flex-1 flex items-center justify-center">
                  <div className="text-center p-6">
                    <InformationCircleIcon className="w-12 h-12 text-red-500 mx-auto mb-4" />
                    <p className="text-red-600 font-semibold">{t('schema.errorLoadingSchema')}</p>
                    <p className="text-gray-600 mt-2">{error}</p>
                    <button
                      onClick={loadSchemas}
                      className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                    >
                      {t('common.retry')}
                    </button>
                  </div>
                </div>
              )}

              {/* Schema Tree */}
              {!loading && !error && (
                <div className="flex-1 overflow-y-auto p-4">
                  {filteredSchemas.map(schema => (
                    <div key={schema.name} className="mb-4">
                      <button
                        onClick={() => toggleSchema(schema.name)}
                        className="flex items-center space-x-2 w-full text-left p-2 hover:bg-gray-50 rounded-lg transition-colors"
                      >
                        {expandedSchemas.has(schema.name) ? (
                          <ChevronDownIcon className="w-5 h-5 text-gray-400" />
                        ) : (
                          <ChevronRightIcon className="w-5 h-5 text-gray-400" />
                        )}
                        <CubeIcon className="w-5 h-5 text-blue-500" />
                        <span className="font-semibold text-gray-800">{schema.name}</span>
                        <span className="text-sm text-gray-500">({schema.tables.length} {t('schema.tables')})</span>
                      </button>

                      {expandedSchemas.has(schema.name) && (
                        <div className="ml-4 mt-2 space-y-1">
                          {schema.tables.map(table => {
                            const tableKey = `${schema.name}.${table.name}`;
                            return (
                              <div key={tableKey}>
                                <div className="flex items-center justify-between group">
                                  <button
                                    onClick={() => toggleTable(tableKey)}
                                    className="flex items-center space-x-2 flex-1 text-left p-2 hover:bg-blue-50 rounded-lg transition-colors"
                                  >
                                    {expandedTables.has(tableKey) ? (
                                      <ChevronDownIcon className="w-4 h-4 text-gray-400" />
                                    ) : (
                                      <ChevronRightIcon className="w-4 h-4 text-gray-400" />
                                    )}
                                    <TableCellsIcon className="w-4 h-4 text-green-500" />
                                    <span className="font-medium text-gray-700">{table.name}</span>
                                    {table.rowCount !== undefined && (
                                      <span className="text-xs text-gray-500">({table.rowCount.toLocaleString()} {t('schema.rows')})</span>
                                    )}
                                  </button>
                                  <button
                                    onClick={() => handleViewTable(table)}
                                    className="opacity-0 group-hover:opacity-100 p-1 hover:bg-blue-100 rounded transition-all"
                                    title={t('schema.viewSampleData')}
                                  >
                                    <EyeIcon className="w-4 h-4 text-blue-600" />
                                  </button>
                                </div>

                                {expandedTables.has(tableKey) && (
                                  <div className="ml-6 mt-1 space-y-1">
                                    {table.columns.map(column => (
                                      <div key={column.name} className="flex items-center space-x-2 p-2 text-sm bg-gray-50 rounded-md">
                                        {getColumnIcon(column)}
                                        <span className="font-mono text-gray-800">{column.name}</span>
                                        <span className="text-gray-500">{column.type}</span>
                                        {!column.nullable && (
                                          <span className="text-xs bg-red-100 text-red-700 px-1 rounded">NOT NULL</span>
                                        )}
                                      </div>
                                    ))}
                                  </div>
                                )}
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Table Details */}
            <div className="w-1/2 flex flex-col">
              {selectedTable ? (
                <>
                  {/* Table Header */}
                  <div className="p-6 border-b border-gray-200 bg-gradient-to-r from-green-50 to-teal-50">
                    <div className="flex items-center space-x-3">
                      <TableCellsIcon className="w-8 h-8 text-green-600" />
                      <div>
                        <h3 className="text-xl font-bold text-gray-800">{formatTableDisplayName(selectedTable.schema, selectedTable.name)}</h3>
                        <p className="text-sm text-gray-600">
                          {selectedTable.columns.length} {t('schema.columns')} • {selectedTable.rowCount?.toLocaleString()} {t('schema.rows')}
                        </p>
                      </div>
                    </div>
                  </div>

                  {/* Sample Data */}
                  <div className="flex-1 overflow-auto p-6">
                    <div className="mb-4">
                      <h4 className="font-semibold text-gray-800 mb-2">{t('schema.sampleData')}</h4>
                      {loadingSample ? (
                        <div className="flex items-center justify-center py-12">
                          <div className="w-6 h-6 border-4 border-green-200 border-t-green-600 rounded-full animate-spin"></div>
                        </div>
                      ) : (
                        <div className="overflow-x-auto border border-gray-200 rounded-lg">
                          <table className="min-w-full divide-y divide-gray-200">
                            <thead className="bg-gray-50">
                              <tr>
                                {selectedTable.columns.slice(0, 6).map(column => (
                                  <th key={column.name} className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                    <div className="flex items-center space-x-1">
                                      {getColumnIcon(column)}
                                      <span className="truncate">{column.name}</span>
                                    </div>
                                  </th>
                                ))}
                              </tr>
                            </thead>
                            <tbody className="bg-white divide-y divide-gray-200">
                              {sampleData.map((row, i) => (
                                <tr key={i} className="hover:bg-gray-50">
                                  {selectedTable.columns.slice(0, 6).map(column => (
                                    <td key={column.name} className="px-3 py-2 text-sm text-gray-900 max-w-xs truncate">
                                      {String(row[column.name] || '')}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </div>
                  </div>
                </>
              ) : (
                <div className="flex-1 flex items-center justify-center">
                  <div className="text-center p-6">
                    <TableCellsIcon className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                    <h3 className="text-lg font-semibold text-gray-600 mb-2">{t('schema.selectTable')}</h3>
                    <p className="text-gray-500">{t('schema.selectTableDescription')}</p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DatabaseSchemaViewer;