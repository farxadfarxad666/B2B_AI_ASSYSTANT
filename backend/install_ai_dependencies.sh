#!/bin/bash

echo "🚀 Installing AI Intelligence System Dependencies..."
echo "=================================================="

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "✅ Activating virtual environment..."
    source venv/bin/activate
elif [ -d ".venv" ]; then
    echo "✅ Activating virtual environment..."
    source .venv/bin/activate
else
    echo "⚠️  No virtual environment found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
fi

echo ""
echo "📦 Installing AI Intelligence libraries..."
echo "------------------------------------------"

# Install main AI dependencies
pip install --upgrade pip

# Install PyTorch (CPU version - change to GPU if needed)
echo "Installing PyTorch..."
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# Install other AI dependencies
echo "Installing scikit-learn and scipy..."
pip install scikit-learn>=1.3.0 scipy>=1.11.0

# Install NLP dependencies
echo "Installing spaCy..."
pip install spacy>=3.7.0

# Download spaCy language model
echo "Downloading spaCy English language model..."
python -m spacy download en_core_web_sm

# Install database and processing dependencies
echo "Installing additional dependencies..."
pip install aiosqlite>=0.19.0
pip install networkx>=3.1
pip install sqlparse>=0.4.4
pip install fuzzywuzzy>=0.18.0
pip install python-Levenshtein>=0.21.0

echo ""
echo "✅ AI Intelligence dependencies installed successfully!"
echo ""
echo "📊 Installed packages summary:"
echo "------------------------------"
pip list | grep -E "torch|scikit-learn|scipy|spacy|aiosqlite|networkx|sqlparse|fuzzywuzzy|Levenshtein"

echo ""
echo "🎯 Next steps:"
echo "1. Restart your backend server"
echo "2. The AI Intelligence will automatically activate"
echo "3. Check logs for 'AI Intelligence system initialized successfully'"
echo ""
echo "💡 To use GPU acceleration (if available):"
echo "   pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118"
echo ""
echo "✨ Your B2B AI Assistant now has extreme intelligence!"