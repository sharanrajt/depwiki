# DepWiki API Documentation

FastAPI-based REST API for code indexing and RAG-based codebase chat.

## Base URL

```
http://localhost:8001
```

## Installation

1. Install dependencies:
```bash
cd backend
uv sync
```

2. Set up environment variables in `.env`:
```env
GOOGLE_API_KEY=your_google_api_key
CHROMA_HOST=localhost
CHROMA_PORT=8000
COLLECTION_NAME=codebase-embeddings
PORT=8001
HOST=0.0.0.0
```

3. Start ChromaDB (if not already running):
```bash
docker-compose up -d
```

4. Start the FastAPI server:
```bash
cd backend
uv run python main.py
```

Or using uvicorn directly:
```bash
cd backend
uv run uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

## API Endpoints

### 1. Root Endpoint

**GET** `/`

Returns basic API information.

**Response:**
```json
{
  "message": "DepWiki API",
  "version": "1.0.0",
  "docs": "/docs"
}
```

---

### 2. Health Check

**GET** `/health`

Check the health status of the API and its dependencies.

**Response:**
```json
{
  "status": "healthy",
  "rag_initialized": true,
  "chroma_connected": true
}
```

**Status Values:**
- `healthy`: All systems operational
- `degraded`: Some systems not available

---

### 3. Index Codebase

**POST** `/index`

Index a codebase directory into ChromaDB for RAG-based querying.

**Request Body:**
```json
{
  "directory_path": "/Users/sharanraj/Projects/adk-go"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Successfully indexed codebase at /Users/sharanraj/Projects/adk-go",
  "processed_files": 150,
  "skipped_files": 5,
  "total_chunks": 1250
}
```

**Process:**
1. Validates the directory path
2. Scans for code files (supports Python, JavaScript, TypeScript, Go, Java, etc.)
3. Splits files into chunks using language-aware splitters
4. Generates embeddings using Google's text-embedding-004
5. Stores in ChromaDB
6. Reinitializes RAG chat in the background

**Error Responses:**
- `400`: Directory not found or invalid path
- `500`: Indexing failed

**Example using curl:**
```bash
curl -X POST "http://localhost:8001/index" \
  -H "Content-Type: application/json" \
  -d '{"directory_path": "/path/to/your/codebase"}'
```

**Example using Python:**
```python
import requests

response = requests.post(
    "http://localhost:8001/index",
    json={"directory_path": "/path/to/your/codebase"}
)
print(response.json())
```

---

### 4. Chat with Codebase

**POST** `/chat`

Ask questions about the indexed codebase using RAG.

**Request Body:**
```json
{
  "question": "How do I create an adk-go application?",
  "show_context": false
}
```

**Parameters:**
- `question` (required): The question to ask about the codebase
- `show_context` (optional): Whether to include retrieved context in the response (default: false)

**Response (without context):**
```json
{
  "question": "How do I create an adk-go application?",
  "answer": "To create an adk-go application, you need to use the launcher package..."
}
```

**Response (with context):**
```json
{
  "question": "How do I create an adk-go application?",
  "answer": "To create an adk-go application, you need to use the launcher package...",
  "context": [
    {
      "file_path": "examples/launcher/main.go",
      "file_name": "main.go",
      "language": "go",
      "chunk_index": 0,
      "content_preview": "package main\n\nimport (\n\t\"github.com/adk-go/launcher\"..."
    }
  ]
}
```

**Error Responses:**
- `503`: RAG Chat not initialized (need to index first)
- `500`: Chat processing error

**Example using curl:**
```bash
curl -X POST "http://localhost:8001/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How do I create an adk-go application?",
    "show_context": true
  }'
```

**Example using Python:**
```python
import requests

response = requests.post(
    "http://localhost:8001/chat",
    json={
        "question": "How do I create an adk-go application?",
        "show_context": True
    }
)
print(response.json())
```

---

### 5. Get Relevant Documents

**GET** `/documents/{question}?k=5`

Retrieve relevant code chunks for a question without generating an answer. Useful for debugging and understanding retrieval quality.

**Parameters:**
- `question` (path parameter, required): The question to search for
- `k` (query parameter, optional): Number of documents to retrieve (default: 5)

**Response:**
```json
[
  {
    "rank": 1,
    "file_path": "examples/launcher/main.go",
    "file_name": "main.go",
    "language": "go",
    "chunk_index": 0,
    "total_chunks": 3,
    "content_length": 1250,
    "content": "package main\n\nimport (\n\t\"github.com/adk-go/launcher\"..."
  },
  {
    "rank": 2,
    "file_path": "pkg/launcher/launcher.go",
    "file_name": "launcher.go",
    "language": "go",
    "chunk_index": 1,
    "total_chunks": 5,
    "content_length": 1800,
    "content": "package launcher\n\ntype Launcher struct {..."
  }
]
```

**Error Responses:**
- `503`: RAG Chat not initialized
- `500`: Document retrieval error

**Example using curl:**
```bash
curl "http://localhost:8001/documents/How%20to%20create%20an%20adk-go%20application?k=5"
```

**Example using Python:**
```python
import requests

