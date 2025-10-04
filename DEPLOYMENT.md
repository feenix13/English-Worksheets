# Coolify Deployment Guide

## Deploying Personalized English Worksheets to Coolify

This guide explains how to deploy your Streamlit application to a VPS using Coolify.

### Prerequisites

1. **Coolify Dashboard** access on your VPS
2. **Docker** support enabled in Coolify
3. **Git repository** with your application code
4. **OpenAI API Key** for the AI functionality

### Deployment Steps

#### 1. Prepare Your Repository

Ensure your Git repository contains:
- `Dockerfile` ✅
- `docker-compose.yml` ✅ 
- `.dockerignore` ✅
- `requirements.txt` ✅
- All application files (`app.py`, `agents/`, etc.)
- PDF curriculum files

#### 2. Coolify Application Setup

1. **Login to Coolify Dashboard**
   ```
   https://your-vps-domain.com
   ```

2. **Create New Application**
   - Click "Add Application"
   - Choose "Docker Compose" or "Dockerfile"
   - Select "Public Repository" or "Private Repository"

3. **Repository Configuration**
   ```
   Repository URL: https://github.com/yourusername/worksheets-app
   Branch: main
   Build Pack: Dockerfile
   ```

#### 3. Environment Variables

Set these environment variables in Coolify:

```bash
# Required
OPENAI_API_KEY=sk-proj-your-actual-openai-api-key-here
PORT=8501

# Optional (with defaults)
PYTHONDONTWRITEBYTECODE=1
PYTHONUNBUFFERED=1
PYTHONPATH=/app
```

#### 4. Port Configuration

- **Container Port**: `8501`
- **Public Port**: `80` or `443` (managed by Coolify)
- **Protocol**: `HTTP`

#### 5. Volume Mounts (Optional)

For persistent data storage:
```yaml
Volumes:
  - /app/data:/data/worksheets  # For embeddings and generated files
```

#### 6. Domain Configuration

1. **Custom Domain** (if you have one):
   ```
   Domain: worksheets.yourdomain.com
   ```

2. **Subdomain** (Coolify managed):
   ```
   Subdomain: worksheets.your-coolify-domain.com
   ```

### Deployment Configuration Files

#### Option A: Using Dockerfile (Recommended)

Coolify will use the `Dockerfile` in your repository root:
```dockerfile
# Already created - uses Python 3.11 slim
# Includes all dependencies and security best practices
```

#### Option B: Using Docker Compose

If you prefer compose, use the `docker-compose.yml`:
```yaml
# Already created - includes health checks and volume mounts
```

### Build and Deploy

1. **Trigger Build**
   - Push code to your Git repository
   - Coolify will automatically detect changes and build
   - Or manually trigger build from dashboard

2. **Monitor Build Process**
   ```bash
   # Build logs will show:
   Step 1/12 : FROM python:3.11-slim
   Step 2/12 : ENV PYTHONDONTWRITEBYTECODE=1
   ...
   Step 12/12 : CMD streamlit run app.py
   ```

3. **Verify Deployment**
   - Check application status in Coolify dashboard
   - Access your domain/subdomain
   - Test file upload and RAG index building

### Post-Deployment Tasks

#### 1. Build RAG Index
- Access your deployed application
- Click "Build RAG Index" to process curriculum PDFs
- This only needs to be done once

#### 2. Upload Test Data
- Use the sample `Students.xlsx` file
- Test worksheet generation functionality

#### 3. Monitor Application
- Check Coolify logs for any errors
- Monitor resource usage (CPU, memory)
- Set up backup for data volumes if needed

### Troubleshooting

#### Common Issues:

1. **Build Failures**
   ```bash
   # Check requirements.txt syntax
   # Verify all files are committed to Git
   # Check Dockerfile syntax
   ```

2. **Application Won't Start**
   ```bash
   # Verify environment variables
   # Check port configuration (8501)
   # Review application logs in Coolify
   ```

3. **OpenAI API Errors**
   ```bash
   # Verify OPENAI_API_KEY is set correctly
   # Check API key validity and credits
   # Review network connectivity
   ```

4. **PDF Processing Issues**
   ```bash
   # Ensure PDF files are in repository
   # Check file permissions
   # Verify volume mounts if using external storage
   ```

### Security Considerations

1. **Environment Variables**
   - Never commit `.env` files to Git
   - Use Coolify's secure environment variable storage
   - Rotate API keys regularly

2. **Network Security**
   - Use HTTPS (handled by Coolify)
   - Consider IP whitelisting if needed
   - Monitor access logs

3. **Data Protection**
   - Student data is processed in memory only
   - No persistent storage of student information
   - PDF embeddings stored in secure volumes

### Scaling Options

#### Horizontal Scaling
- Use Coolify's built-in load balancing
- Deploy multiple instances if needed

#### Vertical Scaling
- Increase container memory for large PDF processing
- Adjust CPU limits based on usage

#### Storage Scaling
- Monitor embedding data storage growth
- Set up automated backups for persistent volumes

### Maintenance

#### Regular Updates
```bash
# Update dependencies in requirements.txt
# Rebuild Docker image
# Test in staging before production deployment
```

#### Monitoring
- Set up Coolify alerts for downtime
- Monitor OpenAI API usage and costs
- Review application logs regularly

### Support Resources

- **Coolify Documentation**: https://docs.coolify.io
- **Streamlit Deployment**: https://docs.streamlit.io/deploy
- **OpenAI API**: https://platform.openai.com/docs

---

Your Streamlit application is now ready for production deployment on Coolify! 🚀