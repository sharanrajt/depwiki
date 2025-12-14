from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
import os
from contextlib import asynccontextmanager

from code_indexer import CodeIndexer
from rag_chat import CodeRAGChat

# Global instances
rag_chat_instance: Optional[CodeRAGChat] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize RAG chat on startup."""
    global rag_chat_instance
    
    print("🚀 Starting FastAPI application...")
    
    # Initialize RAG chat
    try:
        rag_chat_instance = CodeRAGChat()
        rag_chat_instance.initialize_components()
        print("✅ RAG Chat initialized successfully")
    except Exception as e:
        print(f"⚠️  Warning: Could not initialize RAG Chat: {str(e)}")
        print("   RAG endpoints will not be available until indexing is complete")
    
    yield
    
    print("👋 Shutting down FastAPI application...")


# Create FastAPI app
app = FastAPI(
    title="DepWiki API",
    description="API for code indexing and RAG-based codebase chat",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Pydantic Models
# ============================================================================

class IndexRequest(BaseModel):
    """Request model for indexing a codebase."""
    directory_path: str = Field(..., description="Absolute path to the directory to index")
    
    class Config:
        json_schema_extra = {
            "example": {
                "directory_path": "/Users/sharanraj/Projects/adk-go"
            }
        }


class IndexResponse(BaseModel):
    """Response model for indexing operation."""
    status: str
    message: str
    processed_files: Optional[int] = None
    skipped_files: Optional[int] = None
    total_chunks: Optional[int] = None


class ChatRequest(BaseModel):
    """Request model for RAG chat."""
    question: str = Field(..., description="Question to ask about the codebase")
    show_context: bool = Field(False, description="Whether to include retrieved context in response")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "How do I create an adk-go application?",
                "show_context": False
            }
        }


class ChatResponse(BaseModel):
    """Response model for RAG chat."""
    question: str
    answer: str
    context: Optional[List[Dict]] = None


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    rag_initialized: bool
    chroma_connected: bool


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint."""
    return {
        "message": "DepWiki API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    global rag_chat_instance
    
    rag_initialized = rag_chat_instance is not None
    chroma_connected = False
    
    if rag_initialized and rag_chat_instance.chroma_client:
        try:
            rag_chat_instance.chroma_client.heartbeat()
            chroma_connected = True
        except:
            pass
    
    return HealthResponse(
        status="healthy" if rag_initialized and chroma_connected else "degraded",
        rag_initialized=rag_initialized,
        chroma_connected=chroma_connected
    )


@app.post("/index", response_model=IndexResponse)
async def index_codebase(request: IndexRequest, background_tasks: BackgroundTasks):
    """
    Index a codebase directory into ChromaDB.
    
    This endpoint will:
    1. Validate the directory path
    2. Initialize the code indexer
    3. Process all code files in the directory
    4. Create embeddings and store in ChromaDB
    5. Reinitialize the RAG chat with the new index
    """
    # Validate directory exists
    if not os.path.exists(request.directory_path):
        raise HTTPException(
            status_code=400,
            detail=f"Directory not found: {request.directory_path}"
        )
    
    if not os.path.isdir(request.directory_path):
        raise HTTPException(
            status_code=400,
            detail=f"Path is not a directory: {request.directory_path}"
        )
    
    try:
        # Initialize and run the code indexer
        indexer = CodeIndexer()
        success = indexer.run(request.directory_path)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Indexing failed. Check server logs for details."
            )
        
        # Reinitialize RAG chat in background
        def reinit_rag():
            global rag_chat_instance
            try:
                rag_chat_instance = CodeRAGChat()
                rag_chat_instance.initialize_components()
                print("✅ RAG Chat reinitialized after indexing")
            except Exception as e:
                print(f"⚠️  Failed to reinitialize RAG Chat: {str(e)}")
        
        background_tasks.add_task(reinit_rag)
        
        return IndexResponse(
            status="success",
            message=f"Successfully indexed codebase at {request.directory_path}",
            processed_files=indexer.processed_files,
            skipped_files=indexer.skipped_files,
            total_chunks=len(indexer.all_documents)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Indexing error: {str(e)}"
        )


@app.post("/chat", response_model=ChatResponse)
async def chat_with_codebase(request: ChatRequest):
    """
    Ask questions about the indexed codebase using RAG.
    
    This endpoint will:
    1. Retrieve relevant code chunks from ChromaDB
    2. Use LLM to generate an answer based on the context
    3. Return the answer and optionally the retrieved context
    """
    global rag_chat_instance
    
    if rag_chat_instance is None:
        raise HTTPException(
            status_code=503,
            detail="RAG Chat not initialized. Please index a codebase first using /index endpoint."
        )
    
    try:
        # Get the answer
        answer = rag_chat_instance.chat(request.question, show_context=False)
        
        # Prepare response
        response_data = {
            "question": request.question,
            "answer": answer
        }
        
        # Optionally include context
        if request.show_context:
            try:
                relevant_docs = rag_chat_instance.get_relevant_documents(request.question, k=5)
                context = []
                for doc in relevant_docs:
                    context.append({
                        "file_path": doc.metadata.get("file_path", "Unknown"),
                        "file_name": doc.metadata.get("file_name", "Unknown"),
                        "language": doc.metadata.get("language", "Unknown"),
                        "chunk_index": doc.metadata.get("chunk_index", 0),
                        "content_preview": doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content
                    })
                response_data["context"] = context
            except Exception as e:
                print(f"Warning: Could not retrieve context: {str(e)}")
        
        return ChatResponse(**response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Chat error: {str(e)}"
        )


@app.get("/documents/{question}", response_model=List[Dict])
async def get_relevant_documents(question: str, k: int = 5):
    """
    Get relevant documents for a question without generating an answer.
    Useful for debugging and understanding what context is being retrieved.
    """
    global rag_chat_instance
    
    if rag_chat_instance is None:
        raise HTTPException(
            status_code=503,
            detail="RAG Chat not initialized. Please index a codebase first."
        )
    
    try:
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
        
        return documents
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving documents: {str(e)}"
        )


# ============================================================================
# Run the application
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", "8001"))
    host = os.getenv("HOST", "0.0.0.0")
    
    print(f"🚀 Starting DepWiki API on {host}:{port}")
    print(f"📚 API Documentation: http://{host}:{port}/docs")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
