#!/usr/bin/env python3
"""
Install missing dependencies without rebuilding Docker image
Run this inside the container: docker exec ai-backend python install_missing_deps.py
"""

import subprocess
import sys

def is_installed(package):
    """Check if a package is installed"""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "show", package.split("==")[0].split("[")[0]],
            capture_output=True,
            text=True
        )
        return result.returncode == 0
    except:
        return False

def install_package(package):
    """Install a single package"""
    if is_installed(package):
        print(f"✓ {package} already installed")
        return True
    
    print(f"📦 Installing {package}...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "--no-cache-dir", package
        ])
        print(f"  ✓ {package} installed successfully")
        return True
    except subprocess.CalledProcessError:
        print(f"  ⚠ {package} failed to install (may be optional)")
        return False

# Essential packages for new features
ESSENTIAL_PACKAGES = [
    # For Natural Language Processing
    "langdetect==1.0.9",
    "googletrans==4.0.0-rc1", 
    "fuzzywuzzy==0.18.0",
    "python-Levenshtein==0.21.1",
    
    # For Advanced Visualization  
    "plotly==5.18.0",
    "seaborn==0.13.0",
    "scipy==1.11.4",
    "scikit-learn==1.3.2",
    "kaleido==0.2.1",
]

# Optional packages (nice to have but not critical)
OPTIONAL_PACKAGES = [
    "transformers==4.36.2",  # Large package, optional
    "torch==2.1.2",  # Very large, optional
    "spacy==3.7.2",  # NLP, optional
]

def main():
    print("🔧 Installing Missing Dependencies for NLP & Visualization")
    print("=" * 60)
    
    # Install essential packages
    print("\n1️⃣ Installing Essential Packages...")
    print("-" * 40)
    for package in ESSENTIAL_PACKAGES:
        install_package(package)
    
    # Try to install optional packages
    print("\n2️⃣ Installing Optional Packages (may skip if too large)...")
    print("-" * 40)
    for package in OPTIONAL_PACKAGES:
        install_package(package)
    
    # Download spaCy models if spaCy is installed
    if is_installed("spacy"):
        print("\n3️⃣ Downloading spaCy Language Models...")
        print("-" * 40)
        try:
            subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])
            print("  ✓ English model downloaded")
        except:
            print("  ⚠ Language model download failed (optional)")
    
    print("\n" + "=" * 60)
    print("✅ Installation Complete!")
    print("\nNote: The system will work with reduced functionality if some")
    print("optional packages are missing. Core features remain available.")
    print("\nRestart the backend to apply changes:")
    print("  docker-compose restart ai-backend")

if __name__ == "__main__":
    main()