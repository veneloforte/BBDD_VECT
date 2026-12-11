from rank_bm25 import BM25Okapi


class LexicalBaseline:
    def __init__(self, documents):
        tokenized = [str(document).lower().split() for document in documents]
        self.bm25 = BM25Okapi(tokenized)
        self.document_ids = list(documents.keys())

    def search(self, query, top_k=10):
        scores = self.bm25.get_scores(str(query).lower().split())
        ranked = sorted(zip(self.document_ids, scores), key=lambda item: item[1], reverse=True)
        return [document_id for document_id, _ in ranked[:top_k]]
