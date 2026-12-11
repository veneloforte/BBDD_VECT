"""Comparación reproducible: BM25, texto, modelo ligero y modelo E5."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from src.baseline import LexicalBaseline
from src.embedder import Embedder
from src.evaluation import compute_mrr_at_k, compute_ndcg_at_k, compute_recall_at_k


DATA = ROOT / "data"
ARTIFACTS = ROOT / "artifacts"


def evaluate(rankings, development):
    ndcg = []
    recall = []
    mrr = []
    for query_id, retrieved in rankings.items():
        group = development[development["query_id"].astype(str).eq(str(query_id))]
        judgments = dict(zip(group["product_id"].astype(str), group["esci_label"].astype(str)))
        ndcg.append(compute_ndcg_at_k(retrieved, judgments, 10))
        recall.append(compute_recall_at_k(retrieved, judgments, 10))
        mrr.append(compute_mrr_at_k(retrieved, judgments, 10))
    return {
        "ndcg_at_10": sum(ndcg) / len(ndcg) if ndcg else 0.0,
        "recall_at_10": sum(recall) / len(recall) if recall else 0.0,
        "mrr_at_10": sum(mrr) / len(mrr) if mrr else 0.0,
    }


def cosine_rank(query_vector, document_vectors, ids, top_k=10):
    import numpy as np
    query = np.asarray(query_vector, dtype="float32")
    documents = np.asarray(document_vectors, dtype="float32")
    scores = documents @ query
    indices = scores.argsort()[::-1][:top_k]
    return [ids[index] for index in indices]


def main():
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    catalog = pd.read_csv(DATA / "catalogo_muestra.csv")
    development = pd.read_csv(DATA / "consultas_desarrollo.csv")

    catalog_text = dict(zip(catalog["product_id"].astype(str), catalog["title"].fillna("").astype(str)))
    lexical = LexicalBaseline(catalog_text)
    rankings = {}
    for query_id, group in development.groupby("query_id"):
        rankings[str(query_id)] = lexical.search(str(group["query"].iloc[0]), 10)
    baseline = evaluate(rankings, development)

    catalog_ids = catalog["product_id"].astype(str).tolist()
    queries = {}
    for query_id, group in development.groupby("query_id"):
        queries[str(query_id)] = str(group["query"].iloc[0])

    mini = Embedder("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

    title_text = catalog["title"].fillna("").astype(str).tolist()
    title_vectors = mini.encode(title_text)
    title_rankings = {
        query_id: cosine_rank(vector, title_vectors, catalog_ids, 10)
        for query_id, vector in zip(queries, mini.encode_queries(list(queries.values())))
    }

    enriched_text = []
    for row in catalog.to_dict("records"):
        parts = [f"Producto: {row['title']}"]
        if pd.notna(row["brand_raw"]) and str(row["brand_raw"]).strip():
            parts.append(f"Marca: {row['brand_raw']}")
        if pd.notna(row["category"]) and str(row["category"]).strip():
            parts.append(f"Categoría: {row['category']}")
        if pd.notna(row["description"]) and str(row["description"]).strip():
            parts.append(f"Descripción: {str(row['description'])[:500]}")
        enriched_text.append(" | ".join(parts))
    enriched_vectors = mini.encode(enriched_text)
    enriched_rankings = {
        query_id: cosine_rank(vector, enriched_vectors, catalog_ids, 10)
        for query_id, vector in zip(queries, mini.encode_queries(list(queries.values())))
    }

    e5 = Embedder("intfloat/multilingual-e5-base", prefixes=True)
    e5_vectors = e5.encode(enriched_text)
    e5_rankings = {
        query_id: cosine_rank(vector, e5_vectors, catalog_ids, 10)
        for query_id, vector in zip(queries, e5.encode_queries(list(queries.values())))
    }

    result = {
        "baseline_bm25": baseline,
        "mini_title_only": evaluate(title_rankings, development),
        "mini_enriched": evaluate(enriched_rankings, development),
        "e5_prefixed_enriched": evaluate(e5_rankings, development),
    }
    (ARTIFACTS / "experimentos.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
