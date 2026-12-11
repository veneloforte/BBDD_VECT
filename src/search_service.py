from src.vector_store import AurumVectorStore


class SearchService:
    def __init__(self, vector_store: AurumVectorStore, embedder):
        self.store = vector_store
        self.embedder = embedder

    def search(self, query: str, top_k=10, brand=None, exact=False, hnsw_ef=64):
        vector = self.embedder.encode_queries([query])[0]
        return self.store.search(vector, top_k=top_k, brand=brand, exact=exact, hnsw_ef=hnsw_ef)

    def find_duplicate(self, product_text: str, threshold: float):
        vector = self.embedder.encode([product_text])[0]
        candidates = self.store.search(vector, top_k=2)
        if not candidates:
            return {"is_duplicate": False, "candidate": None, "score": None, "margin": None}
        top1 = candidates[0]
        top2 = candidates[1] if len(candidates) > 1 else None
        margin = top1["score"] - (top2["score"] if top2 else 0.0)
        return {
            "is_duplicate": top1["score"] >= threshold,
            "candidate": top1["product_id"] if top1["score"] >= threshold else None,
            "score": top1["score"],
            "margin": margin,
        }
