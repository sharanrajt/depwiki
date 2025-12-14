# DepWiki Initialization Guide

## Overview

The `depwiki-init.sh` script automates the complete setup and initialization of the DepWiki project. It integrates Cline CLI to analyze repositories, identify critical dependencies, and set up a comprehensive RAG-based codebase documentation system.

## What It Does

The script performs the following operations:

1. **Docker Compose Health Check**: Ensures all required services are running
   - ChromaDB (vector database)
   - Kestra (workflow orchestration)
   - PostgreSQL (database)
   
2. **Backend Service Management**: Starts the FastAPI backend if not already running

3. **Cline CLI Integration**: Uses Cline to analyze the repository and identify top 5 critical dependencies

4. **Repository Indexing**: Indexes the current repository and identified dependencies into ChromaDB

5. **Workspace Rules Generation**: Creates `.clinerules` file with MCP configuration and project context

## Prerequisites

### Required Software

1. **Docker & Docker Compose**
   ```bash
   # Check if installed
   docker --version
   docker-compose --version
   ```

2. **Node.js (v20 or higher)**
   ```bash
   # Check version
   node --version
   ```

3. **Cline CLI**
   ```bash
   # Install globally
   npm install -g cline
   
   # Authenticate
   cline auth
   ```

4. **uv (Python package manager)**
   ```bash
   # Install uv
   pip install uv
   ```

5. **Python 3.12+**
   ```bash
   python --version
   ```

### Environment Setup

1. **Backend Environment Variables**
   
   Create `backend/.env` file:
   ```env
   GOOGLE_API_KEY=your_google_api_key_here
   CHROMA_HOST=localhost
   CHROMA_PORT=8000
   COLLECTION_NAME=codebase-embeddings
   PORT=8001
   HOST=0.0.0.0
   ```

2. **Docker Network**
   
   The script will automatically create the `shared-network` if it doesn't exist.

## Usage

### Basic Usage

Run the script from the project root directory:

```bash
./depwiki-init.sh
```

### What Happens During Execution

#### Step 1: Docker Compose Services Check
```
[INFO] Checking Docker Compose services...
[INFO] Starting Docker Compose services...
[SUCCESS] ChromaDB is running on port 8000
[SUCCESS] Kestra is running on port 8080
[SUCCESS] PostgreSQL is running on port 5432
```

#### Step 2: Backend Service Start
```
[INFO] Checking backend service...
[INFO] Starting backend service...
[SUCCESS] Backend is ready on port 8001
```

#### Step 3: Cline CLI Verification
```
[INFO] Checking Cline CLI installation...
[SUCCESS] Cline CLI is installed
[SUCCESS] Cline is authenticated
```

#### Step 4: Dependency Analysis
```
[INFO] Analyzing repository: /path/to/project
[INFO] Creating Cline instance...
[SUCCESS] Created Cline instance: localhost:50052
[INFO] Running dependency analysis with Cline...
[INFO] Waiting for analysis to complete (this may take a few minutes)...
[SUCCESS] Analysis completed
```

The Cline CLI will analyze your codebase and identify the top 5 most important dependencies based on:
- Frequency of imports/usage
- Core business logic impact
- Context window considerations

#### Step 5: Repository Preparation
```
[INFO] Preparing repositories for indexing...
[INFO] Repositories will be stored in: /tmp/depwiki-repos
[SUCCESS] Repositories prepared in /tmp/depwiki-repos
```

#### Step 6: Indexing Current Repository
```
[INFO] Indexing current repository...
[INFO] Calling indexer API...
[SUCCESS] Successfully indexed: /path/to/project
[INFO] Processed 150 files, created 1250 chunks
```

#### Step 7: Indexing Dependencies
```
[INFO] Indexing dependency: dependency-name
[SUCCESS] Successfully indexed: /tmp/depwiki-repos/dependency-name
```

#### Step 8: Workspace Rules Creation
```
[INFO] Creating workspace rules for Cline...
[SUCCESS] Created workspace rules: .clinerules
```

### Final Output

```
==========================================
DepWiki Initialization Complete!
==========================================

Services Status:
  - ChromaDB: http://localhost:8000
  - Backend API: http://localhost:8001
  - Kestra: http://localhost:8080

Workspace Rules: .clinerules
Indexed Repositories: /tmp/depwiki-repos

Next Steps:
  1. Start frontend: cd frontend && npm run dev
  2. Access API docs: http://localhost:8001/docs
  3. Use Cline with MCP: Configure backend/mcp_config.json in your Cline settings

Happy coding with DepWiki! 🚀
```

## Configuration

### Script Configuration Variables

Edit these at the top of `depwiki-init.sh`:

```bash
BACKEND_PORT=8001          # FastAPI backend port
CHROMA_PORT=8000           # ChromaDB port
KESTRA_PORT=8080           # Kestra port
POSTGRES_PORT=5432         # PostgreSQL port
TMP_DIR="/tmp/depwiki-repos"  # Temporary directory for dependencies
WORKSPACE_RULES_FILE=".clinerules"  # Workspace rules filename
MAX_DEPENDENCIES=5         # Maximum dependencies to analyze
```

## Generated Files

### 1. `.clinerules` - Workspace Rules

This file is created in your project root and contains:

