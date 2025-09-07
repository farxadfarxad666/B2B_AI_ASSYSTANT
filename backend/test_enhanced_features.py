"""
Test script for Natural Language Enhancements and Advanced Visualization Engine
"""

import asyncio
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List

# Import our new services
from services.natural_language_enhancer import (
    NaturalLanguageEnhancer,
    Language,
    QueryContext
)
from services.advanced_visualization_engine import (
    AdvancedVisualizationEngine,
    VisualizationType,
    DataProfile
)


async def test_natural_language_features():
    """Test Natural Language Enhancement features"""
    print("\n" + "="*60)
    print("TESTING NATURAL LANGUAGE ENHANCEMENTS")
    print("="*60)
    
    nlp = NaturalLanguageEnhancer()
    
    # Test 1: Language Detection
    print("\n1. Language Detection Test:")
    test_texts = {
        "Hello, how are you?": "English",
        "Bonjour, comment allez-vous?": "French",
        "Hola, ¿cómo estás?": "Spanish",
        "Guten Tag, wie geht es Ihnen?": "German",
        "你好，你好吗？": "Chinese"
    }
    
    for text, expected in test_texts.items():
        lang, confidence = await nlp.detect_language(text)
        print(f"  Text: '{text}'")
        print(f"  Detected: {lang.value} (confidence: {confidence:.2f})")
        print(f"  Expected: {expected}")
        print()
    
    # Test 2: Translation
    print("\n2. Translation Test:")
    translation_tests = [
        ("Show me sales data", Language.SPANISH),
        ("Analyze customer trends", Language.FRENCH),
        ("Generate monthly report", Language.GERMAN)
    ]
    
    for text, target_lang in translation_tests:
        result = await nlp.translate_query(text, target_lang)
        print(f"  Original: {result.original_text}")
        print(f"  Translated ({target_lang.value}): {result.translated_text}")
        print(f"  Confidence: {result.confidence:.2f}")
        print()
    
    # Test 3: Query Suggestions
    print("\n3. Query Suggestions Test:")
    partial_queries = [
        "show me sal",
        "customer life",
        "inventory lev",
        "profit and"
    ]
    
    for partial in partial_queries:
        suggestions = await nlp.suggest_queries(partial, limit=5)
        print(f"  Partial query: '{partial}'")
        print("  Suggestions:")
        for i, sugg in enumerate(suggestions[:3], 1):
            print(f"    {i}. {sugg.query} (score: {sugg.score:.2f}, category: {sugg.category})")
        print()
    
    # Test 4: Conversation Context
    print("\n4. Conversation Context Test:")
    session_id = "test_session_123"
    user_id = "test_user_456"
    
    # Simulate a conversation
    queries = [
        "Show me sales for last quarter",
        "What about the previous quarter?",  # Follow-up
        "Compare them side by side",  # Another follow-up
        "Now show inventory levels"  # Topic change
    ]
    
    for query in queries:
        context = await nlp.maintain_conversation(session_id, user_id, query)
        resolved = await nlp.resolve_follow_up_query(query, context)
        
        print(f"  Query: '{query}'")
        print(f"  Resolved: '{resolved}'")
        print(f"  Context entities: {list(context.entities.keys())}")
        print(f"  Conversation length: {len(context.previous_queries)}")
        print()
    
    # Test 5: Query Intent Analysis
    print("\n5. Query Intent Analysis Test:")
    intent_queries = [
        "Show me total sales for last month",
        "Compare revenue between Q1 and Q2",
        "Analyze customer churn rate",
        "Forecast sales for next quarter"
    ]
    
    for query in intent_queries:
        intent = await nlp.analyze_query_intent(query)
        print(f"  Query: '{query}'")
        print(f"  Intent: {json.dumps(intent, indent=4)}")
        print()
    
    print("Natural Language Enhancement tests completed!")


