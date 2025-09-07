"""
Enhanced Query Controller with Natural Language and Visualization Features
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Body
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging
import structlog
from pydantic import BaseModel, Field

from services.natural_language_enhancer import (
    natural_language_enhancer,
    Language,
    QuerySuggestion
)
from services.advanced_visualization_engine import (
    visualization_engine,
    VisualizationType
)
from services.enhanced_smart_query_service import EnhancedSmartQueryService
from presentation.schemas.query_schemas import QueryRequest, QueryResponse
from utils.auth import get_current_user


logger = structlog.get_logger()
router = APIRouter(prefix="/api/v2/query", tags=["Enhanced Query"])


# Request/Response Models
class LanguagePreferenceRequest(BaseModel):
    """Request model for language preference"""
    language: str = Field(..., description="ISO 639-1 language code")
    auto_translate: bool = Field(default=True, description="Auto-translate queries")


class QuerySuggestionRequest(BaseModel):
    """Request model for query suggestions"""
    partial_query: str = Field(..., min_length=2, description="Partial query text")
    session_id: Optional[str] = Field(None, description="Session ID for context")
    limit: int = Field(default=10, ge=1, le=50, description="Number of suggestions")


class TranslationRequest(BaseModel):
    """Request model for translation"""
    text: str = Field(..., description="Text to translate")
    target_language: str = Field(default="en", description="Target language code")
    source_language: Optional[str] = Field(None, description="Source language code")


class VisualizationRequest(BaseModel):
    """Request model for visualization"""
    data: List[Dict[str, Any]] = Field(..., description="Data to visualize")
    auto_select: bool = Field(default=True, description="Auto-select best visualization")
    visualization_type: Optional[str] = Field(None, description="Specific visualization type")
    config: Optional[Dict[str, Any]] = Field(default={}, description="Visualization configuration")


class EnhancedQueryRequest(BaseModel):
    """Enhanced query request with NLP features"""
    query: str = Field(..., description="Natural language query")
    connection_id: str = Field(..., description="Database connection ID")
    session_id: Optional[str] = Field(None, description="Session ID for context")
    language: Optional[str] = Field(None, description="Query language")
    auto_visualize: bool = Field(default=True, description="Auto-generate visualizations")
    maintain_context: bool = Field(default=True, description="Maintain conversation context")


class QueryIntentRequest(BaseModel):
    """Request model for query intent analysis"""
    query: str = Field(..., description="Query to analyze")


# Service instances
enhanced_query_service = EnhancedSmartQueryService()


@router.post("/execute", response_model=Dict[str, Any])
async def execute_enhanced_query(
    request: EnhancedQueryRequest,
    current_user: Dict = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Execute an enhanced query with NLP and visualization features.
    """
    try:
        # 1. Detect and handle language
        query_text = request.query
        if request.language:
            target_lang = Language(request.language)
        else:
            target_lang, confidence = await natural_language_enhancer.detect_language(query_text)
        
        # Translate to English if needed for processing
        if target_lang != Language.ENGLISH:
            translation = await natural_language_enhancer.translate_query(
                query_text,
                target_language=Language.ENGLISH,
                source_language=target_lang
            )
            query_text = translation.translated_text
        
        # 2. Maintain conversation context if requested
        context = None
        if request.maintain_context and request.session_id:
            context = await natural_language_enhancer.maintain_conversation(
                session_id=request.session_id,
                user_id=current_user["user_id"],
                query=query_text,
                language=target_lang
            )
            
            # Resolve follow-up queries
            query_text = await natural_language_enhancer.resolve_follow_up_query(
                query_text, context
            )
        
        # 3. Analyze query intent
        intent = await natural_language_enhancer.analyze_query_intent(query_text)
        
        # 4. Process query with enhanced service
        query_result = await enhanced_query_service.process_query(
            question=query_text,
            connection_id=request.connection_id,
            context={"intent": intent, "language": target_lang.value}
        )
        
        # 5. Auto-generate visualizations if requested
        visualizations = []
        if request.auto_visualize and query_result.get("data"):
            import pandas as pd
            df = pd.DataFrame(query_result["data"])
            
            if not df.empty:
                viz_result = await visualization_engine.create_auto_visualization(df)
                visualizations = [
                    {
                        "primary": viz_result.primary_chart,
                        "alternatives": viz_result.alternative_charts,
                        "insights": viz_result.data_insights,
                        "interactive_features": viz_result.interactive_features
                    }
                ]
        
        # 6. Prepare response
        response = {
            "success": True,
            "query": {
                "original": request.query,
                "processed": query_text,
                "language": target_lang.value,
                "intent": intent
            },
            "result": query_result,
            "visualizations": visualizations,
            "context": {
                "session_id": request.session_id,
                "has_context": context is not None,
                "conversation_length": len(context.previous_queries) if context else 0
            },
            "timestamp": datetime.now().isoformat()
        }
        
        # 7. Translate response back if needed
        if target_lang != Language.ENGLISH and query_result.get("explanation"):
            translation_back = await natural_language_enhancer.translate_query(
                query_result["explanation"],
                target_language=target_lang,
                source_language=Language.ENGLISH
            )
            response["result"]["explanation"] = translation_back.translated_text
        
        return response
        
    except Exception as e:
        logger.error(f"Enhanced query execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/suggest", response_model=List[Dict[str, Any]])
