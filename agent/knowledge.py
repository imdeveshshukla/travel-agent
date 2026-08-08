"""
Knowledge Base — RAG system using ChromaDB.
Embedding provider adapts based on available API keys:
  1. Gemini embeddings (if GEMINI_API_KEY is set)
  2. OpenAI embeddings (if OPENAI_API_KEY is set)
  3. ChromaDB default  (fallback, uses local model)
"""

import os
from pathlib import Path
from typing import Optional

from agent.config import (
    KNOWLEDGE_DIR,
    CHROMA_DB_DIR,
    GEMINI_API_KEY,
    OPENAI_API_KEY,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    RAG_TOP_K,
)


# ── Embedding Functions ─────────────────────────────────────

class GeminiEmbeddingFunction:
    """Embeddings via Gemini's text-embedding API."""

    def __init__(self):
        from google import genai
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model = "models/text-embedding-004"

    def __call__(self, input: list[str]) -> list[list[float]]:
        all_embeddings = []
        batch_size = 20
        for i in range(0, len(input), batch_size):
            batch = input[i : i + batch_size]
            result = self.client.models.embed_content(
                model=self.model,
                contents=batch,
            )
            all_embeddings.extend([e.values for e in result.embeddings])
        return all_embeddings


class OpenAIEmbeddingFunction:
    """Embeddings via OpenAI's text-embedding API."""

    def __init__(self):
        from openai import OpenAI
        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.model = "text-embedding-3-small"

    def __call__(self, input: list[str]) -> list[list[float]]:
        response = self.client.embeddings.create(
            model=self.model,
            input=input,
        )
        return [item.embedding for item in response.data]


def _get_embedding_function():
    """
    Pick the best available embedding function.
    Prefers Gemini → OpenAI → ChromaDB default.
    """
    if GEMINI_API_KEY and not GEMINI_API_KEY.startswith("your-"):
        try:
            return GeminiEmbeddingFunction()
        except Exception:
            pass

    if OPENAI_API_KEY and not OPENAI_API_KEY.startswith("your-"):
        try:
            return OpenAIEmbeddingFunction()
        except Exception:
            pass

    # Fallback: ChromaDB will use its built-in default
    return None


# ── Knowledge Base ──────────────────────────────────────────

class KnowledgeBase:
    """
    RAG knowledge base for company policies.
    Loads documents → chunks → embeds → stores in ChromaDB.
    """

    def __init__(self):
        self.collection = None
        self._initialized = False
        self._initialize()

    def _initialize(self):
        """Load documents and build the vector store."""
        try:
            import chromadb

            # Create persistent ChromaDB client
            self.chroma_client = chromadb.PersistentClient(
                path=str(CHROMA_DB_DIR)
            )

            # Get embedding function
            embedding_fn = _get_embedding_function()

            # Get or create collection
            kwargs = {"name": "travel_knowledge"}
            if embedding_fn:
                kwargs["embedding_function"] = embedding_fn

            self.collection = self.chroma_client.get_or_create_collection(**kwargs)

            # Only index if the collection is empty
            if self.collection.count() == 0:
                self._index_documents()

            self._initialized = True

        except ImportError:
            print(
                "[Knowledge] ChromaDB not installed. "
                "Run: pip install chromadb"
            )
        except Exception as e:
            print(f"[Knowledge] Failed to initialize: {e}")

    def _index_documents(self):
        """Load and index all knowledge documents."""
        if not KNOWLEDGE_DIR.exists():
            print(f"[Knowledge] Directory not found: {KNOWLEDGE_DIR}")
            return

        documents = []
        metadatas = []
        ids = []

        doc_id = 0

        for filepath in KNOWLEDGE_DIR.glob("*.txt"):
            print(f"[Knowledge] Indexing: {filepath.name}")

            text = filepath.read_text(encoding="utf-8")
            chunks = self._chunk_text(text)

            for i, chunk in enumerate(chunks):
                documents.append(chunk)
                metadatas.append({
                    "source": filepath.name,
                    "chunk_index": i,
                })
                ids.append(f"doc_{doc_id}")
                doc_id += 1

        if documents:
            # Add in batches
            batch_size = 50
            for i in range(0, len(documents), batch_size):
                self.collection.add(
                    documents=documents[i : i + batch_size],
                    metadatas=metadatas[i : i + batch_size],
                    ids=ids[i : i + batch_size],
                )

            print(
                f"[Knowledge] Indexed {len(documents)} chunks "
                f"from {len(list(KNOWLEDGE_DIR.glob('*.txt')))} documents."
            )

    def _chunk_text(self, text: str) -> list[str]:
        """Split text into overlapping chunks."""
        chunks = []
        start = 0

        while start < len(text):
            end = start + CHUNK_SIZE

            # Try to break at a paragraph or sentence boundary
            if end < len(text):
                para_break = text.rfind("\n\n", start, end)
                if para_break > start + CHUNK_SIZE // 2:
                    end = para_break + 2
                else:
                    sentence_break = text.rfind(". ", start, end)
                    if sentence_break > start + CHUNK_SIZE // 2:
                        end = sentence_break + 2

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - CHUNK_OVERLAP

        return chunks

    def search(self, query: str, top_k: int | None = None) -> list[dict]:
        """
        Search the knowledge base for relevant documents.

        Args:
            query: The search query.
            top_k: Number of results to return.

        Returns:
            List of dicts with 'content', 'source', and 'relevance_score'.
        """
        if not self._initialized or self.collection is None:
            return [{"content": "Knowledge base is not available.", "source": "system"}]

        k = top_k or RAG_TOP_K

        results = self.collection.query(
            query_texts=[query],
            n_results=k,
        )

        output = []
        if results and results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 0

                output.append({
                    "content": doc,
                    "source": metadata.get("source", "unknown"),
                    "relevance_score": round(1 - distance, 3),
                })

        return output

    def reindex(self):
        """Force re-indexing of all documents."""
        if self.collection:
            self.chroma_client.delete_collection("travel_knowledge")
            embedding_fn = _get_embedding_function()
            kwargs = {"name": "travel_knowledge"}
            if embedding_fn:
                kwargs["embedding_function"] = embedding_fn
            self.collection = self.chroma_client.get_or_create_collection(**kwargs)
            self._index_documents()
