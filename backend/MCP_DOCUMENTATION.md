# DepWiki MCP Server Documentation

Model Context Protocol (MCP) server for DepWiki - enables AI agents to index codebases and query them using RAG.

## Overview

The DepWiki MCP server exposes code indexing and RAG chat functionality as MCP tools that can be used by AI agents like Claude Desktop, Cline, or any MCP-compatible client.

## Features

- **Code Indexing**: Index entire codebases into a vector database
- **RAG Chat**: Ask questions about indexed codebases with context-aware answers
- **Document Retrieval**: Get relevant code chunks for debugging and analysis
- **Status Checking**: Monitor RAG system health and readiness

## Installation

### 1. Install Dependencies

```bash
cd backend
uv sync
```

This will install all required dependencies including the MCP SDK.

### 2. Set Up Environment Variables

Create or update `backend/.env`:

```env
GOOGLE_API_KEY=your_google_api_key_here
CHROMA_HOST=localhost
CHROMA_PORT=8000
COLLECTION_NAME=codebase-embeddings
```

### 3. Start ChromaDB

Make sure ChromaDB is running:

```bash
docker-compose up -d
```

## Configuration

### For Claude Desktop

Add the following to your Claude Desktop MCP configuration file:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "depwiki": {
      "command": "uv",
      "args": [
        "run",
        "python",
        "/Users/sharanraj/Projects/depwiki-v2/backend/mcp_server.py"
      ],
      "env": {
        "GOOGLE_API_KEY": "your_google_api_key_here",
        "CHROMA_HOST": "localhost",
        "CHROMA_PORT": "8000",
        "COLLECTION_NAME": "codebase-embeddings"
      }
    }
  }
}
```

**Important**: Replace `/Users/sharanraj/Projects/depwiki-v2/backend/mcp_server.py` with the absolute path to your `mcp_server.py` file.

### For Cline (VSCode Extension)

Add to Cline's MCP settings:

```json
{
  "mcpServers": {
    "depwiki": {
      "command": "uv",
      "args": [
        "run",
        "python",
        "mcp_server.py"
      ],
      "cwd": "/Users/sharanraj/Projects/depwiki-v2/backend",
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

## Available Tools

### 1. `index_codebase`

Index a codebase directory into ChromaDB for RAG-based querying.

**Parameters:**
- `directory_path` (string, required): Absolute path to the directory to index

**Example:**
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

**What it does:**
1. Scans all code files in the directory
2. Splits files into chunks using language-aware splitters
3. Generates embeddings using Google's text-embedding-004
4. Stores embeddings in ChromaDB
5. Reinitializes the RAG system

**Supported Languages:**
Python, JavaScript, TypeScript, Go, Java, C/C++, Rust, Ruby, PHP, Scala, Swift, Kotlin, C#, Solidity, Markdown, JSON, YAML, and more.

---

### 2. `chat_with_codebase`

Ask questions about an indexed codebase using RAG.

**Parameters:**
- `question` (string, required): Question to ask about the codebase
- `show_context` (boolean, optional): Whether to include retrieved code context (default: false)

**Example:**
```json
{
  "question": "How do I create an adk-go application?",
  "show_context": true
}
```

**Response:**
```json
{
  "question": "How do I create an adk-go application?",
  "answer": "To create an adk-go application, you need to use the launcher package...",
  "status": "success",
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

**What it does:**
1. Retrieves top 10 most relevant code chunks from the vector database
2. Uses Google's Gemini 2.0 Flash to generate an answer based on the context
3. Returns the answer and optionally the retrieved context

---

### 3. `get_relevant_documents`

Retrieve relevant code chunks without generating an answer.

**Parameters:**
- `question` (string, required): Question to search for relevant documents
- `k` (integer, optional): Number of documents to retrieve (default: 5, min: 1, max: 20)

**Example:**
```json
{
  "question": "How to use launcher in adk-go?",
  "k": 3
}
```

**Response:**
```json
{
  "question": "How to use launcher in adk-go?",
  "k": 3,
  "documents": [
    {
      "rank": 1,
      "file_path": "cmd/launcher/full/full.go",
      "file_name": "full.go",
      "language": "go",
      "chunk_index": 0,
      "total_chunks": 3,
      "content_length": 1250,
      "content": "// Copyright 2025 Google LLC..."
    }
  ],
  "status": "success"
}
```

**Use Cases:**
- Debugging retrieval quality
- Understanding what context would be used for a question
- Analyzing code coverage in the index

---

### 4. `check_rag_status`

Check the status of the RAG system.

**Parameters:** None

**Example:**
```json
{}
```

**Response:**
```json
{
  "status": "healthy",
  "rag_initialized": true,
  "chroma_connected": true,
  "message": "RAG system is ready"
}
```

**Status Values:**
- `healthy`: All systems operational
- `degraded`: Some systems not available

---

## Usage Examples

### Example 1: Index and Query a Codebase

```
User: Can you index the adk-go codebase at /Users/sharanraj/Projects/adk-go?

Agent: [Uses index_codebase tool]
{
  "directory_path": "/Users/sharanraj/Projects/adk-go"
}

Response: Successfully indexed 150 files with 1250 chunks.

User: How do I create an adk-go application?

Agent: [Uses chat_with_codebase tool]
{
  "question": "How do I create an adk-go application?",
  "show_context": false
}

Response: To create an adk-go application, you need to use the launcher package...
```

### Example 2: Debug Retrieval Quality

```
User: What code chunks are retrieved for "how to use launcher"?

Agent: [Uses get_relevant_documents tool]
{
  "question": "how to use launcher",
  "k": 5
}

Response: Retrieved 5 documents:
1. cmd/launcher/full/full.go (rank 1)
2. cmd/launcher/prod/prod.go (rank 2)
...
```

### Example 3: Check System Status

```
User: Is the RAG system ready?

Agent: [Uses check_rag_status tool]
{}

Response: RAG system is healthy and ready to use.
```

---

## Architecture

```
┌─────────────────┐
│   AI Agent      │
│ (Claude/Cline)  │
└────────┬────────┘
         │ MCP Protocol
         │
┌────────▼────────┐
│  MCP Server     │
│  (mcp_server.py)│
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
┌───▼──┐  ┌──▼────┐
│Index │  │ RAG   │
│er    │  │ Chat  │
└───┬──┘  └──┬────┘
    │        │
    └────┬───┘
         │
    ┌────▼────┐
    │ChromaDB │
    │(Vector  │
    │Database)│
    └─────────┘
```

## How It Works

1. **Initialization**: MCP server starts and attempts to initialize RAG chat
2. **Tool Discovery**: AI agent discovers available tools via MCP protocol
3. **Tool Execution**: Agent calls tools with appropriate parameters
4. **Processing**: Server executes the requested operation
5. **Response**: Results are returned to the agent in JSON format

## Troubleshooting

### MCP Server Not Starting

**Issue**: Server fails to start
**Solution**: 
- Check that all dependencies are installed: `uv sync`
- Verify ChromaDB is running: `docker-compose ps`
- Check environment variables in `.env`

### RAG Not Initialized

**Issue**: `check_rag_status` shows `rag_initialized: false`
**Solution**:
- Index a codebase first using `index_codebase` tool
- Check ChromaDB connection
- Verify GOOGLE_API_KEY is set correctly

### Poor Retrieval Quality

**Issue**: Irrelevant code chunks being retrieved
**Solution**:
- Ensure you're using the updated code with `task_type="retrieval_query"`
- Try different phrasings of your question
- Use `get_relevant_documents` to debug what's being retrieved
- Consider re-indexing the codebase

### Connection Refused to ChromaDB

**Issue**: Cannot connect to ChromaDB
**Solution**:
- Start ChromaDB: `docker-compose up -d`
- Check CHROMA_HOST and CHROMA_PORT settings
- Try different host values (localhost, 127.0.0.1)

---

## Testing the MCP Server

### Manual Testing

You can test the MCP server directly using the MCP inspector:

```bash
cd backend
npx @modelcontextprotocol/inspector uv run python mcp_server.py
```

This will open a web interface where you can:
- View available tools
- Test tool calls
- Inspect responses
- Debug issues

### Integration Testing

Test with Claude Desktop:
1. Add the server to Claude Desktop config
2. Restart Claude Desktop
3. Start a new conversation
4. Ask Claude to use the DepWiki tools

---

## Best Practices

1. **Index First**: Always index a codebase before trying to chat
2. **Check Status**: Use `check_rag_status` to verify system readiness
3. **Specific Questions**: Ask specific, focused questions for better results
4. **Use Context**: Enable `show_context` when you need to see source code
5. **Debug Retrieval**: Use `get_relevant_documents` to understand retrieval quality

---

## Security Considerations

1. **API Keys**: Never commit API keys to version control
2. **Path Validation**: The server validates directory paths before indexing
3. **Resource Limits**: Consider setting limits on indexing large codebases
4. **Access Control**: MCP server runs with the same permissions as the user

---

## Performance Tips

1. **Batch Indexing**: Index large codebases during off-peak hours
2. **Chunk Size**: Default 2000 characters works well for most cases
3. **Retrieval Count**: Default k=10 provides good context without overwhelming the LLM
4. **Caching**: ChromaDB caches embeddings for faster subsequent queries

---

## Limitations

1. **File Size**: Files larger than 1MB are skipped during indexing
2. **Binary Files**: Only text-based files are indexed
3. **Language Support**: Limited to languages supported by LangChain splitters
4. **Concurrent Access**: Single RAG instance per server

---

## Future Enhancements

- [ ] Support for multiple codebase collections
- [ ] Incremental indexing (update only changed files)
- [ ] Custom chunking strategies per language
- [ ] Metadata filtering in queries
- [ ] Streaming responses for large answers
- [ ] Multi-modal support (diagrams, images)

---

## Contributing

To add new tools or features:

1. Add tool definition in `list_tools()`
2. Implement handler in `call_tool()`
3. Update this documentation
4. Test with MCP inspector
5. Submit pull request

---

## License

MIT License

---

## Support

For issues or questions:
- GitHub Issues: [Create an issue](https://github.com/your-repo/issues)
- Documentation: See API_DOCUMENTATION.md for REST API details
- MCP Spec: https://modelcontextprotocol.io/
