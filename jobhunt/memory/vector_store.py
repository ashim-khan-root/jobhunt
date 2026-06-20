"""ChromaDB vector store for job embeddings and semantic matching."""

from pathlib import Path

try:
    import chromadb
    from chromadb.config import Settings
    HAS_CHROMA = True
except (ImportError, OSError, ValueError):
    HAS_CHROMA = False

BASE = Path(__file__).resolve().parent.parent
CHROMA_DIR = BASE.parent / "data" / ".chromadb"


class VectorStore:
    def __init__(self):
        self.client = None
        self.jobs_col = None
        self.profiles_col = None
        self._chroma_broken = False
        if HAS_CHROMA:
            try:
                CHROMA_DIR.mkdir(parents=True, exist_ok=True)
                self.client = chromadb.PersistentClient(
                    path=str(CHROMA_DIR),
                    settings=Settings(anonymized_telemetry=False)
                )
                self.jobs_col = self.client.get_or_create_collection(
                    name="jobs",
                    metadata={"hnsw:space": "cosine"}
                )
                self.profiles_col = self.client.get_or_create_collection(
                    name="profiles",
                    metadata={"hnsw:space": "cosine"}
                )
            except (Exception, ValueError, OSError):
                self.client = None
                self._chroma_broken = True

    def available(self) -> bool:
        return self.client is not None and not self._chroma_broken

    def add_job(self, job_id: str, text: str, metadata: dict = None):
        if not self.available():
            return
        try:
            meta = metadata or {}
            meta["job_id"] = job_id
            self.jobs_col.upsert(
                ids=[job_id],
                documents=[text],
                metadatas=[meta]
            )
        except (ValueError, Exception):
            self._chroma_broken = True

    def search_jobs(self, query: str, n_results: int = 10) -> list:
        if not self.available():
            return []
        try:
            results = self.jobs_col.query(
                query_texts=[query],
                n_results=n_results
            )
            out = []
            for i, doc in enumerate(results.get("documents", [[]])[0]):
                meta = results.get("metadatas", [[]])[0][i] if results.get("metadatas") else {}
                dist = results.get("distances", [[]])[0][i] if results.get("distances") else 0
                out.append({
                    "job_id": meta.get("job_id", ""),
                    "text": doc,
                    "score": 1 - dist,
                    "metadata": meta
                })
            return out
        except Exception:
            return []

    def add_profile(self, profile_id: str, text: str, metadata: dict = None):
        if not self.available():
            return
        try:
            meta = metadata or {}
            meta["profile_id"] = profile_id
            self.profiles_col.upsert(
                ids=[profile_id],
                documents=[text],
                metadatas=[meta]
            )
        except (ValueError, Exception):
            self._chroma_broken = True

    def count(self) -> int:
        if not self.available():
            return 0
        try:
            return self.jobs_col.count()
        except Exception:
            return 0
