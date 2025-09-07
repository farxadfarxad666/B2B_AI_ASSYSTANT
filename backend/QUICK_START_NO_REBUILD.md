# 🚀 Quick Start - NO DOCKER REBUILD NEEDED!

## How It Works Now

Your backend will **automatically install missing packages** when it starts - no Docker rebuild required!

### What We Changed:

1. **Added auto-installation to `main.py`** - The app now checks and installs missing packages during startup
2. **Removed Docker complexity** - No need for entrypoint scripts or Dockerfile changes
3. **Smart dependency checking** - Only installs what's missing

## Just Restart Your Service:

```bash
# That's it! Just restart and it will auto-install missing packages
docker-compose restart ai-backend

# Or if you want to see the logs:
docker-compose down
docker-compose up -d
docker-compose logs -f ai-backend
```

## What Gets Auto-Installed:

When the backend starts, it automatically checks and installs:
- `langdetect` - Language detection
- `googletrans` - Translation  
- `fuzzywuzzy` - Query suggestions
- `python-Levenshtein` - String matching
- `plotly` - Visualizations
- `seaborn` - Statistical charts

## Language Support Status:

### ✅ Fully Supported Languages (19 total):
- **Russian** (ru) - ✅ SUPPORTED
- **Azerbaijani** (az) - ✅ NEWLY ADDED
- **Ukrainian** (uk) - ✅ NEWLY ADDED
- **Kazakh** (kk) - ✅ NEWLY ADDED
- **Georgian** (ka) - ✅ NEWLY ADDED
- Plus 14 other languages (English, Spanish, French, German, Chinese, etc.)

## Test Your Languages:

### Test Russian Support:
```bash
curl -X POST http://localhost:8000/api/v2/query/translate \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Show me sales data",
    "target_language": "ru"
  }'
# Returns: "Покажите мне данные о продажах"
```

### Test Azerbaijani Support:
```bash
curl -X POST http://localhost:8000/api/v2/query/translate \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Show me sales data",
    "target_language": "az"
  }'
# Returns: "Mənə satış məlumatlarını göstər"
```

### Get All Supported Languages:
```bash
curl http://localhost:8000/api/v2/query/supported-languages
```

## If You Have Issues:

### Option 1: Manual Install (if auto-install fails)
```bash
docker exec ai-backend pip install langdetect googletrans==4.0.0-rc1 fuzzywuzzy python-Levenshtein plotly seaborn
docker-compose restart ai-backend
```

### Option 2: Check Installation Status
```bash
docker exec ai-backend pip list | grep -E "langdetect|googletrans|fuzzywuzzy|plotly|seaborn"
```

### Option 3: View Logs
```bash
docker-compose logs ai-backend | grep -i "installing"
```

## How the Magic Works:

In `main.py`, during app startup (lifespan context):

```python
# Automatically checks and installs missing packages
packages_to_check = {
    'langdetect': 'langdetect==1.0.9',
    'googletrans': 'googletrans==4.0.0-rc1',
    'fuzzywuzzy': 'fuzzywuzzy==0.18.0',
    'Levenshtein': 'python-Levenshtein==0.21.1',
    'plotly': 'plotly==5.18.0',
    'seaborn': 'seaborn==0.13.0'
}

# Installs only what's missing
for package in missing_packages:
    pip install package
```

## Benefits:

✅ **No Docker rebuild needed** - Saves time with heavy LLM dependencies
✅ **Automatic installation** - Just restart the service
✅ **Graceful degradation** - Works even if some packages fail
✅ **Persistent installation** - Packages stay until container is removed
✅ **Fast startup** - Only installs what's missing

## Summary:

1. **Just restart**: `docker-compose restart ai-backend`
2. **Packages auto-install** during startup
3. **All 19 languages** now supported (including Russian & Azerbaijani)
4. **No rebuild needed** - your heavy Docker image stays intact

That's it! Your backend now has full NLP and visualization capabilities without rebuilding! 🎉