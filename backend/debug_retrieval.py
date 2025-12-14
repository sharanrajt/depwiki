#!/usr/bin/env python3
"""Debug script to check what documents are retrieved for a specific question."""

import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
import chromadb

def debug_retrieval(question: str, k: int = 5):
    """Debug what documents are retrieved for a question."""
    # Load environment variables
    load_dotenv()

    google_api_key = os.getenv("GOOGLE_API_KEY")
    if not google_api_key:
        raise ValueError("GOOGLE_API_KEY environment variable is required")

    # Initialize embeddings for queries (not documents)
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/text-embedding-004",
        google_api_key=google_api_key,
        task_type="retrieval_query"  # Use retrieval_query for searching
    )

    # Connect to ChromaDB
    chroma_client = chromadb.HttpClient(host="localhost", port=8000)

    # Load vector store
    vectorstore = Chroma(
        client=chroma_client,
        collection_name="codebase-embeddings",
        embedding_function=embeddings
    )

    # Get retriever
    retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k}
    )

    # Get relevant documents
    docs = retriever.invoke(question)

    print(f"Question: {question}")
    print(f"Retrieved {len(docs)} documents:")
    print("=" * 80)

    for i, doc in enumerate(docs, 1):
        print(f"\n--- Document {i} ---")
        print(f"File: {doc.metadata.get('file_path', 'Unknown')}")
        print(f"Chunk index: {doc.metadata.get('chunk_index', 'Unknown')}")
        print(f"Total chunks: {doc.metadata.get('total_chunks', 'Unknown')}")
        print(f"Language: {doc.metadata.get('language', 'Unknown')}")
        print(f"Content length: {len(doc.page_content)} characters")
        print(f"Content preview (first 500 chars):")
        print("-" * 40)
        print(doc.page_content[:500])
        if len(doc.page_content) > 500:
            print("...")
        print("-" * 80)

if __name__ == "__main__":
    # Test different questions to see retrieval quality
    questions = [
        "how to generate an adk-go application?",
        "how to create an adk-go application?",
        "how to use launcher in adk-go?",
        "how to run adk-go examples?",
        "adk-go launcher example"
    ]

    for question in questions:
        print(f"\n{'='*100}")
        debug_retrieval(question, k=5)
        print(f"{'='*100}\n")