async def test_visualization_features():
    """Test Advanced Visualization Engine features"""
    print("\n" + "="*60)
    print("TESTING ADVANCED VISUALIZATION ENGINE")
    print("="*60)
    
    viz_engine = AdvancedVisualizationEngine()
    
    # Create sample datasets for testing
    
    # Dataset 1: Sales data (time series)
    dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
    sales_data = pd.DataFrame({
        'date': dates,
        'sales': np.random.randint(1000, 5000, size=len(dates)) + \
                np.sin(np.arange(len(dates)) * 2 * np.pi / 365) * 1000,
        'region': np.random.choice(['North', 'South', 'East', 'West'], size=len(dates)),
        'product': np.random.choice(['Product A', 'Product B', 'Product C'], size=len(dates))
    })
    
    # Dataset 2: Customer data (categorical + numeric)
    customer_data = pd.DataFrame({
        'customer_segment': np.random.choice(['Premium', 'Standard', 'Basic'], size=100),
        'age': np.random.randint(18, 70, size=100),
        'purchase_amount': np.random.exponential(scale=100, size=100),
        'satisfaction_score': np.random.uniform(1, 5, size=100),
        'retention_months': np.random.randint(1, 48, size=100)
    })
    
    # Dataset 3: Correlation data (multiple numeric)
    correlation_data = pd.DataFrame({
        'revenue': np.random.randn(50) * 1000 + 10000,
        'marketing_spend': np.random.randn(50) * 500 + 2000,
        'customer_count': np.random.randn(50) * 100 + 500,
        'product_quality': np.random.uniform(3, 5, size=50),
        'employee_satisfaction': np.random.uniform(2, 5, size=50)
    })
    
    # Test 1: Data Profiling
    print("\n1. Data Profile Analysis Test:")
    datasets = {
        "Sales Data": sales_data,
        "Customer Data": customer_data,
        "Correlation Data": correlation_data
    }
    
    for name, df in datasets.items():
        profile = await viz_engine.analyze_data(df)
        print(f"\n  {name} Profile:")
        print(f"    Rows: {profile.row_count}, Columns: {profile.column_count}")
        print(f"    Column Types: {dict(list(profile.column_types.items())[:3])}")
        print(f"    Time Series: {profile.time_series_detected}")
        print(f"    Missing Values: {sum(profile.missing_values.values()) > 0}")
    
    # Test 2: Automatic Visualization Selection
    print("\n\n2. Automatic Visualization Selection Test:")
    
    for name, df in datasets.items():
        profile = await viz_engine.analyze_data(df)
        recommendations = await viz_engine.select_visualization(profile)
        
        print(f"\n  {name} Recommendations:")
        for i, rec in enumerate(recommendations[:3], 1):
            print(f"    {i}. {rec.visualization_type.value}")
            print(f"       Confidence: {rec.confidence_score:.2f}")
            print(f"       Reasoning: {rec.reasoning}")
    
    # Test 3: Auto-create Visualizations
    print("\n\n3. Auto-create Visualizations Test:")
    
    for name, df in datasets.items():
        print(f"\n  Creating visualization for {name}...")
        result = await viz_engine.create_auto_visualization(df.head(50))  # Use subset for testing
        
        print(f"    Primary chart type: {result.primary_chart['type']}")
        print(f"    Alternative charts: {len(result.alternative_charts)}")
        print(f"    Insights generated: {len(result.data_insights)}")
        print(f"    Sample insights:")
        for insight in result.data_insights[:2]:
            print(f"      - {insight}")
    
    # Test 4: Specific Visualization Types
    print("\n\n4. Specific Visualization Types Test:")
    
    viz_types_to_test = [
        (VisualizationType.BAR, customer_data),
        (VisualizationType.LINE, sales_data),
        (VisualizationType.SCATTER, correlation_data),
        (VisualizationType.HEATMAP, correlation_data),
        (VisualizationType.PIE, customer_data),
        (VisualizationType.HISTOGRAM, customer_data),
        (VisualizationType.BOX, customer_data)
    ]
    
    for viz_type, df in viz_types_to_test:
        print(f"\n  Creating {viz_type.value} chart...")
        try:
            result = await viz_engine.create_auto_visualization(
                df.head(50),
                visualization_type=viz_type
            )
            print(f"    ✓ Successfully created {viz_type.value}")
            print(f"    Interactive features: {list(result.interactive_features.keys())[:5]}")
        except Exception as e:
            print(f"    ✗ Failed to create {viz_type.value}: {str(e)[:50]}")
    
    print("\n\nAdvanced Visualization Engine tests completed!")


