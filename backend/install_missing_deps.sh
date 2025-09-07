#!/bin/bash

# Install missing dependencies inside running Docker container
# This script installs ONLY the missing packages without rebuilding the image

echo "🔧 Installing missing NLP and Visualization dependencies..."
echo "================================================"

# Function to check if a package is installed
check_and_install() {
    package=$1
    echo -n "Checking $package... "
    
    # Check if package is already installed
    if docker exec ai-backend pip show "$package" > /dev/null 2>&1; then
        echo "✓ Already installed"
    else
        echo "📦 Installing..."
        docker exec ai-backend pip install --no-cache-dir "$package"
        if [ $? -eq 0 ]; then
            echo "  ✓ Installed successfully"
        else
            echo "  ⚠ Failed to install (optional)"
        fi
    fi
}

# Install critical missing dependencies
echo ""
echo "1️⃣ Installing Language Detection & Translation..."
check_and_install "langdetect"
check_and_install "googletrans==4.0.0-rc1"

echo ""
echo "2️⃣ Installing NLP Libraries..."
check_and_install "transformers"
check_and_install "torch"
check_and_install "fuzzywuzzy"
check_and_install "python-Levenshtein"

echo ""
echo "3️⃣ Installing spaCy (if not installed)..."
docker exec ai-backend pip show spacy > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "Installing spaCy..."
    docker exec ai-backend pip install --no-cache-dir spacy
    
    echo "Downloading language models..."
    docker exec ai-backend python -m spacy download en_core_web_sm || echo "English model download failed (optional)"
else
    echo "✓ spaCy already installed"
fi

echo ""
echo "4️⃣ Installing Visualization Libraries..."
check_and_install "plotly"
check_and_install "seaborn"
check_and_install "kaleido"

echo ""
echo "5️⃣ Installing Additional ML Libraries..."
check_and_install "scipy"
check_and_install "scikit-learn"

echo ""
echo "================================================"
echo "✅ Installation complete!"
echo ""
echo "Note: Some packages may be optional. The services will work with degraded functionality if some packages are missing."
echo ""
echo "To restart the backend with new dependencies:"
echo "  docker-compose restart ai-backend"