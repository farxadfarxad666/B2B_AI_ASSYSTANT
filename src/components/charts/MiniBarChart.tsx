import React from 'react';

interface MiniBarChartProps {
  data: Array<{
    name: string;
    value: number;
  }>;
  height?: number;
  color?: string;
}

const MiniBarChart: React.FC<MiniBarChartProps> = ({ 
  data, 
  height = 100,
  color = '#3B82F6'
}) => {
  const maxValue = Math.max(...data.map(d => d.value));
  
  return (
    <div className="w-full" style={{ height }}>
      <div className="flex items-end justify-between h-full gap-1">
        {data.slice(0, 8).map((item, index) => {
          const barHeight = maxValue > 0 ? (item.value / maxValue) * 100 : 0;
          return (
            <div
              key={index}
              className="flex-1 flex flex-col items-center justify-end"
              title={`${item.name}: ${item.value}`}
            >
              <div
                className="w-full rounded-t transition-all duration-500 ease-out hover:opacity-80"
                style={{
                  height: `${barHeight}%`,
                  backgroundColor: color,
                  minHeight: '2px'
                }}
              />
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default MiniBarChart;