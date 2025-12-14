#!/usr/bin/env bash

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BACKEND_PORT=8001
CHROMA_PORT=8000
KESTRA_PORT=8080
POSTGRES_PORT=5432
TMP_DIR="/tmp/depwiki-repos"
WORKSPACE_RULES_FILE=".clinerules"
MAX_DEPENDENCIES=5

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if a port is listening
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

# Function to check if Docker Compose services are running
check_services_running() {
    # Check if all required services are running
    local services_running=true

    # Check ChromaDB container
    if ! docker ps --filter "name=chromadb" --filter "status=running" | grep -q chromadb; then
        services_running=false
    fi

    # Check PostgreSQL container
    if ! docker ps --filter "name=postgres" --filter "status=running" | grep -q postgres; then
        services_running=false
    fi

    # Check Kestra container (optional)
    if ! docker ps --filter "name=kestra" --filter "status=running" | grep -q kestra; then
        log_warning "Kestra service not running (optional service)"
    fi

    if $services_running; then
        return 0
    else
        return 1
    fi
}

# Function to check Docker Compose services
check_docker_compose() {
    log_info "Checking Docker Compose services..."

    if ! command_exists docker; then
        log_error "Docker is not installed. Please install Docker first."
        exit 1
    fi

    # Check if docker-compose.yaml exists
    if [ ! -f "docker-compose.yaml" ]; then
        log_error "docker-compose.yaml not found in current directory"
        exit 1
    fi

    # Check if shared-network exists, create if not
    if ! docker network inspect shared-network >/dev/null 2>&1; then
        log_info "Creating shared-network..."
        docker network create shared-network
        log_success "Created shared-network"
    fi

    # Check if services are already running
    if check_services_running; then
        log_success "Docker Compose services are already running"
    else
        # Start docker compose services
        log_info "Starting Docker Compose services..."
        if ! docker-compose up -d; then
            log_error "Failed to start Docker Compose services"
            exit 1
        fi

        # Wait for services to be ready
        log_info "Waiting for services to be ready..."
        sleep 5
    fi

    # Check ChromaDB
    if check_port $CHROMA_PORT; then
        log_success "ChromaDB is running on port $CHROMA_PORT"
    else
        log_error "ChromaDB is not running on port $CHROMA_PORT"
        exit 1
    fi

    # Check Kestra
    if check_port $KESTRA_PORT; then
        log_success "Kestra is running on port $KESTRA_PORT"
    else
        log_warning "Kestra is not running on port $KESTRA_PORT (optional service)"
    fi

    # Check PostgreSQL
    if check_port $POSTGRES_PORT; then
        log_success "PostgreSQL is running on port $POSTGRES_PORT"
    else
        log_warning "PostgreSQL is not running on port $POSTGRES_PORT"
    fi

    log_success "Docker Compose services are up and running"
}

# Function to start backend if not running
start_backend() {
    log_info "Checking backend service..."
    
    if check_port $BACKEND_PORT; then
        log_success "Backend is already running on port $BACKEND_PORT"
        return 0
    fi
    
    log_info "Starting backend service..."
    
    # Check if backend directory exists
    if [ ! -d "backend" ]; then
        log_error "Backend directory not found"
        exit 1
    fi
    
    # Start backend in background
    cd backend
    if command_exists uv; then
        nohup uv run python main.py > ../backend.log 2>&1 &
        BACKEND_PID=$!
        echo $BACKEND_PID > ../backend.pid
        log_info "Backend started with PID: $BACKEND_PID"
    else
        log_error "uv is not installed. Please install uv first: pip install uv"
        exit 1
    fi
    cd ..
    
    # Wait for backend to be ready
    log_info "Waiting for backend to be ready..."
    for i in {1..30}; do
        if check_port $BACKEND_PORT; then
            log_success "Backend is ready on port $BACKEND_PORT"
            return 0
        fi
        sleep 1
    done
    
    log_error "Backend failed to start within 30 seconds"
    exit 1
}

