"""
Advanced Visualization Engine with Intelligent Chart Selection and Auto-generation
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import json
import base64
from io import BytesIO
from datetime import datetime, timedelta
import structlog
import warnings
warnings.filterwarnings('ignore')

# Optional imports for advanced features
try:
    import seaborn as sns
    SEABORN_AVAILABLE = True
except ImportError:
    SEABORN_AVAILABLE = False
    
try:
    from sklearn.preprocessing import StandardScaler
    from sklearn.decomposition import PCA
    from sklearn.cluster import KMeans
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    
try:
    from scipy import stats
    from scipy.stats import gaussian_kde
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

logger = structlog.get_logger()


class DataType(Enum):
    """Data type classification for columns"""
    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    TEMPORAL = "temporal"
    GEOGRAPHICAL = "geographical"
    TEXT = "text"
    BOOLEAN = "boolean"
    IDENTIFIER = "identifier"


class VisualizationType(Enum):
    """Extended visualization types"""
    # Basic Charts
    BAR = "bar"
    LINE = "line"
    PIE = "pie"
    SCATTER = "scatter"
    HISTOGRAM = "histogram"
    BOX = "box"
    VIOLIN = "violin"
    
    # Advanced Charts
    HEATMAP = "heatmap"
    CORRELATION_MATRIX = "correlation_matrix"
    AREA = "area"
    TREEMAP = "treemap"
    SUNBURST = "sunburst"
    FUNNEL = "funnel"
    WATERFALL = "waterfall"
    GAUGE = "gauge"
    BULLET = "bullet"
    
    # Time Series
    TIME_SERIES = "time_series"
    CANDLESTICK = "candlestick"
    SEASONAL_DECOMPOSITION = "seasonal_decomposition"
    
    # Statistical
    REGRESSION = "regression"
    DISTRIBUTION = "distribution"
    QQ_PLOT = "qq_plot"
    
    # Geographical
    CHOROPLETH = "choropleth"
    SCATTER_GEO = "scatter_geo"
    DENSITY_MAP = "density_map"
    
    # Multi-dimensional
    PARALLEL_COORDINATES = "parallel_coordinates"
    PARALLEL_CATEGORIES = "parallel_categories"
    RADAR = "radar"
    SANKEY = "sankey"
    NETWORK = "network"
    
    # Composite
    DASHBOARD = "dashboard"
    FACET_GRID = "facet_grid"
    SMALL_MULTIPLES = "small_multiples"


@dataclass
class DataProfile:
    """Profile of the dataset for intelligent visualization selection"""
    row_count: int
    column_count: int
    column_types: Dict[str, DataType]
    column_stats: Dict[str, Dict[str, Any]]
    missing_values: Dict[str, float]
    correlations: Optional[pd.DataFrame] = None
    time_series_detected: bool = False
    geographical_data_detected: bool = False
    hierarchical_data_detected: bool = False
    distribution_types: Dict[str, str] = field(default_factory=dict)
    outliers: Dict[str, List[Any]] = field(default_factory=dict)
    unique_value_counts: Dict[str, int] = field(default_factory=dict)


@dataclass
class VisualizationRecommendation:
    """Recommendation for visualization type"""
    visualization_type: VisualizationType
    confidence_score: float
    reasoning: str
    required_columns: List[str]
    optional_columns: List[str] = field(default_factory=list)
    configuration: Dict[str, Any] = field(default_factory=dict)
    alternatives: List[VisualizationType] = field(default_factory=list)


@dataclass
class EnhancedVisualizationResult:
    """Enhanced result with multiple visualization options"""
    primary_chart: Dict[str, Any]
    alternative_charts: List[Dict[str, Any]]
    data_insights: List[str]
    recommendations: List[VisualizationRecommendation]
    interactive_features: Dict[str, Any]
    export_formats: Dict[str, str]  # format -> base64 encoded data


class AdvancedVisualizationEngine:
    """
    Intelligent visualization engine that automatically selects and generates
    the best chart types based on data characteristics.
    """
    
    def __init__(self):
        # Color palettes for different contexts
        self.color_palettes = {
            "business": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"],
            "professional": ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D"],
            "modern": ["#6366f1", "#8b5cf6", "#06b6d4", "#10b981", "#f59e0b"],
            "powerbi": ["#01B8AA", "#FD625E", "#F2C80F", "#5F6B6D", "#8AD4EB"],
            "tableau": ["#4e79a7", "#f28e2c", "#e15759", "#76b7b2", "#59a14f"],
            "categorical": px.colors.qualitative.Set3,
            "sequential": px.colors.sequential.Viridis,
            "diverging": px.colors.diverging.RdBu
        }
        
        # Visualization selection rules
        self.selection_rules = self._initialize_selection_rules()
        
        # Chart configuration templates
        self.chart_templates = self._initialize_chart_templates()
        
        # Log available features
        available_features = []
        if SEABORN_AVAILABLE:
            available_features.append("seaborn")
        if SKLEARN_AVAILABLE:
            available_features.append("scikit-learn")
        if SCIPY_AVAILABLE:
            available_features.append("scipy")
            
        logger.info(
            "Advanced Visualization Engine initialized",
            available_features=available_features,
            missing_features=[
                feat for feat in ["seaborn", "scikit-learn", "scipy"] 
                if feat not in available_features
            ]
        )
    
    def _initialize_selection_rules(self) -> Dict:
        """Initialize rules for automatic chart selection"""
        return {
            "single_numeric": [VisualizationType.HISTOGRAM, VisualizationType.BOX, VisualizationType.VIOLIN],
            "single_categorical": [VisualizationType.BAR, VisualizationType.PIE],
            "numeric_vs_categorical": [VisualizationType.BAR, VisualizationType.BOX, VisualizationType.VIOLIN],
            "numeric_vs_numeric": [VisualizationType.SCATTER, VisualizationType.REGRESSION],
            "time_series": [VisualizationType.LINE, VisualizationType.AREA, VisualizationType.CANDLESTICK],
            "correlation": [VisualizationType.HEATMAP, VisualizationType.CORRELATION_MATRIX],
            "distribution": [VisualizationType.HISTOGRAM, VisualizationType.DISTRIBUTION, VisualizationType.QQ_PLOT],
            "comparison": [VisualizationType.BAR, VisualizationType.RADAR, VisualizationType.BULLET],
            "composition": [VisualizationType.PIE, VisualizationType.TREEMAP, VisualizationType.SUNBURST],
            "flow": [VisualizationType.SANKEY, VisualizationType.FUNNEL],
            "geographical": [VisualizationType.CHOROPLETH, VisualizationType.SCATTER_GEO, VisualizationType.DENSITY_MAP],
            "multi_dimensional": [VisualizationType.PARALLEL_COORDINATES, VisualizationType.RADAR],
            "hierarchical": [VisualizationType.TREEMAP, VisualizationType.SUNBURST]
        }
    
    def _initialize_chart_templates(self) -> Dict:
        """Initialize chart configuration templates"""
        return {
            VisualizationType.BAR: {
                "orientation": "auto",  # auto-detect based on data
                "show_values": True,
                "sort": "auto",
                "limit_categories": 20
            },
            VisualizationType.LINE: {
                "markers": "auto",
                "smoothing": 0.3,
                "fill": False,
                "show_points": "auto"
            },
            VisualizationType.SCATTER: {
                "size": "auto",
                "opacity": 0.7,
                "trend_line": "auto",
                "marginal": "auto"
            },
            VisualizationType.HEATMAP: {
                "color_scale": "RdBu",
                "show_values": True,
                "clustering": "auto"
            }
        }
    
    async def analyze_data(self, df: pd.DataFrame) -> DataProfile:
        """
        Comprehensive data analysis for intelligent visualization selection.
        """
        profile = DataProfile(
            row_count=len(df),
            column_count=len(df.columns),
            column_types={},
            column_stats={},
            missing_values={}
        )
        
        # Analyze each column
        for col in df.columns:
            # Determine data type
            profile.column_types[col] = self._detect_column_type(df[col])
            
            # Calculate statistics
            profile.column_stats[col] = self._calculate_column_stats(df[col])
            
            # Missing values
            profile.missing_values[col] = df[col].isnull().sum() / len(df)
            
            # Unique values
            profile.unique_value_counts[col] = df[col].nunique()
            
            # Detect outliers for numeric columns
            if profile.column_types[col] == DataType.NUMERIC:
                profile.outliers[col] = self._detect_outliers(df[col])
        
        # Detect patterns
        profile.time_series_detected = self._detect_time_series(df, profile.column_types)
        profile.geographical_data_detected = self._detect_geographical_data(df, profile.column_types)
        profile.hierarchical_data_detected = self._detect_hierarchical_data(df)
        
        # Calculate correlations for numeric columns
        numeric_cols = [col for col, dtype in profile.column_types.items() 
                       if dtype == DataType.NUMERIC]
        if len(numeric_cols) > 1:
            profile.correlations = df[numeric_cols].corr()
        
        # Detect distribution types
        for col in numeric_cols:
            profile.distribution_types[col] = self._detect_distribution_type(df[col])
        
        return profile
    
    def _detect_column_type(self, series: pd.Series) -> DataType:
        """Detect the semantic type of a column"""
        # Remove null values for analysis
        non_null = series.dropna()
        
        if len(non_null) == 0:
            return DataType.TEXT
        
        # Check for boolean
        if series.dtype == bool or set(non_null.unique()) <= {True, False, 0, 1}:
            return DataType.BOOLEAN
        
        # Check for temporal
        if pd.api.types.is_datetime64_any_dtype(series):
            return DataType.TEMPORAL
        
        try:
            pd.to_datetime(non_null, errors='raise')
            return DataType.TEMPORAL
        except:
            pass
        
        # Check for numeric
        if pd.api.types.is_numeric_dtype(series):
            # Check if it's likely an identifier
            if series.nunique() / len(non_null) > 0.95:
                return DataType.IDENTIFIER
            return DataType.NUMERIC
        
        # Check for geographical
        geo_patterns = ['country', 'state', 'city', 'region', 'latitude', 'longitude', 
                       'lat', 'lon', 'lng', 'postal', 'zip']
        if any(pattern in str(series.name).lower() for pattern in geo_patterns):
            return DataType.GEOGRAPHICAL
        
        # Check categorical vs text
        unique_ratio = series.nunique() / len(non_null)
        if unique_ratio < 0.5:  # Less than 50% unique values
            return DataType.CATEGORICAL
        
        return DataType.TEXT
    
    def _calculate_column_stats(self, series: pd.Series) -> Dict[str, Any]:
        """Calculate comprehensive statistics for a column"""
        stats = {
            "count": len(series),
            "null_count": series.isnull().sum(),
            "unique_count": series.nunique()
        }
        
        if pd.api.types.is_numeric_dtype(series):
            stats.update({
                "mean": float(series.mean()),
                "median": float(series.median()),
                "std": float(series.std()),
                "min": float(series.min()),
                "max": float(series.max()),
                "q1": float(series.quantile(0.25)),
                "q3": float(series.quantile(0.75)),
                "skewness": float(series.skew()),
                "kurtosis": float(series.kurtosis())
            })
        elif pd.api.types.is_datetime64_any_dtype(series):
            stats.update({
                "min": str(series.min()),
                "max": str(series.max()),
                "range_days": (series.max() - series.min()).days
            })
        else:
            # Categorical/text statistics
            value_counts = series.value_counts()
            stats.update({
                "mode": str(value_counts.index[0]) if len(value_counts) > 0 else None,
                "mode_frequency": int(value_counts.iloc[0]) if len(value_counts) > 0 else 0,
                "cardinality": series.nunique()
            })
        
        return stats
    
    def _detect_outliers(self, series: pd.Series, method: str = "iqr") -> List[Any]:
        """Detect outliers in numeric data"""
        outliers = []
        
        if method == "iqr":
            Q1 = series.quantile(0.25)
            Q3 = series.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = series[(series < lower_bound) | (series > upper_bound)].tolist()
        
        elif method == "zscore" and SCIPY_AVAILABLE:
            z_scores = np.abs(stats.zscore(series.dropna()))
            outliers = series[z_scores > 3].tolist()
        
        return outliers
    
    def _detect_time_series(self, df: pd.DataFrame, column_types: Dict[str, DataType]) -> bool:
        """Detect if data contains time series"""
        temporal_cols = [col for col, dtype in column_types.items() 
                        if dtype == DataType.TEMPORAL]
        
        if not temporal_cols:
            return False
        
        # Check if temporal column has regular intervals
        for col in temporal_cols:
            try:
                dates = pd.to_datetime(df[col])
                if len(dates) > 1:
                    intervals = dates.diff().dropna()
                    # Check if intervals are relatively consistent
                    if intervals.std() / intervals.mean() < 0.1:
                        return True
            except:
                continue
        
        return False
    
    def _detect_geographical_data(self, df: pd.DataFrame, column_types: Dict[str, DataType]) -> bool:
        """Detect if data contains geographical information"""
        return any(dtype == DataType.GEOGRAPHICAL for dtype in column_types.values())
    
    def _detect_hierarchical_data(self, df: pd.DataFrame) -> bool:
        """Detect if data has hierarchical structure"""
        # Look for parent-child relationships or hierarchical naming patterns
        hierarchical_patterns = ['parent', 'child', 'category', 'subcategory', 
                                'level', 'path', 'hierarchy']
        
        for col in df.columns:
            if any(pattern in str(col).lower() for pattern in hierarchical_patterns):
                return True
        
        # Check for path-like data (e.g., "A/B/C")
        for col in df.select_dtypes(include=['object']).columns:
            sample = df[col].dropna().head(10)
            if any('/' in str(val) or '\\' in str(val) or '>' in str(val) for val in sample):
                return True
        
        return False
    
    def _detect_distribution_type(self, series: pd.Series) -> str:
        """Detect the distribution type of numeric data"""
        if not SCIPY_AVAILABLE:
            return "unknown"
            
        data = series.dropna()
        if len(data) < 30:
            return "unknown"
        
        # Test for normality
        _, p_normal = stats.normaltest(data)
        if p_normal > 0.05:
            return "normal"
        
        # Check for other distributions
        skewness = data.skew()
        kurtosis = data.kurtosis()
        
        if abs(skewness) < 0.5 and abs(kurtosis) < 0.5:
            return "near_normal"
        elif skewness > 1:
            return "right_skewed"
        elif skewness < -1:
            return "left_skewed"
        elif kurtosis > 3:
            return "heavy_tailed"
        elif kurtosis < -1:
            return "light_tailed"
        else:
            return "unknown"
    
    async def select_visualization(
        self,
        data_profile: DataProfile,
        user_intent: Optional[str] = None,
        constraints: Optional[Dict[str, Any]] = None
    ) -> List[VisualizationRecommendation]:
        """
        Intelligently select the best visualization types for the data.
        """
        recommendations = []
        
        # Analyze data characteristics
        numeric_cols = [col for col, dtype in data_profile.column_types.items() 
                       if dtype == DataType.NUMERIC]
        categorical_cols = [col for col, dtype in data_profile.column_types.items() 
                          if dtype == DataType.CATEGORICAL]
        temporal_cols = [col for col, dtype in data_profile.column_types.items() 
                        if dtype == DataType.TEMPORAL]
        
        # Time series visualization
        if data_profile.time_series_detected and temporal_cols and numeric_cols:
            recommendations.append(VisualizationRecommendation(
                visualization_type=VisualizationType.TIME_SERIES,
                confidence_score=0.95,
                reasoning="Time series data detected with temporal and numeric columns",
                required_columns=[temporal_cols[0], numeric_cols[0]],
                optional_columns=categorical_cols[:1] if categorical_cols else [],
                alternatives=[VisualizationType.AREA, VisualizationType.CANDLESTICK]
            ))
        
        # Geographical visualization
        if data_profile.geographical_data_detected:
            geo_cols = [col for col, dtype in data_profile.column_types.items() 
                       if dtype == DataType.GEOGRAPHICAL]
            if geo_cols and numeric_cols:
                recommendations.append(VisualizationRecommendation(
                    visualization_type=VisualizationType.CHOROPLETH,
                    confidence_score=0.9,
                    reasoning="Geographical data with numeric values suitable for map visualization",
                    required_columns=[geo_cols[0], numeric_cols[0]],
                    alternatives=[VisualizationType.SCATTER_GEO, VisualizationType.DENSITY_MAP]
                ))
        
        # Correlation analysis
        if data_profile.correlations is not None and len(numeric_cols) > 2:
            recommendations.append(VisualizationRecommendation(
                visualization_type=VisualizationType.CORRELATION_MATRIX,
                confidence_score=0.85,
                reasoning="Multiple numeric columns suitable for correlation analysis",
                required_columns=numeric_cols,
                alternatives=[VisualizationType.HEATMAP, VisualizationType.PARALLEL_COORDINATES]
            ))
        
        # Distribution analysis
        if len(numeric_cols) == 1:
            recommendations.append(VisualizationRecommendation(
                visualization_type=VisualizationType.HISTOGRAM,
                confidence_score=0.8,
                reasoning="Single numeric column ideal for distribution analysis",
                required_columns=[numeric_cols[0]],
                configuration={"bins": "auto", "show_kde": True},
                alternatives=[VisualizationType.BOX, VisualizationType.VIOLIN]
            ))
        
        # Categorical comparisons
        if categorical_cols and numeric_cols:
            if len(data_profile.unique_value_counts.get(categorical_cols[0], 0)) <= 10:
                recommendations.append(VisualizationRecommendation(
                    visualization_type=VisualizationType.BAR,
                    confidence_score=0.85,
                    reasoning="Categorical data with numeric values for comparison",
                    required_columns=[categorical_cols[0], numeric_cols[0]],
                    alternatives=[VisualizationType.PIE, VisualizationType.TREEMAP]
                ))
        
        # Scatter plot for relationships
        if len(numeric_cols) >= 2:
            recommendations.append(VisualizationRecommendation(
                visualization_type=VisualizationType.SCATTER,
                confidence_score=0.75,
                reasoning="Multiple numeric columns for relationship analysis",
                required_columns=numeric_cols[:2],
                optional_columns=categorical_cols[:1] if categorical_cols else [],
                configuration={"show_trend": True, "marginal_plots": True},
                alternatives=[VisualizationType.REGRESSION]
            ))
        
        # Hierarchical data
        if data_profile.hierarchical_data_detected:
            recommendations.append(VisualizationRecommendation(
                visualization_type=VisualizationType.TREEMAP,
                confidence_score=0.8,
                reasoning="Hierarchical structure detected in data",
                required_columns=categorical_cols[:2] if len(categorical_cols) >= 2 else categorical_cols,
                alternatives=[VisualizationType.SUNBURST]
            ))
        
        # Sort by confidence score
        recommendations.sort(key=lambda x: x.confidence_score, reverse=True)
        
        return recommendations[:5]  # Return top 5 recommendations
    
    async def create_auto_visualization(
        self,
        df: pd.DataFrame,
        visualization_type: Optional[VisualizationType] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> EnhancedVisualizationResult:
        """
        Automatically create the best visualization for the data.
        """
        # Analyze data if visualization type not specified
        if not visualization_type:
            data_profile = await self.analyze_data(df)
            recommendations = await self.select_visualization(data_profile)
            
            if recommendations:
                visualization_type = recommendations[0].visualization_type
                config = recommendations[0].configuration
            else:
                visualization_type = VisualizationType.BAR  # Default fallback
        
        # Create primary visualization
        primary_chart = await self._create_visualization(df, visualization_type, config)
        
        # Generate alternative visualizations
        alternative_charts = []
        data_profile = await self.analyze_data(df)
        recommendations = await self.select_visualization(data_profile)
        
        for rec in recommendations[1:4]:  # Get 3 alternatives
            try:
                alt_chart = await self._create_visualization(
                    df, rec.visualization_type, rec.configuration
                )
                alternative_charts.append(alt_chart)
            except Exception as e:
                logger.warning(f"Failed to create alternative chart: {e}")
        
        # Generate insights
        insights = await self._generate_insights(df, data_profile)
        
        # Create interactive features
        interactive_features = self._create_interactive_features(visualization_type)
        
        # Generate export formats
        export_formats = await self._generate_export_formats(primary_chart)
        
        return EnhancedVisualizationResult(
            primary_chart=primary_chart,
            alternative_charts=alternative_charts,
            data_insights=insights,
            recommendations=recommendations,
            interactive_features=interactive_features,
            export_formats=export_formats
        )
    
    async def _create_visualization(
        self,
        df: pd.DataFrame,
        viz_type: VisualizationType,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create a specific visualization type"""
        config = config or {}
        
        # Map visualization types to creation methods
        viz_creators = {
            VisualizationType.BAR: self._create_bar_chart,
            VisualizationType.LINE: self._create_line_chart,
            VisualizationType.SCATTER: self._create_scatter_plot,
            VisualizationType.HEATMAP: self._create_heatmap,
            VisualizationType.PIE: self._create_pie_chart,
            VisualizationType.HISTOGRAM: self._create_histogram,
            VisualizationType.BOX: self._create_box_plot,
            VisualizationType.VIOLIN: self._create_violin_plot,
            VisualizationType.TIME_SERIES: self._create_time_series,
            VisualizationType.CORRELATION_MATRIX: self._create_correlation_matrix,
            VisualizationType.TREEMAP: self._create_treemap,
            VisualizationType.SUNBURST: self._create_sunburst,
            VisualizationType.PARALLEL_COORDINATES: self._create_parallel_coordinates,
            VisualizationType.RADAR: self._create_radar_chart,
            VisualizationType.WATERFALL: self._create_waterfall_chart,
            VisualizationType.GAUGE: self._create_gauge_chart,
            VisualizationType.SANKEY: self._create_sankey_diagram,
            VisualizationType.CHOROPLETH: self._create_choropleth_map
        }
        
        creator = viz_creators.get(viz_type, self._create_bar_chart)
        fig = await creator(df, config)
        
        # Apply universal styling
        fig = self._apply_universal_styling(fig, viz_type)
        
        return {
            "type": viz_type.value,
            "figure": fig.to_dict(),
            "html": fig.to_html(include_plotlyjs='cdn'),
            "config": config
        }
    
    async def _create_bar_chart(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create an intelligent bar chart"""
        # Auto-detect best columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        
        if len(categorical_cols) > 0 and len(numeric_cols) > 0:
            x_col = categorical_cols[0]
            y_col = numeric_cols[0]
            
            # Auto-aggregate if needed
            if len(df) > 50:
                df_agg = df.groupby(x_col)[y_col].mean().reset_index()
                df_agg = df_agg.nlargest(20, y_col)  # Top 20
            else:
                df_agg = df
            
            # Determine orientation
            if df_agg[x_col].str.len().max() > 10 or df_agg[x_col].nunique() > 7:
                orientation = 'h'
                fig = px.bar(df_agg, y=x_col, x=y_col, orientation=orientation)
            else:
                orientation = 'v'
                fig = px.bar(df_agg, x=x_col, y=y_col, orientation=orientation)
            
            # Add value labels
            fig.update_traces(texttemplate='%{value:,.0f}', textposition='outside')
            
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_line_chart(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create an intelligent line chart"""
        # Detect time column
        time_cols = df.select_dtypes(include=['datetime64']).columns
        if len(time_cols) == 0:
            # Try to convert
            for col in df.columns:
                try:
                    df[col] = pd.to_datetime(df[col])
                    time_cols = [col]
                    break
                except:
                    continue
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(time_cols) > 0 and len(numeric_cols) > 0:
            x_col = time_cols[0]
            
            # Create figure with multiple lines for each numeric column
            fig = go.Figure()
            
            for y_col in numeric_cols[:5]:  # Limit to 5 lines
                fig.add_trace(go.Scatter(
                    x=df[x_col],
                    y=df[y_col],
                    mode='lines+markers' if len(df) < 50 else 'lines',
                    name=y_col,
                    line=dict(width=2)
                ))
            
            fig.update_xaxes(title=x_col)
            fig.update_yaxes(title="Values")
            
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_scatter_plot(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create an intelligent scatter plot with trends"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) >= 2:
            x_col = numeric_cols[0]
            y_col = numeric_cols[1]
            
            # Add size dimension if available
            size_col = numeric_cols[2] if len(numeric_cols) > 2 else None
            
            # Add color dimension if categorical data available
            categorical_cols = df.select_dtypes(include=['object', 'category']).columns
            color_col = categorical_cols[0] if len(categorical_cols) > 0 else None
            
            fig = px.scatter(
                df,
                x=x_col,
                y=y_col,
                size=size_col,
                color=color_col,
                trendline="ols" if config.get("show_trend", True) else None,
                marginal_x="histogram" if config.get("marginal_plots", False) else None,
                marginal_y="histogram" if config.get("marginal_plots", False) else None
            )
            
            # Add correlation coefficient
            corr = df[x_col].corr(df[y_col])
            fig.add_annotation(
                text=f"Correlation: {corr:.3f}",
                xref="paper", yref="paper",
                x=0.05, y=0.95,
                showarrow=False,
                bgcolor="white",
                bordercolor="black",
                borderwidth=1
            )
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_heatmap(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create an intelligent heatmap"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) > 1:
            # Create correlation matrix
            corr_matrix = df[numeric_cols].corr()
            
            fig = px.imshow(
                corr_matrix,
                labels=dict(color="Correlation"),
                color_continuous_scale=config.get("color_scale", "RdBu"),
                aspect="auto"
            )
            
            # Add values
            if config.get("show_values", True):
                fig.update_traces(text=corr_matrix.round(2), texttemplate="%{text}")
            
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_pie_chart(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create an intelligent pie chart"""
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(categorical_cols) > 0 and len(numeric_cols) > 0:
            # Aggregate data
            label_col = categorical_cols[0]
            value_col = numeric_cols[0]
            
            df_agg = df.groupby(label_col)[value_col].sum().reset_index()
            
            # Limit to top categories
            if len(df_agg) > 10:
                df_agg = df_agg.nlargest(9, value_col)
                others = df[value_col].sum() - df_agg[value_col].sum()
                df_agg = pd.concat([
                    df_agg,
                    pd.DataFrame({label_col: ['Others'], value_col: [others]})
                ])
            
            fig = px.pie(
                df_agg,
                names=label_col,
                values=value_col,
                hole=0.3  # Donut chart
            )
            
            fig.update_traces(
                textposition='inside',
                textinfo='percent+label'
            )
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_histogram(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create an intelligent histogram with KDE"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) > 0:
            col = numeric_cols[0]
            
            fig = go.Figure()
            
            # Add histogram
            fig.add_trace(go.Histogram(
                x=df[col],
                name='Histogram',
                nbinsx=config.get("bins", 30),
                histnorm='probability density'
            ))
            
            # Add KDE if requested
            if config.get("show_kde", True) and SCIPY_AVAILABLE:
                data = df[col].dropna()
                kde = gaussian_kde(data)
                x_range = np.linspace(data.min(), data.max(), 100)
                kde_values = kde(x_range)
                
                fig.add_trace(go.Scatter(
                    x=x_range,
                    y=kde_values,
                    mode='lines',
                    name='KDE',
                    line=dict(color='red', width=2)
                ))
            
            fig.update_layout(
                title=f"Distribution of {col}",
                xaxis_title=col,
                yaxis_title="Density"
            )
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_box_plot(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create an intelligent box plot"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        
        if len(numeric_cols) > 0:
            if len(categorical_cols) > 0:
                # Box plot by category
                fig = px.box(
                    df,
                    x=categorical_cols[0],
                    y=numeric_cols[0],
                    points="outliers"
                )
            else:
                # Multiple box plots for numeric columns
                fig = go.Figure()
                for col in numeric_cols[:10]:
                    fig.add_trace(go.Box(y=df[col], name=col))
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_violin_plot(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create an intelligent violin plot"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        
        if len(numeric_cols) > 0:
            if len(categorical_cols) > 0:
                fig = px.violin(
                    df,
                    x=categorical_cols[0],
                    y=numeric_cols[0],
                    box=True
                )
            else:
                fig = go.Figure()
                for col in numeric_cols[:5]:
                    fig.add_trace(go.Violin(y=df[col], name=col, box_visible=True))
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_time_series(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create an intelligent time series visualization"""
        time_cols = df.select_dtypes(include=['datetime64']).columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(time_cols) > 0 and len(numeric_cols) > 0:
            time_col = time_cols[0]
            
            # Sort by time
            df = df.sort_values(time_col)
            
            fig = make_subplots(
                rows=len(numeric_cols[:3]),
                cols=1,
                shared_xaxes=True,
                vertical_spacing=0.05
            )
            
            for i, col in enumerate(numeric_cols[:3], 1):
                fig.add_trace(
                    go.Scatter(
                        x=df[time_col],
                        y=df[col],
                        mode='lines',
                        name=col
                    ),
                    row=i,
                    col=1
                )
                
                # Add moving average
                window = min(30, len(df) // 4)
                if window > 1:
                    ma = df[col].rolling(window=window).mean()
                    fig.add_trace(
                        go.Scatter(
                            x=df[time_col],
                            y=ma,
                            mode='lines',
                            name=f"{col} MA({window})",
                            line=dict(dash='dash')
                        ),
                        row=i,
                        col=1
                    )
            
            fig.update_xaxes(title_text="Date", row=len(numeric_cols[:3]), col=1)
            fig.update_layout(height=300 * len(numeric_cols[:3]))
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_correlation_matrix(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create a correlation matrix visualization"""
        numeric_df = df.select_dtypes(include=[np.number])
        
        if numeric_df.shape[1] > 1:
            corr = numeric_df.corr()
            
            # Create mask for upper triangle
            mask = np.triu(np.ones_like(corr), k=1)
            
            fig = go.Figure(data=go.Heatmap(
                z=corr.where(~mask),
                x=corr.columns,
                y=corr.columns,
                colorscale='RdBu',
                zmid=0,
                text=corr.round(2),
                texttemplate='%{text}',
                textfont={"size": 10},
                colorbar=dict(title="Correlation")
            ))
            
            fig.update_layout(
                title="Correlation Matrix",
                width=800,
                height=800
            )
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_treemap(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create a treemap visualization"""
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(categorical_cols) > 0 and len(numeric_cols) > 0:
            # Prepare hierarchical data
            path_cols = list(categorical_cols[:2])  # Use up to 2 categorical columns
            value_col = numeric_cols[0]
            
            fig = px.treemap(
                df,
                path=path_cols,
                values=value_col,
                color=value_col,
                color_continuous_scale='Viridis'
            )
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_sunburst(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create a sunburst chart"""
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(categorical_cols) > 0 and len(numeric_cols) > 0:
            path_cols = list(categorical_cols[:3])
            value_col = numeric_cols[0]
            
            fig = px.sunburst(
                df,
                path=path_cols,
                values=value_col,
                color=value_col
            )
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_parallel_coordinates(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create a parallel coordinates plot"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) > 2:
            # Normalize data for better visualization
            if SKLEARN_AVAILABLE:
                scaler = StandardScaler()
                df_scaled = pd.DataFrame(
                    scaler.fit_transform(df[numeric_cols]),
                    columns=numeric_cols
                )
            else:
                # Fallback normalization without sklearn
                df_scaled = pd.DataFrame()
                for col in numeric_cols:
                    col_data = df[col]
                    df_scaled[col] = (col_data - col_data.mean()) / col_data.std()
            
            dimensions = []
            for col in numeric_cols[:7]:  # Limit to 7 dimensions
                dimensions.append(
                    dict(
                        label=col,
                        values=df_scaled[col],
                        range=[df_scaled[col].min(), df_scaled[col].max()]
                    )
                )
            
            # Add color dimension if available
            categorical_cols = df.select_dtypes(include=['object', 'category']).columns
            if len(categorical_cols) > 0:
                color_col = categorical_cols[0]
                color_map = {val: i for i, val in enumerate(df[color_col].unique())}
                color_values = df[color_col].map(color_map)
            else:
                color_values = df[numeric_cols[0]]
            
            fig = go.Figure(data=go.Parcoords(
                dimensions=dimensions,
                line=dict(
                    color=color_values,
                    colorscale='Viridis',
                    showscale=True
                )
            ))
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_radar_chart(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create a radar chart"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        
        if len(numeric_cols) > 2:
            fig = go.Figure()
            
            # If we have categories, create one trace per category
            if len(categorical_cols) > 0 and df[categorical_cols[0]].nunique() <= 5:
                for category in df[categorical_cols[0]].unique():
                    subset = df[df[categorical_cols[0]] == category]
                    values = subset[numeric_cols[:8]].mean()  # Limit to 8 dimensions
                    
                    fig.add_trace(go.Scatterpolar(
                        r=values,
                        theta=numeric_cols[:8],
                        fill='toself',
                        name=str(category)
                    ))
            else:
                # Single radar chart with mean values
                values = df[numeric_cols[:8]].mean()
                fig.add_trace(go.Scatterpolar(
                    r=values,
                    theta=numeric_cols[:8],
                    fill='toself',
                    name='Average'
                ))
            
            fig.update_layout(
                polar=dict(
                    radialaxis=dict(
                        visible=True,
                        range=[0, values.max() * 1.1]
                    )
                ),
                showlegend=True
            )
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_waterfall_chart(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create a waterfall chart"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        
        if len(numeric_cols) > 0:
            if len(categorical_cols) > 0:
                x = df[categorical_cols[0]].tolist()
                y = df[numeric_cols[0]].tolist()
            else:
                x = list(range(len(df)))
                y = df[numeric_cols[0]].tolist()
            
            # Calculate measures
            measures = ['absolute'] + ['relative'] * (len(y) - 2) + ['total']
            
            fig = go.Figure(go.Waterfall(
                x=x,
                y=y,
                measure=measures,
                text=[f"{v:,.0f}" for v in y],
                textposition="outside"
            ))
            
            fig.update_layout(title="Waterfall Chart")
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_gauge_chart(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create a gauge chart"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) > 0:
            value = df[numeric_cols[0]].iloc[-1] if len(df) > 0 else 0
            max_val = df[numeric_cols[0]].max()
            min_val = df[numeric_cols[0]].min()
            
            fig = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=value,
                title={'text': numeric_cols[0]},
                delta={'reference': df[numeric_cols[0]].mean()},
                gauge={
                    'axis': {'range': [min_val, max_val]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [min_val, min_val + (max_val - min_val) * 0.5], 'color': "lightgray"},
                        {'range': [min_val + (max_val - min_val) * 0.5, max_val], 'color': "gray"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': df[numeric_cols[0]].quantile(0.9)
                    }
                }
            ))
        else:
            fig = go.Figure()
        
        return fig
    
    async def _create_sankey_diagram(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create a Sankey diagram for flow visualization"""
        # This requires specific data structure with source, target, and value
        # For demo, we'll create a simple example
        fig = go.Figure()
        
        # Would need proper flow data structure
        # This is a placeholder
        
        return fig
    
    async def _create_choropleth_map(self, df: pd.DataFrame, config: Dict) -> go.Figure:
        """Create a choropleth map"""
        # Look for geographical columns
        geo_cols = [col for col in df.columns 
                   if any(geo in col.lower() for geo in ['country', 'state', 'region'])]
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if geo_cols and len(numeric_cols) > 0:
            fig = px.choropleth(
                df,
                locations=geo_cols[0],
                locationmode='country names' if 'country' in geo_cols[0].lower() else 'USA-states',
                color=numeric_cols[0],
                hover_name=geo_cols[0],
                color_continuous_scale='Viridis'
            )
            
            fig.update_layout(
                title=f"{numeric_cols[0]} by {geo_cols[0]}",
                geo=dict(showframe=False, showcoastlines=True)
            )
        else:
            fig = go.Figure()
        
        return fig
    
    def _apply_universal_styling(self, fig: go.Figure, viz_type: VisualizationType) -> go.Figure:
        """Apply consistent styling across all chart types"""
        # Universal layout updates
        fig.update_layout(
            font=dict(family="Arial, sans-serif", size=12),
            plot_bgcolor='rgba(240, 240, 240, 0.5)',
            paper_bgcolor='white',
            margin=dict(l=80, r=80, t=100, b=80),
            hoverlabel=dict(
                bgcolor="white",
                font_size=12,
                font_family="Arial"
            ),
            showlegend=True if viz_type not in [VisualizationType.GAUGE, VisualizationType.CHOROPLETH] else False,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        # Grid styling for certain chart types
        if viz_type in [VisualizationType.LINE, VisualizationType.SCATTER, VisualizationType.BAR]:
            fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')
            fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')
        
        return fig
    
    async def _generate_insights(self, df: pd.DataFrame, profile: DataProfile) -> List[str]:
        """Generate intelligent insights from the data"""
        insights = []
        
        # Basic statistics
        insights.append(f"Dataset contains {profile.row_count:,} records across {profile.column_count} columns")
        
        # Missing data insights
        high_missing = [col for col, pct in profile.missing_values.items() if pct > 0.1]
        if high_missing:
            insights.append(f"High missing values (>10%) in: {', '.join(high_missing[:3])}")
        
        # Correlation insights
        if profile.correlations is not None:
            # Find strong correlations
            corr_matrix = profile.correlations
            strong_corr = []
            for i in range(len(corr_matrix.columns)):
                for j in range(i+1, len(corr_matrix.columns)):
                    if abs(corr_matrix.iloc[i, j]) > 0.7:
                        strong_corr.append(
                            f"{corr_matrix.columns[i]} & {corr_matrix.columns[j]} "
                            f"({corr_matrix.iloc[i, j]:.2f})"
                        )
            
            if strong_corr:
                insights.append(f"Strong correlations found: {', '.join(strong_corr[:2])}")
        
        # Distribution insights
        for col, dist_type in profile.distribution_types.items():
            if dist_type != "unknown":
                insights.append(f"{col} follows a {dist_type} distribution")
        
        # Outlier insights
        outlier_cols = [col for col, outliers in profile.outliers.items() if len(outliers) > 0]
        if outlier_cols:
            insights.append(f"Outliers detected in: {', '.join(outlier_cols[:3])}")
        
        # Time series insights
        if profile.time_series_detected:
            insights.append("Time series pattern detected - consider trend analysis")
        
        # Cardinality insights
        high_cardinality = [col for col, unique in profile.unique_value_counts.items() 
                          if unique > profile.row_count * 0.9]
        if high_cardinality:
            insights.append(f"High cardinality columns (potential IDs): {', '.join(high_cardinality[:2])}")
        
        return insights
    
    def _create_interactive_features(self, viz_type: VisualizationType) -> Dict[str, Any]:
        """Define interactive features for the visualization"""
        features = {
            "zoom": True,
            "pan": True,
            "hover": True,
            "click_data": True,
            "selection": viz_type in [VisualizationType.SCATTER, VisualizationType.PARALLEL_COORDINATES],
            "brush": viz_type in [VisualizationType.SCATTER, VisualizationType.TIME_SERIES],
            "legend_toggle": True,
            "export_image": True,
            "fullscreen": True
        }
        
        # Add specific features based on visualization type
        if viz_type == VisualizationType.TIME_SERIES:
            features["range_slider"] = True
            features["range_selector"] = True
        
        if viz_type in [VisualizationType.HEATMAP, VisualizationType.CORRELATION_MATRIX]:
            features["dendogram"] = True
            features["clustering"] = True
        
        return features
    
    async def _generate_export_formats(self, chart: Dict) -> Dict[str, str]:
        """Generate multiple export formats for the chart"""
        exports = {}
        
        try:
            # HTML export is already in the chart
            exports["html"] = chart.get("html", "")
            
            # JSON export
            exports["json"] = json.dumps(chart.get("figure", {}))
            
            # SVG export would require additional processing
            # PNG export would require kaleido or similar
            
        except Exception as e:
            logger.error(f"Export generation failed: {e}")
        
        return exports


# Global instance
visualization_engine = AdvancedVisualizationEngine()