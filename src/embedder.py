from typing import Iterable, List

from sentence_transformers import SentenceTransformer


class Embedder:
    def __init__(self, model_name: str, prefixes: bool = False):
        self.model = SentenceTransformer(model_name)
        self.prefixes = prefixes

    def encode(self, texts: Iterable[str]) -> List[List[float]]:
        values = list(texts)
        if self.prefixes:
            values = [f"passage: {text}" for text in values]
        vectors = self.model.encode(values, normalize_embeddings=True)
        return vectors.tolist()

    def encode_queries(self, texts: Iterable[str]) -> List[List[float]]:
        values = list(texts)
        if self.prefixes:
            values = [f"query: {text}" for text in values]
        vectors = self.model.encode(values, normalize_embeddings=True)
        return vectors.tolist()
