"""
Visualization Service for generating Power BI-style charts using pandas and plotly
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.figure_factory as ff
from plotly.subplots import make_subplots
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
import base64
from io import BytesIO
import structlog

logger = structlog.get_logger()


class ChartType(Enum):
    BAR = "bar"
    LINE = "line" 
    PIE = "pie"
    SCATTER = "scatter"
    HISTOGRAM = "histogram"
    BOX = "box"
    HEATMAP = "heatmap"
    AREA = "area"
    TREEMAP = "treemap"
    FUNNEL = "funnel"
    WATERFALL = "waterfall"
    GAUGE = "gauge"
    TABLE = "table"
    MULTI_CHART = "multi_chart"


@dataclass
class ChartConfig:
    """Configuration for chart generation."""
    title: str
    chart_type: ChartType
    x_column: Optional[str] = None
    y_column: Optional[str] = None
    color_column: Optional[str] = None
    size_column: Optional[str] = None
    facet_column: Optional[str] = None
    aggregate_function: Optional[str] = None  # sum, avg, count, etc.
    color_scheme: str = "viridis"
    width: int = 800
    height: int = 600
    show_legend: bool = True
    show_grid: bool = True


@dataclass
class VisualizationResult:
    """Result of visualization generation."""
    chart_html: str
    chart_json: str
    chart_config: ChartConfig
    data_summary: Dict[str, Any]
    insights: List[str]


class VisualizationService:
    """Service for creating interactive data visualizations."""
    
    def __init__(self):
        self.color_palettes = {
            "business": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"],
            "professional": ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D"],
            "modern": ["#6366f1", "#8b5cf6", "#06b6d4", "#10b981", "#f59e0b"],
            "powerbi": ["#01B8AA", "#FD625E", "#F2C80F", "#5F6B6D", "#8AD4EB"]
        }
    
    async def create_visualization(
        self, 
        data: List[Dict[str, Any]], 
        config: ChartConfig
    ) -> VisualizationResult:
        """Create a visualization from data."""
        try:
            # Convert data to pandas DataFrame
            df = pd.DataFrame(data)
            
            if df.empty:
                return self._create_empty_chart_result(config)
            
            # Generate insights from data
            insights = self._generate_insights(df, config)
            
            # Create the chart based on type
            fig = await self._create_chart(df, config)
            
            # Convert to HTML and JSON
            chart_html = fig.to_html(include_plotlyjs='cdn', div_id="chart")
            chart_json = fig.to_json()
            
            # Generate data summary
            data_summary = self._generate_data_summary(df)
            
            return VisualizationResult(
                chart_html=chart_html,
                chart_json=chart_json,
                chart_config=config,
                data_summary=data_summary,
                insights=insights
            )
            
        except Exception as e:
            logger.error("Visualization creation failed", error=str(e), config=config)
            raise
    
    async def _create_chart(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create chart based on configuration."""
        
        if config.chart_type == ChartType.BAR:
            return self._create_bar_chart(df, config)
        elif config.chart_type == ChartType.LINE:
            return self._create_line_chart(df, config)
        elif config.chart_type == ChartType.PIE:
            return self._create_pie_chart(df, config)
        elif config.chart_type == ChartType.SCATTER:
            return self._create_scatter_chart(df, config)
        elif config.chart_type == ChartType.HISTOGRAM:
            return self._create_histogram(df, config)
        elif config.chart_type == ChartType.BOX:
            return self._create_box_plot(df, config)
        elif config.chart_type == ChartType.HEATMAP:
            return self._create_heatmap(df, config)
        elif config.chart_type == ChartType.AREA:
            return self._create_area_chart(df, config)
        elif config.chart_type == ChartType.TREEMAP:
            return self._create_treemap(df, config)
        elif config.chart_type == ChartType.GAUGE:
            return self._create_gauge_chart(df, config)
        elif config.chart_type == ChartType.TABLE:
            return self._create_table_chart(df, config)
        else:
            return self._create_bar_chart(df, config)  # Default fallback
    
    def _create_bar_chart(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create bar chart."""
        if config.aggregate_function and config.x_column and config.y_column:
            df_agg = df.groupby(config.x_column)[config.y_column].agg(config.aggregate_function).reset_index()
            fig = px.bar(
                df_agg,
                x=config.x_column,
                y=config.y_column,
                title=config.title,
                color_discrete_sequence=self.color_palettes["powerbi"]
            )
        else:
            fig = px.bar(
                df,
                x=config.x_column,
                y=config.y_column,
                color=config.color_column,
                title=config.title,
                color_discrete_sequence=self.color_palettes["powerbi"]
            )
        
        return self._apply_styling(fig, config)
    
    def _create_line_chart(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create line chart."""
        fig = px.line(
            df,
            x=config.x_column,
            y=config.y_column,
            color=config.color_column,
            title=config.title,
            color_discrete_sequence=self.color_palettes["powerbi"]
        )
        return self._apply_styling(fig, config)
    
    def _create_pie_chart(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create pie chart."""
        if config.aggregate_function and config.x_column and config.y_column:
            df_agg = df.groupby(config.x_column)[config.y_column].agg(config.aggregate_function).reset_index()
            fig = px.pie(
                df_agg,
                names=config.x_column,
                values=config.y_column,
                title=config.title,
                color_discrete_sequence=self.color_palettes["powerbi"]
            )
        else:
            fig = px.pie(
                df,
                names=config.x_column,
                values=config.y_column,
                title=config.title,
                color_discrete_sequence=self.color_palettes["powerbi"]
            )
        return self._apply_styling(fig, config)
    
    def _create_scatter_chart(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create scatter plot."""
        fig = px.scatter(
            df,
            x=config.x_column,
            y=config.y_column,
            color=config.color_column,
            size=config.size_column,
            title=config.title,
            color_discrete_sequence=self.color_palettes["powerbi"]
        )
        return self._apply_styling(fig, config)
    
    def _create_histogram(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create histogram."""
        fig = px.histogram(
            df,
            x=config.x_column,
            color=config.color_column,
            title=config.title,
            color_discrete_sequence=self.color_palettes["powerbi"]
        )
        return self._apply_styling(fig, config)
    
    def _create_box_plot(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create box plot."""
        fig = px.box(
            df,
            x=config.x_column,
            y=config.y_column,
            color=config.color_column,
            title=config.title,
            color_discrete_sequence=self.color_palettes["powerbi"]
        )
        return self._apply_styling(fig, config)
    
    def _create_heatmap(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create heatmap."""
        # Create correlation matrix for numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 1:
            corr_matrix = df[numeric_cols].corr()
            fig = px.imshow(
                corr_matrix,
                title=config.title,
                color_continuous_scale="viridis",
                aspect="auto"
            )
        else:
            # Fallback to simple heatmap
            fig = go.Figure()
            fig.add_annotation(text="Insufficient numeric data for heatmap", 
                             x=0.5, y=0.5, showarrow=False)
        
        return self._apply_styling(fig, config)
    
    def _create_area_chart(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create area chart."""
        fig = px.area(
            df,
            x=config.x_column,
            y=config.y_column,
            color=config.color_column,
            title=config.title,
            color_discrete_sequence=self.color_palettes["powerbi"]
        )
        return self._apply_styling(fig, config)
    
    def _create_treemap(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create treemap."""
        if config.aggregate_function and config.x_column and config.y_column:
            df_agg = df.groupby(config.x_column)[config.y_column].agg(config.aggregate_function).reset_index()
            fig = px.treemap(
                df_agg,
                path=[config.x_column],
                values=config.y_column,
                title=config.title,
                color_discrete_sequence=self.color_palettes["powerbi"]
            )
        else:
            fig = px.treemap(
                df,
                path=[config.x_column],
                values=config.y_column,
                title=config.title,
                color_discrete_sequence=self.color_palettes["powerbi"]
            )
        return self._apply_styling(fig, config)
    
    def _create_gauge_chart(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create gauge chart."""
        if config.y_column and len(df) > 0:
            value = df[config.y_column].iloc[0] if len(df) == 1 else df[config.y_column].mean()
            max_val = df[config.y_column].max()
            
            fig = go.Figure(go.Indicator(
                mode = "gauge+number+delta",
                value = value,
                title = {'text': config.title},
                gauge = {
                    'axis': {'range': [None, max_val]},
                    'bar': {'color': "#01B8AA"},
                    'steps': [
                        {'range': [0, max_val*0.5], 'color': "lightgray"},
                        {'range': [max_val*0.5, max_val*0.8], 'color': "gray"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75, 
                        'value': max_val*0.9
                    }
                }
            ))
        else:
            fig = go.Figure()
            fig.add_annotation(text="No data available for gauge", 
                             x=0.5, y=0.5, showarrow=False)
        
        return self._apply_styling(fig, config)
    
    def _create_table_chart(self, df: pd.DataFrame, config: ChartConfig) -> go.Figure:
        """Create table chart."""
        fig = go.Figure(data=[go.Table(
            header=dict(
                values=list(df.columns),
                fill_color='#01B8AA',
                font=dict(color='white'),
                align="left"
            ),
            cells=dict(
                values=[df[col] for col in df.columns],
                fill_color='lavender',
                align="left"
            )
        )])
        
        fig.update_layout(title=config.title)
        return fig
    
    def _apply_styling(self, fig: go.Figure, config: ChartConfig) -> go.Figure:
        """Apply consistent styling to charts."""
        fig.update_layout(
            title={
                'text': config.title,
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20, 'family': 'Arial, sans-serif'}
            },
            width=config.width,
            height=config.height,
            showlegend=config.show_legend,
            template="plotly_white",
            font=dict(family="Arial, sans-serif", size=12),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
        )
        
        if config.show_grid:
            fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')
            fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')
        
        return fig
    
    def _generate_insights(self, df: pd.DataFrame, config: ChartConfig) -> List[str]:
        """Generate insights from the data."""
        insights = []
        
        try:
            # Basic data insights
            insights.append(f"Dataset contains {len(df)} records with {len(df.columns)} columns")
            
            # Column-specific insights
            if config.y_column and config.y_column in df.columns:
                col_data = df[config.y_column]
                if pd.api.types.is_numeric_dtype(col_data):
                    insights.append(f"Average {config.y_column}: {col_data.mean():.2f}")
                    insights.append(f"Total {config.y_column}: {col_data.sum():.2f}")
                    
                    if config.x_column and config.x_column in df.columns:
                        top_category = df.groupby(config.x_column)[config.y_column].sum().idxmax()
                        insights.append(f"Highest {config.y_column} category: {top_category}")
            
            # Detect trends for time series data
            if config.x_column and config.x_column in df.columns:
                if pd.api.types.is_datetime64_any_dtype(df[config.x_column]):
                    insights.append("Time series data detected - trends analysis available")
            
            # Missing data insights
            missing_data = df.isnull().sum()
            if missing_data.sum() > 0:
                insights.append(f"Missing values detected in {missing_data[missing_data > 0].to_dict()}")
            
        except Exception as e:
            logger.warning("Failed to generate insights", error=str(e))
            insights.append("Basic insights available - contact support for advanced analytics")
        
        return insights
    
    def _generate_data_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Generate summary statistics for the data."""
        try:
            summary = {
                "total_rows": len(df),
                "total_columns": len(df.columns),
                "column_types": df.dtypes.astype(str).to_dict(),
                "missing_values": df.isnull().sum().to_dict(),
                "numeric_summary": {}
            }
            
            # Numeric columns summary
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                summary["numeric_summary"][col] = {
                    "mean": float(df[col].mean()),
                    "median": float(df[col].median()),
                    "std": float(df[col].std()),
                    "min": float(df[col].min()),
                    "max": float(df[col].max())
                }
            
            return summary
            
        except Exception as e:
            logger.warning("Failed to generate data summary", error=str(e))
            return {"error": "Summary generation failed"}
    
    def _create_empty_chart_result(self, config: ChartConfig) -> VisualizationResult:
        """Create result for empty data."""
        fig = go.Figure()
        fig.add_annotation(
            text="No data available to display",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16)
        )
        fig.update_layout(title=config.title)
        
        return VisualizationResult(
            chart_html=fig.to_html(include_plotlyjs='cdn'),
            chart_json=fig.to_json(),
            chart_config=config,
            data_summary={"total_rows": 0, "total_columns": 0},
            insights=["No data available for analysis"]
        )
    
    async def suggest_chart_type(self, df: pd.DataFrame) -> ChartType:
        """Suggest the best chart type for the data."""
        try:
            num_cols = len(df.select_dtypes(include=[np.number]).columns)
            cat_cols = len(df.select_dtypes(include=['object', 'category']).columns)
            
            # Simple heuristics for chart type suggestion
            if num_cols == 1 and cat_cols == 1:
                return ChartType.BAR
            elif num_cols >= 2:
                return ChartType.SCATTER
            elif cat_cols == 1 and num_cols == 1:
                return ChartType.PIE
            elif len(df.columns) <= 3:
                return ChartType.BAR
            else:
                return ChartType.TABLE
                
        except Exception:
            return ChartType.BAR  # Safe default


# Global instance
visualization_service = VisualizationService()