#!/usr/bin/env python3
"""MCP Server for DepWiki - Exposes code indexing and RAG chat as MCP tools and resources."""

import asyncio
import json
import os
from typing import Any, Optional
from dotenv import load_dotenv

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
    LoggingLevel
)

from code_indexer import CodeIndexer
from rag_chat import CodeRAGChat

# Load environment variables
load_dotenv()

# Global instances
rag_chat_instance: Optional[CodeRAGChat] = None
server = Server("depwiki-mcp-server")


def initialize_rag_chat():
    """Initialize the RAG chat instance."""
    global rag_chat_instance
    try:
        rag_chat_instance = CodeRAGChat()
        rag_chat_instance.initialize_components()
        return True
    except Exception as e:
        print(f"Warning: Could not initialize RAG Chat: {str(e)}")
        return False


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="index_codebase",
            description=(
                "Index a codebase directory into ChromaDB for RAG-based querying. "
                "This tool scans all code files in the directory, splits them into chunks, "
                "generates embeddings, and stores them in a vector database. "
                "Supports Python, JavaScript, TypeScript, Go, Java, C/C++, Rust, and many other languages."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "directory_path": {
                        "type": "string",
                        "description": "Absolute path to the directory to index"
                    }
                },
                "required": ["directory_path"]
            }
        ),
        Tool(
            name="chat_with_codebase",
            description=(
                "Ask questions about an indexed codebase using RAG (Retrieval Augmented Generation). "
                "This tool retrieves relevant code chunks from the vector database and uses an LLM "
                "to generate accurate answers based on the actual codebase content. "
                "The codebase must be indexed first using the index_codebase tool."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "question": {
                        "type": "string",
                        "description": "Question to ask about the codebase"
                    },
                    "show_context": {
                        "type": "boolean",
                        "description": "Whether to include retrieved code context in the response",
                        "default": False
                    }
                },
                "required": ["question"]
            }
        ),
        Tool(
            name="get_relevant_documents",
            description=(
                "Retrieve relevant code chunks for a question without generating an answer. "
                "Useful for debugging retrieval quality and understanding what context would be used. "
                "Returns the top-k most relevant code chunks with metadata."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "question": {
                        "type": "string",
                        "description": "Question to search for relevant documents"
                    },
                    "k": {
                        "type": "integer",
                        "description": "Number of documents to retrieve",
                        "default": 5,
                        "minimum": 1,
                        "maximum": 20
                    }
                },
                "required": ["question"]
            }
        ),
        Tool(
            name="check_rag_status",
            description=(
                "Check the status of the RAG system, including whether it's initialized "
                "and connected to ChromaDB. Use this to verify the system is ready before "
                "attempting to chat or retrieve documents."
            ),
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls."""
    global rag_chat_instance
    
    try:
        if name == "index_codebase":
            directory_path = arguments.get("directory_path")
            
            if not directory_path:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "error": "directory_path is required",
                        "status": "error"
                    }, indent=2)
                )]
            
            if not os.path.exists(directory_path):
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "error": f"Directory not found: {directory_path}",
                        "status": "error"
                    }, indent=2)
                )]
            
            if not os.path.isdir(directory_path):
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "error": f"Path is not a directory: {directory_path}",
                        "status": "error"
                    }, indent=2)
                )]
            
            # Run indexing
            indexer = CodeIndexer()
            success = indexer.run(directory_path)
            
            if not success:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "error": "Indexing failed. Check logs for details.",
                        "status": "error"
                    }, indent=2)
                )]
            
            # Reinitialize RAG chat
            initialize_rag_chat()
            
            result = {
                "status": "success",
                "message": f"Successfully indexed codebase at {directory_path}",
                "processed_files": indexer.processed_files,
                "skipped_files": indexer.skipped_files,
                "total_chunks": len(indexer.all_documents)
            }
            
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "chat_with_codebase":
            if rag_chat_instance is None:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "error": "RAG Chat not initialized. Please index a codebase first using index_codebase tool.",
                        "status": "error"
                    }, indent=2)
                )]
            
            question = arguments.get("question")
            show_context = arguments.get("show_context", False)
            
            if not question:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "error": "question is required",
                        "status": "error"
                    }, indent=2)
                )]
            
            # Get answer
            answer = rag_chat_instance.chat(question, show_context=False)
            
            result = {
                "question": question,
                "answer": answer,
                "status": "success"
            }
            
            # Optionally include context
            if show_context:
                try:
                    relevant_docs = rag_chat_instance.get_relevant_documents(question, k=5)
                    context = []
                    for doc in relevant_docs:
                        context.append({
                            "file_path": doc.metadata.get("file_path", "Unknown"),
                            "file_name": doc.metadata.get("file_name", "Unknown"),
                            "language": doc.metadata.get("language", "Unknown"),
                            "chunk_index": doc.metadata.get("chunk_index", 0),
                            "content_preview": doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content
                        })
                    result["context"] = context
                except Exception as e:
                    result["context_error"] = str(e)
            
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "get_relevant_documents":
            if rag_chat_instance is None:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "error": "RAG Chat not initialized. Please index a codebase first.",
                        "status": "error"
                    }, indent=2)
                )]
            
            question = arguments.get("question")
            k = arguments.get("k", 5)
            
            if not question:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "error": "question is required",
                        "status": "error"
                    }, indent=2)
                )]
            
            relevant_docs = rag_chat_instance.get_relevant_documents(question, k=k)
            
            documents = []
            for i, doc in enumerate(relevant_docs, 1):
                documents.append({
                    "rank": i,
                    "file_path": doc.metadata.get("file_path", "Unknown"),
                    "file_name": doc.metadata.get("file_name", "Unknown"),
                    "language": doc.metadata.get("language", "Unknown"),
                    "chunk_index": doc.metadata.get("chunk_index", 0),
                    "total_chunks": doc.metadata.get("total_chunks", 0),
                    "content_length": len(doc.page_content),
                    "content": doc.page_content
                })
            
            result = {
                "question": question,
                "k": k,
                "documents": documents,
                "status": "success"
            }
            
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "check_rag_status":
            rag_initialized = rag_chat_instance is not None
            chroma_connected = False
            
            if rag_initialized and rag_chat_instance.chroma_client:
                try:
                    rag_chat_instance.chroma_client.heartbeat()
                    chroma_connected = True
                except:
                    pass
            
            result = {
                "status": "healthy" if rag_initialized and chroma_connected else "degraded",
                "rag_initialized": rag_initialized,
                "chroma_connected": chroma_connected,
                "message": "RAG system is ready" if rag_initialized and chroma_connected else "RAG system not fully initialized"
            }
            
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        else:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "error": f"Unknown tool: {name}",
                    "status": "error"
                }, indent=2)
            )]
    
    except Exception as e:
        return [TextContent(
            type="text",
            text=json.dumps({
                "error": str(e),
                "status": "error"
            }, indent=2)
        )]


async def main():
    """Run the MCP server."""
    print("🚀 Starting DepWiki MCP Server...")
    
    # Try to initialize RAG chat on startup
    if initialize_rag_chat():
        print("✅ RAG Chat initialized successfully")
    else:
        print("⚠️  RAG Chat not initialized. Will be available after indexing.")
    
    async with stdio_server() as (read_stream, write_stream):
        print("📡 MCP Server running on stdio")
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