# Function to check if Cline CLI is installed
check_cline_cli() {
    log_info "Checking Cline CLI installation..."
    
    if ! command_exists cline; then
        log_error "Cline CLI is not installed. Installing..."
        npm install -g cline
        
        if ! command_exists cline; then
            log_error "Failed to install Cline CLI"
            exit 1
        fi
    fi
    
    log_success "Cline CLI is installed"
    
    # Check if authenticated
    log_info "Checking Cline authentication..."
    if ! cline config list >/dev/null 2>&1; then
        log_warning "Cline is not authenticated. Please run: cline auth"
        exit 1
    fi
    
    log_success "Cline is authenticated"
}

# Function to analyze repository and find important dependencies
analyze_dependencies() {
    local repo_path=$1
    log_info "Analyzing repository: $repo_path"

    # Create a new Cline instance
    log_info "Creating Cline instance..."
    set +e  # Temporarily disable exit on error
    INSTANCE_OUTPUT=$(cline instance new --default 2>&1)
    INSTANCE_EXIT_CODE=$?
    set -e  # Re-enable exit on error

    if [ $INSTANCE_EXIT_CODE -ne 0 ]; then
        log_warning "Failed to create new Cline instance, using existing default instance"
        # Try to get the default instance
        INSTANCE_ADDR=$(cline instance list 2>&1 | grep "✓" | awk '{print $1}')
        if [ -z "$INSTANCE_ADDR" ]; then
            log_error "No Cline instances available"
            return 1
        fi
    else
        INSTANCE_ADDR=$(echo "$INSTANCE_OUTPUT" | grep -oE '(localhost|127\.0\.0\.1):[0-9]+' | head -1)
        if [ -z "$INSTANCE_ADDR" ]; then
            log_warning "Could not parse instance address, using default"
            INSTANCE_ADDR=$(cline instance list 2>&1 | grep "✓" | awk '{print $1}')
        fi
    fi

    log_success "Using Cline instance: $INSTANCE_ADDR"

    # Create analysis prompt
    ANALYSIS_PROMPT="Analyze this repository at '$repo_path' and identify the top $MAX_DEPENDENCIES most important external dependencies or sub-repositories that are critical to understanding this codebase. For each dependency:
1. Provide the repository URL or package name
2. Explain why it's critical
3. Estimate the context window impact (high/medium/low)

Focus on dependencies that:
- Are frequently imported/used across the codebase
- Contain core business logic or frameworks
- Would cause major context loss if not indexed

Output the results in JSON format:
{
  \"dependencies\": [
    {
      \"name\": \"dependency-name\",
      \"url\": \"git-url-or-package-name\",
      \"reason\": \"why it's important\",
      \"priority\": \"high/medium/low\"
    }
  ]
}"

    # Run Cline analysis with manual timeout implementation
    log_info "Running dependency analysis with Cline..."
    log_info "This will analyze the codebase and may take a few minutes..."

    # Run the command in background and implement manual timeout
    set +e  # Temporarily disable exit on error for Cline task
    cline task new -y -m plan "$ANALYSIS_PROMPT" > /tmp/cline-analysis.log 2>&1 &
    CLINE_PID=$!

    # Wait for completion with timeout (300 seconds = 5 minutes)
    TIMEOUT=300
    ELAPSED=0
    COMPLETED=false

    log_info "Waiting for analysis to complete (timeout: 5 minutes)..."
    while [ $ELAPSED -lt $TIMEOUT ]; do
        if ! kill -0 $CLINE_PID 2>/dev/null; then
            # Process completed
            COMPLETED=true
            wait $CLINE_PID
            TASK_EXIT_CODE=$?
            break
        fi

        sleep 5
        ELAPSED=$((ELAPSED + 5))

        # Show progress every 30 seconds
        if [ $((ELAPSED % 30)) -eq 0 ]; then
            log_info "Still analyzing... (${ELAPSED}s elapsed)"
        fi
    done

    # If still running after timeout, kill it
    if ! $COMPLETED; then
        log_warning "Analysis timed out after ${TIMEOUT} seconds, terminating..."
        kill $CLINE_PID 2>/dev/null || true
        sleep 2
        kill -9 $CLINE_PID 2>/dev/null || true
        TASK_EXIT_CODE=124
    fi

    set -e

    # Check exit code
    if [ $TASK_EXIT_CODE -eq 124 ]; then
        log_warning "Analysis timed out after 5 minutes"
        log_info "Continuing with manual dependency specification..."
        return 1
    elif [ $TASK_EXIT_CODE -eq 0 ]; then
        log_success "Analysis completed successfully"
    else
        log_warning "Analysis completed with warnings (exit code: $TASK_EXIT_CODE)"
    fi

    # Extract dependencies from analysis
    log_info "Extracting dependency information..."

    # Check if analysis log exists and has content
    if [ -f "/tmp/cline-analysis.log" ] && [ -s "/tmp/cline-analysis.log" ]; then
        log_info "Analysis log created: /tmp/cline-analysis.log"
        # Show first few lines of the analysis
        log_info "Analysis results preview:"
        head -5 /tmp/cline-analysis.log | while IFS= read -r line; do
            log_info "  $line"
        done
    else
        log_warning "Analysis log is empty or not created"
    fi

    # For now, return the analysis log location
    echo "/tmp/cline-analysis.log"
}