- **Project Overview**: Architecture and component descriptions
- **Important Files**: Key files and their purposes
- **MCP Integration**: How to use the DepWiki MCP server with Cline
- **Indexed Repositories**: List of all indexed codebases
- **API Endpoints**: Backend API documentation
- **Development Workflow**: Step-by-step development guide
- **Best Practices**: Tips for using DepWiki effectively

### 2. `backend.log` - Backend Service Logs

Contains logs from the FastAPI backend service.

### 3. `backend.pid` - Backend Process ID

Contains the PID of the running backend process for management.

### 4. `/tmp/cline-analysis.log` - Cline Analysis Output

Contains the detailed output from Cline's dependency analysis.

## Using the MCP Server with Cline

After initialization, you can use the DepWiki MCP server in Cline:

### 1. Configure Cline MCP Settings

Add the MCP server configuration to your Cline settings:

```json
{
  "mcpServers": {
    "depwiki": {
      "command": "uv",
      "args": ["run", "python", "mcp_server.py"],
      "cwd": "/path/to/your/project/backend",
      "env": {
        "GOOGLE_API_KEY": "${GOOGLE_API_KEY}",
        "CHROMA_HOST": "localhost",
        "CHROMA_PORT": "8000",
        "COLLECTION_NAME": "codebase-embeddings"
      }
    }
  }
}
```

### 2. Use MCP in Cline

Once configured, Cline can use the MCP server to:
- Query indexed codebases
- Retrieve relevant code snippets
- Understand code relationships
- Access documentation from large codebases

Example prompts:
- "Using the depwiki MCP, find examples of authentication implementation"
- "Query the indexed codebase for database connection patterns"
- "Show me how error handling is implemented in the indexed repositories"

## Troubleshooting

### Issue: Docker services not starting

**Solution:**
```bash
# Check Docker status
docker ps

# Restart Docker Compose
docker-compose down
docker-compose up -d

# Check logs
docker-compose logs
```

### Issue: Backend fails to start

**Solution:**
```bash
# Check if port 8001 is already in use
lsof -i :8001

# Kill existing process
kill -9 $(lsof -t -i:8001)

# Check backend logs
cat backend.log

# Manually start backend
cd backend
uv run python main.py
```

### Issue: Cline CLI not authenticated

**Solution:**
```bash
# Run authentication wizard
cline auth

# Verify authentication
cline config list
```

### Issue: ChromaDB connection errors

**Solution:**
```bash
# Check ChromaDB container
docker ps | grep chroma

# Restart ChromaDB
docker-compose restart chromadb

# Check ChromaDB logs
docker-compose logs chromadb
```

### Issue: Indexing fails

**Solution:**
```bash
# Check backend health
curl http://localhost:8001/health

# Manually test indexing
curl -X POST http://localhost:8001/index \
  -H "Content-Type: application/json" \
  -d '{"directory_path": "/path/to/repo"}'

# Check backend logs
cat backend.log
```

### Issue: Cline analysis times out

**Solution:**
- Increase the `TIMEOUT` variable in the script (default: 300 seconds)
- Check Cline instance status: `cline instance list`
- View Cline logs: `cat /tmp/cline-analysis.log`

## Advanced Usage

### Custom Dependency Analysis

You can modify the analysis prompt in the `analyze_dependencies()` function to customize what Cline looks for:

```bash
ANALYSIS_PROMPT="Your custom analysis prompt here..."
```

### Manual Indexing

After initialization, you can manually index additional repositories:

```bash
curl -X POST http://localhost:8001/index \
  -H "Content-Type: application/json" \
  -d '{"directory_path": "/path/to/additional/repo"}'
```

### Querying Indexed Code

Use the chat API to query indexed code:

```bash
curl -X POST http://localhost:8001/chat \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How do I implement authentication?",
    "show_context": true
  }'
```

### Managing Cline Instances

```bash
# List all instances
cline instance list

# Kill specific instance
cline instance kill localhost:50052

# Kill all instances
cline instance kill --all
```

## Cleanup

To clean up resources:

```bash
# Stop backend
kill $(cat backend.pid)
rm backend.pid

# Stop Docker services
docker-compose down

# Remove temporary repositories
rm -rf /tmp/depwiki-repos

# Kill Cline instances
cline instance kill --all
```

## Integration with CI/CD

You can integrate this script into your CI/CD pipeline:

### GitHub Actions Example

```yaml
name: DepWiki Initialization

on:
  push:
    branches: [main]

jobs:
  initialize:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Setup Node.js
        uses: actions/setup-node@v2
        with:
          node-version: '20'
      
      - name: Install Cline CLI
        run: npm install -g cline
      
      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.12'
      
      - name: Install uv
        run: pip install uv
      
      - name: Run DepWiki Init
        env:
          GOOGLE_API_KEY: ${{ secrets.GOOGLE_API_KEY }}
        run: ./depwiki-init.sh
```

## Best Practices

1. **Regular Re-indexing**: Run the script periodically to keep the index up-to-date
2. **Monitor Storage**: ChromaDB storage can grow large; monitor disk usage
3. **Backup Configuration**: Keep backups of `.clinerules` and `backend/.env`
4. **Version Control**: Add `.clinerules` to version control for team sharing
5. **Security**: Never commit API keys; use environment variables
6. **Resource Management**: Stop unused Cline instances to free resources

## Support

For issues or questions:
- Check the logs: `backend.log`, `/tmp/cline-analysis.log`
- Review API documentation: http://localhost:8001/docs
- Check Cline documentation: https://docs.cline.bot

## License

This script is part of the DepWiki project and follows the same license.
