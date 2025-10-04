#!/usr/bin/env bash
set -e

echo "Starting Streamlit application..."
echo "Environment variables:"
echo "- PORT: ${PORT:-8501}"
echo "- PYTHONPATH: ${PYTHONPATH}"
echo "- APP_FILE: ${APP_FILE:-app.py}"

# Ensure data directory exists
mkdir -p /app/data/embeddings
chmod -R 755 /app/data/

# Check PDF files in curriculum directory
echo "Checking PDF files in /app/curriculum/..."
if [ -d "/app/curriculum" ]; then
    echo "✓ Found curriculum directory"
    echo "PDF files in curriculum directory:"
    ls -la /app/curriculum/*.pdf 2>/dev/null || echo "No PDF files found in curriculum directory"
else
    echo "✗ Curriculum directory not found"
fi

# List all files in app directory for debugging
echo "Files in /app directory:"
ls -la /app/ | head -20

# Graceful shutdown trap
trap "echo 'Stopping Streamlit...'; exit 0" SIGTERM

# Run Streamlit
exec streamlit run "${APP_FILE:-app.py}" \
    --server.port="${PORT:-8501}" \
    --server.address=0.0.0.0 \
    --server.headless=true \
    --server.enableCORS=false \
    --server.enableXsrfProtection=false \
    --browser.gatherUsageStats=false