async def test_integration():
    """Test integration between NLP and Visualization"""
    print("\n" + "="*60)
    print("TESTING INTEGRATION: NLP + VISUALIZATION")
    print("="*60)
    
    nlp = NaturalLanguageEnhancer()
    viz_engine = AdvancedVisualizationEngine()
    
    # Simulate a natural language query workflow
    print("\n1. End-to-End Query Processing:")
    
    # User query in Spanish
    original_query = "Muéstrame las ventas del último trimestre"
    print(f"  Original query (Spanish): '{original_query}'")
    
    # Detect language
    lang, conf = await nlp.detect_language(original_query)
    print(f"  Detected language: {lang.value} (confidence: {conf:.2f})")
    
    # Translate to English
    translation = await nlp.translate_query(original_query, Language.ENGLISH, lang)
    print(f"  Translated to English: '{translation.translated_text}'")
    
    # Analyze intent
    intent = await nlp.analyze_query_intent(translation.translated_text)
    print(f"  Intent analysis:")
    print(f"    Action: {intent['action']}")
    print(f"    Subject: {intent['subject']}")
    print(f"    Timeframe: {intent['timeframe']}")
    
    # Generate sample data based on intent
    print("\n2. Data Generation and Visualization:")
    
    # Create sample data matching the query
    dates = pd.date_range(end=datetime.now(), periods=90, freq='D')
    sample_data = pd.DataFrame({
        'date': dates,
        'sales': np.random.randint(5000, 20000, size=len(dates)),
        'region': np.random.choice(['North', 'South', 'East', 'West'], size=len(dates))
    })
    
    # Analyze and visualize
    profile = await viz_engine.analyze_data(sample_data)
    print(f"  Data profile: {profile.row_count} rows, time series: {profile.time_series_detected}")
    
    recommendations = await viz_engine.select_visualization(profile, user_intent=intent['action'])
    print(f"  Recommended visualization: {recommendations[0].visualization_type.value}")
    print(f"  Confidence: {recommendations[0].confidence_score:.2f}")
    
    # Create visualization
    viz_result = await viz_engine.create_auto_visualization(sample_data)
    print(f"  Visualization created: {viz_result.primary_chart['type']}")
    print(f"  Generated insights: {len(viz_result.data_insights)}")
    
    # Translate insights back to Spanish
    if viz_result.data_insights:
        first_insight = viz_result.data_insights[0]
        translated_insight = await nlp.translate_query(first_insight, lang, Language.ENGLISH)
        print(f"  Insight (English): {first_insight}")
        print(f"  Insight (Spanish): {translated_insight.translated_text}")
    
    print("\n\n3. Conversational Flow Test:")
    
    session_id = "integration_test_session"
    user_id = "integration_test_user"
    
    conversation_queries = [
        "Show me sales data for this year",
        "Break it down by region",
        "What's the trend?",
        "Compare with last year"
    ]
    
    for query in conversation_queries:
        print(f"\n  User: '{query}'")
        
        # Maintain context
        context = await nlp.maintain_conversation(session_id, user_id, query)
        resolved = await nlp.resolve_follow_up_query(query, context)
        print(f"  Resolved: '{resolved}'")
        
        # Get suggestions for next query
        suggestions = await nlp.suggest_queries(query[:10], context, limit=3)
        if suggestions:
            print(f"  Suggested next queries:")
            for sugg in suggestions[:2]:
                print(f"    - {sugg.query}")
    
    print("\n\nIntegration tests completed successfully!")


async def main():
    """Run all tests"""
    print("\n" + "="*80)
    print(" ENHANCED FEATURES TEST SUITE")
    print(" Natural Language Processing & Advanced Visualization")
    print("="*80)
    
    try:
        # Test Natural Language features
        await test_natural_language_features()
        
        # Test Visualization features
        await test_visualization_features()
        
        # Test Integration
        await test_integration()
        
        print("\n" + "="*80)
        print(" ALL TESTS COMPLETED SUCCESSFULLY! ✓")
        print("="*80)
        
    except Exception as e:
        print(f"\n\n❌ ERROR during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())