#!/bin/bash

# Docker entrypoint script that installs missing dependencies on startup
# This runs every time the container starts

echo "🚀 B2B AI Assistant Backend Starting..."
echo "======================================="

# Check if we should install missing dependencies
if [ "$INSTALL_MISSING_DEPS" = "true" ] || [ ! -f "/app/.deps_installed" ]; then
    echo "📦 Checking for missing dependencies..."
    
    # Quick install of critical missing packages
    python3 -c "
import subprocess
import sys

packages_to_check = [
    'langdetect',
    'googletrans',
    'fuzzywuzzy',
    'python-Levenshtein',
    'plotly',
    'seaborn',
    'scipy',
    'scikit-learn'
]

for package in packages_to_check:
    try:
        __import__(package.replace('-', '_').split('==')[0])
    except ImportError:
        print(f'Installing {package}...')
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--no-cache-dir', package])
        except:
            print(f'Warning: Could not install {package} (optional)')
"
    
    # Mark that we've attempted to install dependencies
    touch /app/.deps_installed
    echo "✅ Dependency check complete"
else
    echo "✓ Dependencies already checked"
fi

echo ""
echo "🎯 Starting application..."
echo "======================================="

# Execute the original command
exec "$@"