import os
import sys
import json
import traceback
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv

# Import libraries
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
    Language
)
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
import chromadb


class CodeIndexer:
    """Class-based code indexer for ingesting codebase into ChromaDB."""

    def __init__(self):
        """Initialize the code indexer with configuration from environment variables."""
        # Load environment variables
        load_dotenv()

        # Configuration from environment
        self.chroma_host = os.getenv("CHROMA_HOST", "localhost")
        self.chroma_port = int(os.getenv("CHROMA_PORT", "8000"))
        self.collection_name = os.getenv("COLLECTION_NAME", "codebase-embeddings")
        self.google_api_key = os.getenv("GOOGLE_API_KEY")

        if not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY environment variable is required")

        # Language mapping for file extensions
        self.language_map = {
            '.py': Language.PYTHON,
            '.js': Language.JS,
            '.ts': Language.TS,
            '.java': Language.JAVA,
            '.cpp': Language.CPP,
            '.c': Language.C,
            '.go': Language.GO,
            '.rs': Language.RUST,
            '.rb': Language.RUBY,
            '.php': Language.PHP,
            '.scala': Language.SCALA,
            '.swift': Language.SWIFT,
            '.kt': Language.KOTLIN,
            '.md': Language.MARKDOWN,
            '.tex': Language.LATEX,
            '.html': Language.HTML,
            '.sol': Language.SOL,
            '.cs': Language.CSHARP,
        }

        # Extensions to process (including non-code files)
        self.code_extensions = set(self.language_map.keys())
        self.text_extensions = {'.txt', '.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf', '.xml'}
        self.all_extensions = self.code_extensions | self.text_extensions

        # Instance variables
        self.embeddings = None
        self.chroma_client = None
        self.vectorstore = None
        self.processed_files = 0
        self.skipped_files = 0
        self.all_documents = []

    def log(self, message: str, level: str = "INFO"):
        """Log a message with timestamp."""
        print(f"[{level}] {message}")

    def print_header(self):
        """Print the startup header."""
        print("=" * 60)
        print("Starting LangChain Codebase Ingestion")
        print("=" * 60)
        print(f"ChromaDB Host: {self.chroma_host}")
        print(f"ChromaDB Port: {self.chroma_port}")
        print(f"Collection: {self.collection_name}")
        print(f"API Key present: {bool(self.google_api_key)}")
        print("=" * 60)

    def initialize_embeddings(self):
        """Initialize Google Generative AI embeddings."""
        self.log("🔧 Initializing Gemini embeddings...")
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",
            google_api_key=self.google_api_key,
            task_type="retrieval_document"
        )
        self.log("✅ Embeddings initialized")

        # Test embedding
        self.log("🧪 Testing embeddings...")
        test_embed = self.embeddings.embed_query("test")
        self.log(f"✅ Embeddings working! Dimension: {len(test_embed)}")

    def connect_to_chromadb(self):
        """Connect to ChromaDB with fallback hosts."""
        self.log("🔌 Connecting to ChromaDB...")
        connection_attempts = [
            (self.chroma_host, self.chroma_port),
            ("localhost", self.chroma_port),
            ("127.0.0.1", self.chroma_port),
            ("host.docker.internal", self.chroma_port),
        ]

        for host, port in connection_attempts:
            try:
                self.log(f"  Trying {host}:{port}...")
                test_client = chromadb.HttpClient(host=host, port=port)
                test_client.heartbeat()
                self.chroma_client = test_client
                self.log(f"✅ Connected to ChromaDB at {host}:{port}")
                break
            except Exception as e:
                self.log(f"  ❌ Failed: {str(e)[:100]}")
                continue

        if self.chroma_client is None:
            raise Exception("Could not connect to ChromaDB")

    def manage_collection(self):
        """Delete existing collection if it exists."""
        self.log(f"🗑️  Managing collection '{self.collection_name}'...")
        try:
            self.chroma_client.delete_collection(name=self.collection_name)
            self.log("  Deleted existing collection")
        except:
            self.log("  No existing collection to delete")

    def scan_and_process_files(self, root_path: str = "."):
        """Scan for code files and process them."""
        self.log("📂 Scanning for code files...")
        self.all_documents = []
        self.processed_files = 0
        self.skipped_files = 0

        for root, dirs, files in os.walk(root_path):
            # Skip unwanted directories
            dirs[:] = [d for d in dirs if d not in [
                'node_modules', '.git', '__pycache__', '.venv',
                'dist', 'build', 'vendor', 'target', '.next',
                'coverage', '.pytest_cache', 'venv', 'env'
            ]]

            for file in files:
                ext = Path(file).suffix.lower()
                if ext not in self.all_extensions:
                    continue

                file_path = os.path.join(root, file)
                relative_path = os.path.relpath(file_path, root_path)

                try:
                    # Read file content
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()

                    # Skip empty files or very small files
                    if len(content.strip()) < 10:
                        self.skipped_files += 1
                        continue

                    # Skip very large files (> 1MB)
                    if len(content) > 1_000_000:
                        self.log(f"  ⚠️  Skipping large file: {relative_path}")
                        self.skipped_files += 1
                        continue

                    # Determine language and create splitter
                    if ext in self.language_map:
                        language = self.language_map[ext]
                        splitter = RecursiveCharacterTextSplitter.from_language(
                            language=language,
                            chunk_size=2000,
                            chunk_overlap=200
                        )
                        language_value = language.value
                    else:
                        # For non-code text files
                        splitter = RecursiveCharacterTextSplitter(
                            chunk_size=2000,
                            chunk_overlap=200
                        )
                        language_value = 'text'

                    # Split the content
                    chunks = splitter.split_text(content)

                    # Create documents with metadata
                    for i, chunk in enumerate(chunks):
                        doc = Document(
                            page_content=chunk,
                            metadata={
                                'file_path': relative_path,
                                'file_name': file,
                                'extension': ext,
                                'language': language_value,
                                'chunk_index': i,
                                'total_chunks': len(chunks),
                            }
                        )
                        self.all_documents.append(doc)

                    self.processed_files += 1
                    self.log(f"  ✅ {relative_path}: {len(chunks)} chunks")

                except Exception as e:
                    self.log(f"  ⚠️  Error processing {relative_path}: {str(e)[:100]}")
                    self.skipped_files += 1

        self.log(f"\n📊 Total documents to ingest: {len(self.all_documents)}")

    def ingest_documents(self, batch_size: int = 100):
        """Ingest documents into ChromaDB in batches."""
        if not self.all_documents:
            self.log("⚠️  No documents to ingest")
            return

        self.log("💾 Ingesting into ChromaDB...")

        for i in range(0, len(self.all_documents), batch_size):
            batch = self.all_documents[i:i+batch_size]
            self.log(f"  Processing batch {i//batch_size + 1}/{(len(self.all_documents)-1)//batch_size + 1}...")

            if i == 0:
                # Create new collection with first batch
                self.vectorstore = Chroma.from_documents(
                    documents=batch,
                    embedding=self.embeddings,
                    collection_name=self.collection_name,
                    client=self.chroma_client
                )
            else:
                # Add to existing collection
                self.vectorstore.add_documents(batch)

        self.log("✅ All documents ingested!")

    def save_stats(self, output_file: str = "ingestion_stats.json"):
        """Save ingestion statistics to a JSON file."""
        stats = {
            'processed_files': self.processed_files,
            'skipped_files': self.skipped_files,
            'total_chunks': len(self.all_documents),
            'status': 'success'
        }

        with open(output_file, 'w') as f:
            json.dump(stats, f)

    def print_completion_summary(self):
        """Print completion summary."""
        print("\n" + "=" * 60)
        print("🎉 Ingestion Complete!")
        print("=" * 60)
        print(f"📁 Files processed: {self.processed_files}")
        print(f"⏭️  Files skipped: {self.skipped_files}")
        print(f"📊 Total chunks: {len(self.all_documents)}")
        print("=" * 60)

    def run(self, root_path: str = "."):
        """Run the complete ingestion process."""
        try:
            self.print_header()
            self.initialize_embeddings()
            self.connect_to_chromadb()
            self.manage_collection()
            self.scan_and_process_files(root_path)
            self.ingest_documents()
            self.save_stats()
            self.print_completion_summary()
            return True
        except Exception as e:
            self.log(f"❌ Ingestion failed: {str(e)}", "ERROR")
            traceback.print_exc()
            return False


def main():
    """Main entry point."""
    indexer = CodeIndexer()
    success = indexer.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
