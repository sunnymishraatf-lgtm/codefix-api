# CodeFix API

A terminal-accessible code repair and formatting API.

## Quick Start

### Local (Python)
```bash
pip install -r requirements.txt
python main.py
```

### Docker
```bash
docker-compose up --build -d
```

## Render Deployment

### Option 1: Deploy from GitHub (Recommended)
1. Create a new repo on GitHub and push this code
2. Go to [dashboard.render.com](https://dashboard.render.com)
3. Click **New +** → **Web Service**
4. Connect your GitHub repo
5. Render auto-detects the `Dockerfile`
6. Click **Create Web Service**
7. Wait for build + deploy (2-3 minutes)
8. Copy the deployed URL (e.g., `https://codefix-api.onrender.com`)

### Option 2: Blueprint (Infrastructure as Code)
1. Push code to GitHub including `render.yaml`
2. Go to [dashboard.render.com/blueprints](https://dashboard.render.com/blueprints)
3. Click **New Blueprint Instance**
4. Connect repo
5. Render reads `render.yaml` and provisions the service automatically

## Usage (after deploy)

### Windows CMD / PowerShell
```bash
curl.exe -X POST https://YOUR_SERVICE.onrender.com/fix -H "Content-Type: application/json" -d "{\"code\":\"def hello()\n    print('world')\"}"
```

### Linux / Mac / Git Bash
```bash
curl -X POST https://YOUR_SERVICE.onrender.com/fix -H "Content-Type: application/json" -d '{"code":"def hello():\n    print(\'world\')"}'
```

### With language hint
```bash
curl.exe -X POST https://YOUR_SERVICE.onrender.com/fix -H "Content-Type: application/json" -d "{\"code\":\"function test(){ console.log('hi') }\",\"language\":\"javascript\"}"
```

## Endpoint

- `POST /fix` - Submit code to fix
- `GET /health` - Health check

## Response Format
```json
{
  "code": "def hello():\n    print('world')\n",
  "language": "python",
  "fixes_applied": ["Added missing colon", "Applied autopep8 formatting"],
  "status": "success"
}
```

## Files
- `main.py` - FastAPI application
- `requirements.txt` - Python dependencies
- `Dockerfile` - Docker image for Render
- `render.yaml` - Render Blueprint configuration
- `docker-compose.yml` - Local Docker setup
