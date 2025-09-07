# 🚀 Installing Missing Dependencies Without Rebuilding Docker

## Quick Fix (Recommended)

Run this single command to install missing dependencies in your running container:

```bash
docker exec ai-backend pip install -r requirements_missing.txt
```

Then restart the backend:
```bash
docker-compose restart ai-backend
```

## Alternative Methods

### Method 1: Automatic Installation on Restart (With Entrypoint)

1. Make the entrypoint script executable:
```bash
chmod +x backend/docker-entrypoint.sh
```

2. Rebuild ONLY the last layer (fast):
```bash
docker-compose up -d --build ai-backend
```

This will use the new entrypoint that automatically installs missing packages on startup.

### Method 2: Manual Installation (No Rebuild)

Install packages one by one in the running container:

```bash
# Essential packages
docker exec ai-backend pip install langdetect==1.0.9
docker exec ai-backend pip install googletrans==4.0.0-rc1
docker exec ai-backend pip install fuzzywuzzy==0.18.0
docker exec ai-backend pip install python-Levenshtein==0.21.1
docker exec ai-backend pip install plotly==5.18.0
docker exec ai-backend pip install seaborn==0.13.0

# Restart after installation
docker-compose restart ai-backend
```

### Method 3: Using Python Script

Run the installation script inside the container:

```bash
docker cp backend/install_missing_deps.py ai-backend:/tmp/
docker exec ai-backend python /tmp/install_missing_deps.py
docker-compose restart ai-backend
```

## What Gets Installed

### Essential Packages (Small, Quick to Install)
- `langdetect` - Language detection
- `googletrans` - Translation services
- `fuzzywuzzy` - Fuzzy string matching
- `python-Levenshtein` - String similarity
- `plotly` - Interactive visualizations
- `seaborn` - Statistical visualizations

### Optional Packages (Large, Can Skip)
- `transformers` - Advanced NLP (very large)
- `torch` - Neural networks (very large)
- `spacy` - NLP processing (medium)

## Verify Installation

Check if packages are installed:

```bash
docker exec ai-backend pip list | grep -E "langdetect|googletrans|fuzzywuzzy|plotly|seaborn"
```

## Notes

- The system will work with reduced functionality if some packages are missing
- Core features remain available even without optional packages
- This approach avoids rebuilding the entire image with heavy LLM dependencies
- Installed packages persist until container is removed (not just restarted)

## If You Need Full Rebuild Later

Only if absolutely necessary:

```bash
docker-compose build --no-cache ai-backend
docker-compose up -d ai-backend
```

But this will rebuild everything including heavy LLM packages, which you want to avoid.