response = requests.get(
    "http://localhost:8001/documents/How to create an adk-go application",
    params={"k": 5}
)
print(response.json())
```

---

## Interactive API Documentation

FastAPI provides automatic interactive API documentation:

- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

These interfaces allow you to:
- View all endpoints and their parameters
- Test endpoints directly from the browser
- See request/response schemas
- Download OpenAPI specification

---

## Workflow Example

### Complete Workflow: Index and Query

```python
import requests
import time

BASE_URL = "http://localhost:8001"

# 1. Check health
health = requests.get(f"{BASE_URL}/health").json()
print("Health:", health)

# 2. Index a codebase
index_response = requests.post(
    f"{BASE_URL}/index",
    json={"directory_path": "/path/to/your/codebase"}
).json()
print("Indexing:", index_response)

# Wait for background reinitialization
time.sleep(5)

# 3. Ask questions
questions = [
    "How do I create an application?",
    "What are the main components?",
    "How do I run the examples?"
]

for question in questions:
    response = requests.post(
        f"{BASE_URL}/chat",
        json={"question": question, "show_context": False}
    ).json()
    
    print(f"\nQ: {question}")
    print(f"A: {response['answer']}")

# 4. Debug retrieval (optional)
docs = requests.get(
    f"{BASE_URL}/documents/How to create an application",
    params={"k": 3}
).json()

print(f"\nRetrieved {len(docs)} documents:")
for doc in docs:
    print(f"  - {doc['file_path']} (rank {doc['rank']})")
```

---

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Google API key for embeddings and LLM | Required |
| `CHROMA_HOST` | ChromaDB host | `localhost` |
| `CHROMA_PORT` | ChromaDB port | `8000` |
| `COLLECTION_NAME` | ChromaDB collection name | `codebase-embeddings` |
| `PORT` | FastAPI server port | `8001` |
| `HOST` | FastAPI server host | `0.0.0.0` |

### Supported File Types

The indexer processes the following file types:

**Code Files:**
- Python (`.py`)
- JavaScript (`.js`)
- TypeScript (`.ts`)
- Go (`.go`)
- Java (`.java`)
- C/C++ (`.c`, `.cpp`)
- Rust (`.rs`)
- Ruby (`.rb`)
- PHP (`.php`)
- Scala (`.scala`)
- Swift (`.swift`)
- Kotlin (`.kt`)
- C# (`.cs`)
- Solidity (`.sol`)

**Text Files:**
- Markdown (`.md`)
- JSON (`.json`)
- YAML (`.yaml`, `.yml`)
- TOML (`.toml`)
- INI (`.ini`)
- Config (`.cfg`, `.conf`)
- XML (`.xml`)
- Plain text (`.txt`)
- LaTeX (`.tex`)
- HTML (`.html`)

---

## Error Handling

All endpoints return appropriate HTTP status codes:

- `200`: Success
- `400`: Bad Request (invalid input)
- `500`: Internal Server Error
- `503`: Service Unavailable (dependencies not ready)

Error responses include a `detail` field with more information:

```json
{
  "detail": "Directory not found: /invalid/path"
}
```

---

## Performance Considerations

1. **Indexing**: Large codebases may take several minutes to index
2. **Embeddings**: Uses Google's text-embedding-004 (requires API key)
3. **Chunking**: Files are split into ~2000 character chunks with 200 character overlap
4. **Retrieval**: Default retrieves top 10 chunks for context
5. **Background Tasks**: RAG reinitialization happens in background after indexing

---

## Troubleshooting

### RAG Chat not initialized
- Ensure ChromaDB is running
- Index a codebase first using `/index` endpoint
- Check logs for initialization errors

### Connection refused to ChromaDB
- Verify ChromaDB is running: `docker-compose ps`
- Check CHROMA_HOST and CHROMA_PORT settings
- Try different host values (localhost, 127.0.0.1, host.docker.internal)

### Poor retrieval quality
- Ensure you're using the updated code with `task_type="retrieval_query"`
- Try increasing `k` parameter in `/documents` endpoint
- Check if relevant files were indexed

---

## Development

### Running in Development Mode

```bash
cd backend
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

The `--reload` flag enables auto-reload on code changes.

### Testing Endpoints

Use the interactive docs at http://localhost:8001/docs or tools like:
- curl
- Postman
- HTTPie
- Python requests library

---

## License

MIT License