# Function to download and prepare repositories
prepare_repositories() {
    local dependencies_file=$1
    
    log_info "Preparing repositories for indexing..."
    
    # Create tmp directory if it doesn't exist
    mkdir -p "$TMP_DIR"
    
    # Parse dependencies and clone/download them
    # This is a placeholder - actual implementation would parse the JSON output
    log_info "Repositories will be stored in: $TMP_DIR"
    
    # Example: Clone a repository
    # git clone <repo-url> "$TMP_DIR/repo-name"
    
    log_success "Repositories prepared in $TMP_DIR"
}

# Function to index repositories using backend API
index_repositories() {
    local repo_dir=$1
    
    log_info "Indexing repository: $repo_dir"
    
    # Check if backend is accessible
    if ! curl -s "http://localhost:$BACKEND_PORT/health" >/dev/null; then
        log_error "Backend is not accessible at http://localhost:$BACKEND_PORT"
        exit 1
    fi
    
    # Call indexer API
    log_info "Calling indexer API..."
    RESPONSE=$(curl -s -X POST "http://localhost:$BACKEND_PORT/index" \
        -H "Content-Type: application/json" \
        -d "{\"directory_path\": \"$repo_dir\"}")
    
    # Check response
    if echo "$RESPONSE" | grep -q '"status":"success"'; then
        log_success "Successfully indexed: $repo_dir"
        
        # Extract stats (compatible with both GNU and BSD grep)
        set +e  # Temporarily disable exit on error for grep
        PROCESSED=$(echo "$RESPONSE" | grep -o '"processed_files":[[:space:]]*[0-9]*' 2>/dev/null | grep -o '[0-9]*$' 2>/dev/null)
        CHUNKS=$(echo "$RESPONSE" | grep -o '"total_chunks":[[:space:]]*[0-9]*' 2>/dev/null | grep -o '[0-9]*$' 2>/dev/null)
        set -e  # Re-enable exit on error
        
        if [ -n "$PROCESSED" ] && [ -n "$CHUNKS" ]; then
            log_info "Processed $PROCESSED files, created $CHUNKS chunks"
        else
            log_info "Indexing completed successfully"
        fi
    else
        log_error "Failed to index: $repo_dir"
        log_error "Response: $RESPONSE"
        return 1
    fi
}

