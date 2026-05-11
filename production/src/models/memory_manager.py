"""
DeskToy Hub - Memory Manager
Handles semantic vector storage using ChromaDB with local sentence embeddings.
Stores conversation turns, tasks, and user preferences for long-term AI context.
"""
import os
import uuid
import time
import json

class MemoryManager:
    def __init__(self, persist_dir: str):
        self.persist_dir = persist_dir
        os.makedirs(persist_dir, exist_ok=True)
        self._client = None
        self._embedder = None
        self._initialized = False
        self._init_async()

    def _init_async(self):
        import threading
        threading.Thread(target=self._initialize, daemon=True).start()

    def _initialize(self):
        """Lazy-loads ChromaDB and the embedding model in the background."""
        try:
            import chromadb
            from chromadb.config import Settings

            self._client = chromadb.PersistentClient(
                path=self.persist_dir,
                settings=Settings(anonymized_telemetry=False)
            )
            # Three purpose-built collections
            self._conv_col  = self._client.get_or_create_collection("conversations")
            self._task_col  = self._client.get_or_create_collection("tasks")
            self._pref_col  = self._client.get_or_create_collection("preferences")

            from sentence_transformers import SentenceTransformer
            self._embedder = SentenceTransformer("all-MiniLM-L6-v2")

            self._initialized = True
            print("[MemoryManager] ✅ ChromaDB + Embedder ready.")
        except ImportError as e:
            print(f"[MemoryManager] ⚠️  Dependencies missing: {e}. "
                  "Run: pip install chromadb sentence-transformers")
        except Exception as e:
            print(f"[MemoryManager] ❌ Init error: {e}")

    def _embed(self, text: str):
        if not self._initialized:
            return None
        return self._embedder.encode(text).tolist()

    # ── Conversation Memory ────────────────────────────────────────────────────
    def add_conversation(self, sender: str, text: str, metadata: dict = None):
        if not self._initialized:
            return
        try:
            doc_id = str(uuid.uuid4())
            meta  = {"sender": sender, "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
            if metadata:
                meta.update(metadata)
            embedding = self._embed(f"{sender}: {text}")
            self._conv_col.add(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[f"{sender}: {text}"],
                metadatas=[meta]
            )
        except Exception as e:
            print(f"[MemoryManager] add_conversation error: {e}")

    def recall_relevant(self, query: str, n: int = 5) -> list[str]:
        """Returns the N most semantically relevant past conversation turns."""
        if not self._initialized:
            return []
        try:
            embedding = self._embed(query)
            results = self._conv_col.query(
                query_embeddings=[embedding],
                n_results=min(n, self._conv_col.count())
            )
            return results["documents"][0] if results["documents"] else []
        except Exception as e:
            print(f"[MemoryManager] recall error: {e}")
            return []

    # ── Task Memory ────────────────────────────────────────────────────────────
    def index_task(self, task: dict):
        """Indexes or updates a task in the vector store."""
        if not self._initialized:
            return
        try:
            task_id = str(task.get("id", uuid.uuid4()))
            text    = task.get("text", "")
            meta    = {
                "id":       task_id,
                "status":   task.get("status", "pending"),
                "priority": task.get("priority", "Medium"),
                "deadline": task.get("deadline", ""),
            }
            embedding = self._embed(text)
            # Upsert so re-indexing a task is safe
            existing = self._task_col.get(ids=[task_id])
            if existing["ids"]:
                self._task_col.update(ids=[task_id], embeddings=[embedding],
                                      documents=[text], metadatas=[meta])
            else:
                self._task_col.add(ids=[task_id], embeddings=[embedding],
                                   documents=[text], metadatas=[meta])
        except Exception as e:
            print(f"[MemoryManager] index_task error: {e}")

    def find_similar_tasks(self, query: str, n: int = 3) -> list[dict]:
        """Returns tasks semantically similar to the query text."""
        if not self._initialized:
            return []
        try:
            embedding = self._embed(query)
            results   = self._task_col.query(
                query_embeddings=[embedding],
                n_results=min(n, max(1, self._task_col.count()))
            )
            docs   = results.get("documents", [[]])[0]
            metas  = results.get("metadatas",  [[]])[0]
            return [{"text": d, **m} for d, m in zip(docs, metas)]
        except Exception as e:
            print(f"[MemoryManager] find_similar_tasks error: {e}")
            return []

    # ── User Preferences ──────────────────────────────────────────────────────
    def store_preference(self, fact: str):
        """Stores an extracted user preference fact."""
        if not self._initialized:
            return
        try:
            pref_id   = str(uuid.uuid4())
            embedding = self._embed(fact)
            self._pref_col.add(
                ids=[pref_id],
                embeddings=[embedding],
                documents=[fact],
                metadatas=[{"timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}]
            )
        except Exception as e:
            print(f"[MemoryManager] store_preference error: {e}")

    def recall_preferences(self, context: str, n: int = 3) -> list[str]:
        """Returns stored user preferences relevant to the given context."""
        if not self._initialized:
            return []
        try:
            embedding = self._embed(context)
            results   = self._pref_col.query(
                query_embeddings=[embedding],
                n_results=min(n, max(1, self._pref_col.count()))
            )
            return results["documents"][0] if results["documents"] else []
        except Exception as e:
            print(f"[MemoryManager] recall_preferences error: {e}")
            return []

    def get_stats(self) -> dict:
        if not self._initialized:
            return {"status": "initializing"}
        return {
            "status":        "ready",
            "conversations": self._conv_col.count(),
            "tasks":         self._task_col.count(),
            "preferences":   self._pref_col.count(),
        }
