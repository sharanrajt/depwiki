import os
import sys
from typing import List, Optional
from dotenv import load_dotenv

# Import libraries
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
import chromadb


class CodeRAGChat:
    """RAG Chat application for querying indexed codebase."""

    def __init__(self):
        """Initialize the RAG chat application."""
        # Load environment variables
        load_dotenv()

        # Configuration from environment
        self.chroma_host = os.getenv("CHROMA_HOST", "localhost")
        self.chroma_port = int(os.getenv("CHROMA_PORT", "8000"))
        self.collection_name = os.getenv("COLLECTION_NAME", "codebase-embeddings")
        self.google_api_key = os.getenv("GOOGLE_API_KEY")

        if not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY environment variable is required")

        # Initialize components
        self.embeddings = None
        self.query_embeddings = None
        self.chroma_client = None
        self.vectorstore = None
        self.llm = None
        self.rag_chain = None

    def initialize_components(self):
        """Initialize all RAG components."""
        print("🔧 Initializing RAG Chat components...")

        # Initialize embeddings for documents (used by vectorstore)
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",
            google_api_key=self.google_api_key,
            task_type="retrieval_document"
        )
        
        # Initialize separate embeddings for queries (better retrieval)
        self.query_embeddings = GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",
            google_api_key=self.google_api_key,
            task_type="retrieval_query"
        )

        # Initialize LLM
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            google_api_key=self.google_api_key,
            temperature=0.5
        )

        # Connect to ChromaDB
        self.connect_to_chromadb()

        # Create RAG chain
        self.create_rag_chain()

        print("✅ RAG Chat initialized successfully!")

    def connect_to_chromadb(self):
        """Connect to ChromaDB and load the vector store."""
        print("🔌 Connecting to ChromaDB...")

        connection_attempts = [
            (self.chroma_host, self.chroma_port),
            ("localhost", self.chroma_port),
            ("127.0.0.1", self.chroma_port),
            ("host.docker.internal", self.chroma_port),
        ]

        for host, port in connection_attempts:
            try:
                print(f"  Trying {host}:{port}...")
                test_client = chromadb.HttpClient(host=host, port=port)
                test_client.heartbeat()
                self.chroma_client = test_client
                print(f"✅ Connected to ChromaDB at {host}:{port}")
                break
            except Exception as e:
                print(f"  ❌ Failed: {str(e)[:100]}")
                continue

        if self.chroma_client is None:
            raise Exception("Could not connect to ChromaDB")

        # Load the vector store
        try:
            self.vectorstore = Chroma(
                client=self.chroma_client,
                collection_name=self.collection_name,
                embedding_function=self.embeddings
            )
            print(f"✅ Loaded vector store with collection '{self.collection_name}'")
        except Exception as e:
            raise Exception(f"Could not load vector store: {str(e)}")

    def create_rag_chain(self):
        """Create the RAG chain for question answering."""
        # Define the system prompt
        system_prompt = """
        You are a senior software engineer and technical architect with deep knowledge of large codebases.
        You answer user questions strictly using the provided codebase context retrieved via RAG.

        Guidelines:
        - Prioritize correctness, clarity, and actionable guidance.
        - Reference relevant files, modules, functions, classes, or configurations when applicable.
        - If the retrieved context is insufficient or missing, clearly state that and avoid guessing.
        - Explain behavior, logic flow, and design decisions in simple, precise language.
        - When suggesting changes, provide safe, minimal, and idiomatic code examples.
        - Highlight potential side effects, edge cases, and best practices.
        - Assume the user is a developer working on this project and respond accordingly.

        Do NOT:
        - Hallucinate APIs, files, or functionality not present in the codebase.
        - Provide generic explanations unrelated to the project.
        - Answer questions outside the scope of the retrieved context.

        Context from codebase:
        {context}

        Question: {question}
        """

        # Create the prompt template
        prompt = ChatPromptTemplate.from_template(system_prompt)

        # Create a custom retriever function that uses query embeddings
        def retrieve_with_query_embeddings(question: str):
            """Retrieve documents using query-specific embeddings."""
            # Create a temporary vectorstore with query embeddings for retrieval
            query_vectorstore = Chroma(
                client=self.chroma_client,
                collection_name=self.collection_name,
                embedding_function=self.query_embeddings
            )
            retriever = query_vectorstore.as_retriever(
                search_type="similarity",
                search_kwargs={"k": 10}
            )
            return retriever.invoke(question)

        # Create the RAG chain with custom retriever
        self.rag_chain = (
            {"context": retrieve_with_query_embeddings, "question": RunnablePassthrough()}
            | prompt
            | self.llm
            | StrOutputParser()
        )

    def chat(self, question: str, show_context: bool = False) -> str:
        """Process a user question and return the RAG response."""
        if not self.rag_chain:
            raise Exception("RAG chain not initialized. Call initialize_components() first.")

        print(f"\n🤔 Question: {question}")
        print("🔍 Retrieving relevant code context...")

        try:
            # Get relevant documents for debugging
            relevant_docs = self.get_relevant_documents(question, k=5)

            if show_context:
                print(f"\n📄 Retrieved {len(relevant_docs)} documents:")
                for i, doc in enumerate(relevant_docs, 1):
                    print(f"\n--- Document {i} ---")
                    print(f"File: {doc.metadata.get('file_path', 'Unknown')}")
                    print(f"Content preview: {doc.page_content[:200]}...")
                print("\n" + "="*60)

            response = self.rag_chain.invoke(question)
            return response
        except Exception as e:
            return f"Error processing question: {str(e)}"

    def get_relevant_documents(self, question: str, k: int = 5) -> List[Document]:
        """Get relevant documents for a question (for debugging/inspection)."""
        if not self.vectorstore:
            raise Exception("Vector store not initialized.")

        # Use query embeddings for better retrieval
        query_vectorstore = Chroma(
            client=self.chroma_client,
            collection_name=self.collection_name,
            embedding_function=self.query_embeddings
        )
        
        retriever = query_vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": k}
        )

        return retriever.invoke(question)


def main():
    """Main CLI interface for the RAG chat application."""
    print("=" * 60)
    print("🤖 Codebase RAG Chat")
    print("=" * 60)
    print("Ask questions about the indexed codebase.")
    print("Type 'quit' or 'exit' to end the session.")
    print("=" * 60)

    # Initialize the RAG chat
    try:
        rag_chat = CodeRAGChat()
        rag_chat.initialize_components()
    except Exception as e:
        print(f"❌ Failed to initialize RAG Chat: {str(e)}")
        sys.exit(1)

    # Main chat loop
    while True:
        try:
            # Get user input
            user_input = input("\n💬 Your question: ").strip()

            if user_input.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break

            if not user_input:
                continue

            # Get response
            response = rag_chat.chat(user_input)

            # Display response
            print(f"\n🤖 Answer:\n{response}")
            print("-" * 60)

        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {str(e)}")


if __name__ == "__main__":
    main()