async def get_query_suggestions(
    request: QuerySuggestionRequest,
    current_user: Dict = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """
    Get intelligent query suggestions based on partial input.
    """
    try:
        # Get context if session provided
        context = None
        if request.session_id:
            context = natural_language_enhancer.contexts.get(request.session_id)
        
        # Get suggestions
        suggestions = await natural_language_enhancer.suggest_queries(
            partial_query=request.partial_query,
            context=context,
            limit=request.limit
        )
        
        # Format response
        return [
            {
                "query": s.query,
                "score": s.score,
                "category": s.category,
                "usage_count": s.usage_count,
                "last_used": s.last_used.isoformat() if s.last_used else None,
                "related_queries": s.related_queries[:3]  # Limit related queries
            }
            for s in suggestions
        ]
        
    except Exception as e:
        logger.error(f"Query suggestion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/translate", response_model=Dict[str, Any])
async def translate_query(
    request: TranslationRequest,
    current_user: Dict = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Translate query text between languages.
    """
    try:
        # Parse language codes
        target_lang = Language(request.target_language)
        source_lang = Language(request.source_language) if request.source_language else None
        
        # Perform translation
        result = await natural_language_enhancer.translate_query(
            text=request.text,
            target_language=target_lang,
            source_language=source_lang
        )
        
        return {
            "original_text": result.original_text,
            "translated_text": result.translated_text,
            "source_language": result.source_language.value,
            "target_language": result.target_language.value,
            "confidence": result.confidence
        }
        
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/visualize", response_model=Dict[str, Any])
async def create_visualization(
    request: VisualizationRequest,
    current_user: Dict = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Create intelligent visualizations from data.
    """
    try:
        import pandas as pd
        
        # Convert data to DataFrame
        df = pd.DataFrame(request.data)
        
        if df.empty:
            raise HTTPException(status_code=400, detail="No data provided for visualization")
        
        # Parse visualization type if provided
        viz_type = None
        if request.visualization_type:
            try:
                viz_type = VisualizationType(request.visualization_type)
            except ValueError:
                logger.warning(f"Unknown visualization type: {request.visualization_type}")
        
        # Create visualization
        result = await visualization_engine.create_auto_visualization(
            df=df,
            visualization_type=viz_type,
            config=request.config
        )
        
        return {
            "success": True,
            "primary_chart": result.primary_chart,
            "alternative_charts": result.alternative_charts,
            "insights": result.data_insights,
            "recommendations": [
                {
                    "type": r.visualization_type.value,
                    "confidence": r.confidence_score,
                    "reasoning": r.reasoning,
                    "alternatives": [a.value for a in r.alternatives]
                }
                for r in result.recommendations[:3]
            ],
            "interactive_features": result.interactive_features,
            "export_formats": list(result.export_formats.keys())
        }
        
    except Exception as e:
        logger.error(f"Visualization creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze-intent", response_model=Dict[str, Any])
async def analyze_query_intent(
    request: QueryIntentRequest,
    current_user: Dict = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Analyze the intent and structure of a natural language query.
    """
    try:
        intent = await natural_language_enhancer.analyze_query_intent(request.query)
        
        return {
            "query": request.query,
            "intent": intent,
            "detected_language": (await natural_language_enhancer.detect_language(request.query))[0].value
        }
        
    except Exception as e:
        logger.error(f"Intent analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/language-preference", response_model=Dict[str, Any])
async def set_language_preference(
    request: LanguagePreferenceRequest,
    current_user: Dict = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Set user's language preference.
    """
    try:
        language = Language(request.language)
        
        await natural_language_enhancer.set_language_preference(
            user_id=current_user["user_id"],
            language=language,
            auto_translate=request.auto_translate
        )
        
        return {
            "success": True,
            "language": language.value,
            "auto_translate": request.auto_translate
        }
        
    except Exception as e:
        logger.error(f"Setting language preference failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/language-preference", response_model=Dict[str, Any])
async def get_language_preference(
    current_user: Dict = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get user's language preference.
    """
    try:
        prefs = await natural_language_enhancer.get_language_preferences(
            user_id=current_user["user_id"]
        )
        
        return {
            "language": prefs.get("preferred_language", "en"),
            "auto_translate": prefs.get("auto_translate", "true").lower() == "true"
        }
        
    except Exception as e:
        logger.error(f"Getting language preference failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/supported-languages", response_model=List[Dict[str, str]])
async def get_supported_languages() -> List[Dict[str, str]]:
    """
    Get list of supported languages.
    """
    languages = [
        {"code": "en", "name": "English"},
        {"code": "es", "name": "Spanish"},
        {"code": "fr", "name": "French"},
        {"code": "de", "name": "German"},
        {"code": "zh", "name": "Chinese"},
        {"code": "ja", "name": "Japanese"},
        {"code": "ar", "name": "Arabic"},
        {"code": "ru", "name": "Russian"},
        {"code": "pt", "name": "Portuguese"},
        {"code": "it", "name": "Italian"},
        {"code": "ko", "name": "Korean"},
        {"code": "nl", "name": "Dutch"},
        {"code": "tr", "name": "Turkish"},
        {"code": "pl", "name": "Polish"},
        {"code": "sv", "name": "Swedish"},
        {"code": "az", "name": "Azerbaijani"},
        {"code": "uk", "name": "Ukrainian"},
        {"code": "kk", "name": "Kazakh"},
        {"code": "ka", "name": "Georgian"}
    ]
    
    return languages


@router.get("/visualization-types", response_model=List[Dict[str, Any]])
async def get_visualization_types() -> List[Dict[str, Any]]:
    """
    Get list of available visualization types.
    """
    viz_types = [
        {"type": "bar", "name": "Bar Chart", "category": "basic"},
        {"type": "line", "name": "Line Chart", "category": "basic"},
        {"type": "pie", "name": "Pie Chart", "category": "basic"},
        {"type": "scatter", "name": "Scatter Plot", "category": "basic"},
        {"type": "histogram", "name": "Histogram", "category": "statistical"},
        {"type": "box", "name": "Box Plot", "category": "statistical"},
        {"type": "violin", "name": "Violin Plot", "category": "statistical"},
        {"type": "heatmap", "name": "Heatmap", "category": "advanced"},
        {"type": "correlation_matrix", "name": "Correlation Matrix", "category": "statistical"},
        {"type": "treemap", "name": "Treemap", "category": "hierarchical"},
        {"type": "sunburst", "name": "Sunburst", "category": "hierarchical"},
        {"type": "time_series", "name": "Time Series", "category": "temporal"},
        {"type": "parallel_coordinates", "name": "Parallel Coordinates", "category": "multi-dimensional"},
        {"type": "radar", "name": "Radar Chart", "category": "multi-dimensional"},
        {"type": "waterfall", "name": "Waterfall Chart", "category": "financial"},
        {"type": "gauge", "name": "Gauge Chart", "category": "indicator"},
        {"type": "choropleth", "name": "Choropleth Map", "category": "geographical"},
        {"type": "sankey", "name": "Sankey Diagram", "category": "flow"}
    ]
    
    return viz_types