# Function to create workspace rules for Cline
create_workspace_rules() {
    log_info "Creating workspace rules for Cline using Cline CLI..."

    # Get current directory
    CURRENT_DIR=$(pwd)

    # Create workspace rules generation prompt
    RULES_PROMPT="Analyze this DepWiki project and generate comprehensive workspace rules for Cline (.clinerules file). The project is located at '$CURRENT_DIR'.

Based on the project structure, configuration files, and codebase, generate workspace rules that include:

1. **Project Overview**: Describe what DepWiki is and its purpose
2. **Architecture**: List and explain the main components (backend, frontend, databases, etc.)
3. **Important Files**: Identify key files and their purposes
4. **MCP Integration**: Document how the MCP server works and how to use it
5. **Indexed Repositories**: Include information about indexed repositories (if any exist in $TMP_DIR)
6. **API Endpoints**: List available backend API endpoints with their purposes
7. **Development Workflow**: Provide step-by-step development setup and usage instructions
8. **Best Practices**: Include relevant best practices for working with this codebase

Format the output as a proper .clinerules file with markdown sections and clear structure. Include:
- Current date as 'Last Indexed' timestamp
- Backend port: $BACKEND_PORT
- ChromaDB port: $CHROMA_PORT
- Kestra port: $KESTRA_PORT
- PostgreSQL port: $POSTGRES_PORT

Make the rules comprehensive but focused on helping developers understand and work effectively with this DepWiki codebase."

    # Try to generate workspace rules using Cline CLI
    log_info "Running Cline CLI to generate workspace rules..."

    # Use environment variables to pass data to avoid heredoc issues
    export CURRENT_DIR RULES_PROMPT TMP_DIR WORKSPACE_RULES_FILE BACKEND_PORT CHROMA_PORT KESTRA_PORT POSTGRES_PORT

    # Create a simple temporary script
    cat > /tmp/generate_rules_simple.sh << 'SIMPLE_EOF'
#!/bin/bash
cd "$CURRENT_DIR"
echo "Generating workspace rules with Cline CLI..."
cline task new -y -m plan "$RULES_PROMPT" 2>/dev/null | grep -A 100 "^#" | head -50 > /tmp/cline-rules-content.tmp
SIMPLE_EOF

    chmod +x /tmp/generate_rules_simple.sh

    # Run the script
    set +e
    /tmp/generate_rules_simple.sh
    SCRIPT_EXIT_CODE=$?
    set -e

    # Check if we got valid content
    if [ $SCRIPT_EXIT_CODE -eq 0 ] && [ -f "/tmp/cline-rules-content.tmp" ] && [ -s "/tmp/cline-rules-content.tmp" ]; then
        log_success "Cline CLI generated workspace rules successfully"

        # Use the generated content
        cat /tmp/cline-rules-content.tmp > "$WORKSPACE_RULES_FILE"

        # Add indexed repositories section if TMP_DIR has content
        if [ -d "$TMP_DIR" ] && [ "$(ls -A $TMP_DIR 2>/dev/null)" ]; then
            echo "" >> "$WORKSPACE_RULES_FILE"
            echo "### Indexed Repositories:" >> "$WORKSPACE_RULES_FILE"
            for repo in "$TMP_DIR"/*; do
                if [ -d "$repo" ]; then
                    repo_name=$(basename "$repo")
                    echo "- $repo_name (Path: $repo)" >> "$WORKSPACE_RULES_FILE"
                fi
            done
        fi

        # Add timestamp
        echo "" >> "$WORKSPACE_RULES_FILE"
        echo "**Last Indexed**: $(date)" >> "$WORKSPACE_RULES_FILE"

        log_success "Created workspace rules: $WORKSPACE_RULES_FILE"

        # Show preview
        log_info "Generated rules preview:"
        head -10 "$WORKSPACE_RULES_FILE" | while IFS= read -r line; do
            log_info "  $line"
        done
    else
        log_warning "Cline CLI workspace rules generation failed, using basic template"
        create_basic_workspace_rules
    fi

    # Clean up
    rm -f /tmp/generate_rules_simple.sh /tmp/cline-rules-content.tmp
}

# Function to create basic workspace rules as fallback
create_basic_workspace_rules() {
    log_info "Creating basic workspace rules template..."

    cat > "$WORKSPACE_RULES_FILE" << EOF
# DepWiki Workspace Rules for Cline

## Project Overview
This is the DepWiki project - a RAG-based codebase documentation and chat system.

## Architecture
- **Backend**: FastAPI server providing RAG chat and indexing APIs, also exposes MCP server
- **Frontend**: React-based UI for chatting with indexed codebases
- **ChromaDB**: Vector database for storing code embeddings
- **Kestra**: Workflow orchestration (optional)
- **PostgreSQL**: Database for Kestra

## Important Files
- \`backend/main.py\`: FastAPI server entry point
- \`backend/mcp_server.py\`: MCP server implementation
- \`backend/code_indexer.py\`: Code indexing logic
- \`backend/rag_chat.py\`: RAG chat implementation
- \`backend/mcp_config.json\`: MCP server configuration
- \`docker-compose.yaml\`: Service orchestration
- \`depwiki-init.sh\`: Initialization script

## Backend API Endpoints
- **Health Check**: GET http://localhost:$BACKEND_PORT/health
- **Index Codebase**: POST http://localhost:$BACKEND_PORT/index
- **Chat with Codebase**: POST http://localhost:$BACKEND_PORT/chat
- **Get Documents**: GET http://localhost:$BACKEND_PORT/documents/{question}

## Development Workflow
1. Start services: \`docker-compose up -d\`
2. Start backend: \`cd backend && uv run python main.py\`
3. Index a codebase: \`curl -X POST http://localhost:$BACKEND_PORT/index -H "Content-Type: application/json" -d '{"directory_path": "/path/to/repo"}'\`
4. Chat with indexed code: Use frontend or API

**Last Indexed**: $(date)
EOF

    log_success "Created basic workspace rules: $WORKSPACE_RULES_FILE"
}

# Function to cleanup on exit
cleanup() {
    log_info "Cleaning up..."

    # Only kill Cline instances created by this script (CLI instances from today)
    if command_exists cline; then
        if [ -n "$INSTANCE_ADDR" ]; then
            log_info "Cleaning up dependency analysis Cline instance: $INSTANCE_ADDR"
            cline instance kill "$INSTANCE_ADDR" 2>/dev/null || true
        fi

        if [ -n "$RULES_INSTANCE_ADDR" ]; then
            log_info "Cleaning up workspace rules Cline instance: $RULES_INSTANCE_ADDR"
            cline instance kill "$RULES_INSTANCE_ADDR" 2>/dev/null || true
        fi
    fi

    log_info "Cleanup completed"
}

# Set trap for cleanup
trap cleanup EXIT INT TERM

# Main execution
main() {
    log_info "Starting DepWiki initialization..."
    echo ""
    
    # Step 1: Check and start Docker Compose services
    check_docker_compose
    echo ""
    
    # Step 2: Start backend service
    start_backend
    echo ""
    
    # Step 3: Check Cline CLI
    check_cline_cli
    echo ""
    
    # Step 4: Analyze current repository for dependencies (optional)
    CURRENT_REPO=$(pwd)
    SKIP_ANALYSIS=${SKIP_ANALYSIS:-false}  # Default to true to avoid analysis issues

    if [ "$SKIP_ANALYSIS" = "true" ]; then
        log_warning "Skipping Cline dependency analysis (SKIP_ANALYSIS=true)"
        ANALYSIS_RESULT="/tmp/cline-analysis.log"
    else
        log_info "Analyzing current repository: $CURRENT_REPO"
        set +e  # Don't exit if analysis fails
        ANALYSIS_RESULT=$(analyze_dependencies "$CURRENT_REPO")
        ANALYSIS_EXIT_CODE=$?
        set -e

        if [ $ANALYSIS_EXIT_CODE -ne 0 ]; then
            log_warning "Dependency analysis failed or was skipped, continuing with indexing..."
        fi
    fi
    echo ""
    
    # Step 5: Prepare repositories (download dependencies)
    prepare_repositories "$ANALYSIS_RESULT"
    echo ""
    
    # Step 6: Index current repository
    log_info "Indexing current repository..."
    index_repositories "$CURRENT_REPO"
    echo ""
    
    # Step 7: Index downloaded dependencies
    if [ -d "$TMP_DIR" ]; then
        for repo in "$TMP_DIR"/*; do
            if [ -d "$repo" ]; then
                log_info "Indexing dependency: $(basename $repo)"
                index_repositories "$repo"
                echo ""
            fi
        done
    fi
    
    # Step 8: Create workspace rules
    create_workspace_rules
    echo ""
    
    # Final summary
    log_success "=========================================="
    log_success "DepWiki Initialization Complete!"
    log_success "=========================================="
    echo ""
    log_info "Services Status:"
    log_info "  - ChromaDB: http://localhost:$CHROMA_PORT"
    log_info "  - Backend API: http://localhost:$BACKEND_PORT"
    log_info "  - Kestra: http://localhost:$KESTRA_PORT"
    echo ""
    log_info "Workspace Rules: $WORKSPACE_RULES_FILE"
    log_info "Indexed Repositories: $TMP_DIR"
    echo ""
    log_info "Next Steps:"
    log_info "  1. Start frontend: cd frontend && npm run dev"
    log_info "  2. Access API docs: http://localhost:$BACKEND_PORT/docs"
    log_info "  3. Use Cline with MCP: Configure backend/mcp_config.json in your Cline settings"
    echo ""
    log_success "Happy coding with DepWiki! 🚀"
}

# Run main function
main "$@"
