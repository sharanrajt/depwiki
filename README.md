# DepWiki - Dependencies Wikipedia

[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/node.js-18+-green.svg)](https://nodejs.org/)
[![Docker](https://img.shields.io/badge/docker-required-blue.svg)](https://www.docker.com/)

DepWiki is an application that provides AI agents with MCP (Model Context Protocol) tool calling support, enabling them to access knowledge about private repositories and public repositories that are out of context for different LLMs.

This project solves the problem where AI-based coding agents struggle to gain insights into private repositories involved in a project. Private repositories can be part of multiple microservices or libraries that a particular project requires.

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Development](#development)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## Features

- **Code Indexing**: Automatically index codebases from local repositories or GitHub URLs
- **RAG Chat**: Ask questions about indexed codebases using Retrieval-Augmented Generation
- **MCP Integration**: Full Model Context Protocol support for seamless AI agent integration
- **Multi-Repository Support**: Handle both private and public repositories
- **Vector Storage**: Persistent storage using ChromaDB for efficient similarity search
- **Web Interface**: React-based frontend for chatting with indexed codebases
- **Workflow Orchestration**: Kestra integration for complex indexing workflows
- **Cost Optimization**: Intelligent selection of top dependencies to minimize processing

## Architecture

DepWiki consists of several interconnected components:

### Backend (FastAPI)
- **Language**: Python 3.12+
- **Framework**: FastAPI with automatic API documentation
- **Key Components**:
  - `code_indexer.py`: Handles code parsing, chunking, and embedding creation
  - `rag_chat.py`: Implements RAG-based question answering
  - `mcp_server.py`: MCP protocol implementation
  - `main.py`: API endpoints and application lifecycle

### Frontend (React)
- **Language**: JavaScript (ES6+)
- **Framework**: React 19 with Vite build system
- **Features**: Chat interface for interacting with indexed codebases

### Databases & Services
- **ChromaDB**: Vector database for storing code embeddings
- **PostgreSQL**: Primary database for Kestra workflows
- **Kestra**: Workflow orchestration for complex indexing tasks

### CLI Tool
- **depwiki-init.sh**: Bash script for initializing repositories and triggering indexing

## Prerequisites

- **Docker & Docker Compose**: For running the application stack
- **Python 3.12+**: For backend development
- **Node.js 18+**: For frontend development
- **Git**: For repository operations
- **Cline CLI**: For repository analysis (if using the init script)

## Installation

### Using Docker Compose (Recommended)

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd deepwiki-v2
   ```

2. **Create external network** (if not exists):
   ```bash
   docker network create shared-network
   ```

3. **Start all services**:
   ```bash
   docker-compose up -d
   ```

4. **Verify services are running**:
   - Backend API: http://localhost:8001
   - Frontend: http://localhost:3000 (after starting frontend)
   - Kestra UI: http://localhost:8080
   - ChromaDB: http://localhost:8000

### Manual Installation

#### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

#### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

## Usage

### CLI Usage

#### Initialize Local Repository
```bash
./depwiki-init.sh /path/to/repo-in-this-machine
```
This command analyzes a local repository and indexes its key dependencies.

#### Initialize from GitHub URL
```bash
./depwiki-init.sh --manual github-url
```
This fetches the repository temporarily to `/tmp` and triggers the indexer.

### API Usage

#### Index a Codebase
```bash
curl -X POST "http://localhost:8001/index" \
  -H "Content-Type: application/json" \
  -d '{"directory_path": "/path/to/your/codebase"}'
```

#### Chat with Indexed Codebase
```bash
curl -X POST "http://localhost:8001/chat" \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I create an application?", "show_context": false}'
```

#### Health Check
```bash
curl http://localhost:8001/health
```

### Web Interface

1. Open http://localhost:3000 in your browser
2. Ensure a codebase has been indexed via the API
3. Start chatting with your codebase

## API Documentation

The backend provides a comprehensive REST API. Full documentation is available at http://localhost:8001/docs when the backend is running.

### Core Endpoints

- `GET /` - API information
- `GET /health` - Health check with component status
- `POST /index` - Index a codebase directory
- `POST /chat` - Ask questions about indexed codebases
- `GET /documents/{question}` - Retrieve relevant documents for debugging

### Request/Response Examples

#### Index Request
```json
{
  "directory_path": "/Users/username/Projects/my-app"
}
```

#### Chat Request
```json
{
  "question": "How does the authentication system work?",
  "show_context": true
}
```

## Development

### Backend Development
```bash
cd backend
pip install -e .
# Run tests
pytest
# Run with auto-reload
uvicorn main:app --reload
```

### Frontend Development
```bash
cd frontend
npm run dev      # Start development server
npm run build    # Build for production
npm run preview  # Preview production build
```

### Running Tests
```bash
# Backend tests
cd backend && python -m pytest

# Frontend tests
cd frontend && npm test
```

## Configuration

### Environment Variables

#### Backend
- `PORT`: API server port (default: 8001)
- `HOST`: API server host (default: 0.0.0.0)
- `CHROMA_HOST`: ChromaDB host (default: localhost)
- `CHROMA_PORT`: ChromaDB port (default: 8000)

#### Kestra
- `KESTRA_CONFIGURATION`: YAML configuration for Kestra services
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`: Database credentials

### MCP Configuration

The MCP server configuration is defined in `backend/mcp_config.json`. This file contains:
- Tool definitions
- Resource mappings
- Server capabilities

## Troubleshooting

### Common Issues

1. **Docker Compose Fails to Start**
   - Ensure Docker daemon is running
   - Check if ports 8000, 8001, 8080 are available
   - Verify `shared-network` exists: `docker network ls`

2. **Indexing Fails**
   - Check file permissions on the target directory
   - Ensure ChromaDB is accessible
   - Review backend logs for detailed error messages

3. **RAG Chat Not Working**
   - Verify that indexing completed successfully
   - Check ChromaDB connection in health endpoint
   - Ensure embeddings were created properly

4. **MCP Integration Issues**
   - Validate `mcp_config.json` syntax
   - Check MCP server logs
   - Ensure AI agent supports MCP protocol

### Logs

- **Backend**: Check Docker logs: `docker-compose logs backend`
- **Kestra**: Access UI at http://localhost:8080 for workflow logs
- **ChromaDB**: Check container logs: `docker-compose logs chromadb`

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make your changes and add tests
4. Ensure all tests pass
5. Submit a pull request

### Code Style
- **Backend**: Follow PEP 8 guidelines
- **Frontend**: Use ESLint configuration
- **Commits**: Use conventional commit format
---