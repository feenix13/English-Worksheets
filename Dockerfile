# Use Python 3.11 slim image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PORT=8501

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set workdir
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy app code and all necessary files
COPY app.py start.sh ./
COPY agents ./agents
COPY scripts ./scripts

# Copy PDF files to a subdirectory to avoid Coolify auto-mount conflicts
RUN mkdir -p /app/curriculum
COPY *.pdf /app/curriculum/

# Create data directories  
RUN mkdir -p data/embeddings && \
    chmod -R 755 data/

# Streamlit config + permissions
RUN mkdir -p ~/.streamlit && \
    echo '[server]\nheadless = true\nport = 8501\naddress = "0.0.0.0"\nenableCORS = false\nenableXsrfProtection = false\n[browser]\ngatherUsageStats = false' > ~/.streamlit/config.toml && \
    chmod +x /app/start.sh


# Expose port
EXPOSE 8501

# Run app
CMD ["/app/start.sh"]
