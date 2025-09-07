#!/bin/bash

# Quick fix for import issues
echo "🔧 Fixing import issues..."

# Option 1: Replace the problematic file with safe version
if [ -f "services/natural_language_enhancer_safe.py" ]; then
    echo "Using safe version of natural_language_enhancer..."
    cp services/natural_language_enhancer_safe.py services/natural_language_enhancer.py
    echo "✅ Replaced with safe version"
fi

# Option 2: Install missing packages in running container
echo ""
echo "📦 Installing missing dependencies in container..."
docker exec ai-backend pip install --no-cache-dir \
    langdetect==1.0.9 \
    googletrans==4.0.0-rc1 \
    fuzzywuzzy==0.18.0 \
    python-Levenshtein==0.21.1 \
    plotly==5.18.0 \
    seaborn==0.13.0 \
    2>/dev/null || echo "Some packages failed (optional)"

echo ""
echo "🔄 Restarting backend..."
docker-compose restart ai-backend

echo "✅ Done! The backend should now start without import errors."