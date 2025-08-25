import React from 'react';

interface TableProps {
  children: React.ReactNode;
  className?: string;
}

export const Table: React.FC<TableProps> = ({ children, className = '' }) => (
  <div className="relative w-full overflow-auto rounded-xl border border-gray-200/50">
    <table className={`w-full caption-bottom text-sm ${className}`}>
      {children}
    </table>
  </div>
);

export const TableHeader: React.FC<TableProps> = ({ children, className = '' }) => (
  <thead className={`bg-gradient-to-r from-gray-50 to-gray-100 [&_tr]:border-b [&_tr]:border-gray-200 ${className}`}>
    {children}
  </thead>
);

export const TableBody: React.FC<TableProps> = ({ children, className = '' }) => (
  <tbody className={`bg-white/80 backdrop-blur-sm [&_tr:last-child]:border-0 [&_tr]:border-b [&_tr]:border-gray-100 ${className}`}>
    {children}
  </tbody>
);

export const TableRow: React.FC<TableProps> = ({ children, className = '' }) => (
  <tr className={`border-b transition-all duration-200 hover:bg-blue-50/50 data-[state=selected]:bg-blue-50 ${className}`}>
    {children}
  </tr>
);

export const TableHead: React.FC<TableProps> = ({ children, className = '' }) => (
  <th className={`h-12 px-6 text-left align-middle font-semibold text-gray-700 [&:has([role=checkbox])]:pr-0 ${className}`}>
    {children}
  </th>
);

export const TableCell: React.FC<TableProps> = ({ children, className = '' }) => (
  <td className={`p-6 align-middle [&:has([role=checkbox])]:pr-0 ${className}`}>
    {children}
  </td>
);