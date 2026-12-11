"""Pipeline final reproducible de ingesta y evaluación."""

import json
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.config import load_config
from src.data_prep import build_product_text, prepare_catalog
from src.embedder import Embedder
from src.evaluation import compute_mrr_at_k, compute_ndcg_at_k, compute_recall_at_k
from src.search_service import SearchService
from src.vector_store import AurumVectorStore


DATA = ROOT / "data"
ARTIFACTS = ROOT / "artifacts"


def build_metrics(retrieved_by_query, judgments_by_query):
    rows = []
    for query_id, retrieved_ids in retrieved_by_query.items():
        judgments = judgments_by_query.get(query_id, {})
        rows.append({
            "query_id": str(query_id),
            "ndcg_at_10": compute_ndcg_at_k(retrieved_ids, judgments, 10),
            "recall_at_10": compute_recall_at_k(retrieved_ids, judgments, 10),
            "mrr_at_10": compute_mrr_at_k(retrieved_ids, judgments, 10),
        })
    if not rows:
        return {"ndcg_at_10": 0.0, "recall_at_10": 0.0, "mrr_at_10": 0.0}
    return {
        "ndcg_at_10": float(np.mean([row["ndcg_at_10"] for row in rows])),
        "recall_at_10": float(np.mean([row["recall_at_10"] for row in rows])),
        "mrr_at_10": float(np.mean([row["mrr_at_10"] for row in rows])),
        "queries": rows,
    }


def process_events(store, embedder, events):
    visibility = []
    for event in events.sort_values("sequence").to_dict("records"):
        product_id = str(event["product_id"])
        operation = str(event["operation"])

        if operation in {"INSERT", "CREATE", "UPDATE"}:
            item = {
                "product_id": product_id,
                "title": event.get("title", ""),
                "brand_raw": event.get("brand_raw", ""),
                "brand_norm": event.get("brand_norm", "sin_marca"),
                "category": event.get("category", ""),
            }
            text = build_product_text({
                "title": item["title"],
                "brand": item["brand_raw"],
                "category": item["category"],
                "description": event.get("description", ""),
            })
            vector = embedder.encode([text])[0]
            store.upsert_batch([item], [vector])
        elif operation == "DELETE":
            store.delete_product(product_id)
        else:
            raise ValueError(f"Operación no soportada: {operation}")

        payload = store.get_by_id(product_id)
        visible = payload is not None
        visibility.append({
            "sequence": int(event["sequence"]),
            "operation": operation,
            "product_id": product_id,
            "retrieved": visible,
        })
    return visibility


def main():
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    config = load_config()
    model_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedder = Embedder(model_name)

    catalog = pd.read_csv(DATA / "catalogo_productos.csv.gz")
    catalog = prepare_catalog(catalog.rename(columns={"brand_raw": "brand", "title": "title"}))
    catalog_records = catalog.to_dict("records")

    vectors = embedder.encode(catalog["product_text"].tolist())
    store = AurumVectorStore()
    store.recreate_collection(vector_size=len(vectors[0]), m=config["graph"]["m"], ef_construct=config["graph"]["ef_construct"])
    store.upsert_batch(catalog_records, vectors, batch_size=config["batch_size"])
    first = store.verify_ready()

    store.upsert_batch(catalog_records, vectors, batch_size=config["batch_size"])
    second = store.verify_ready()

    events = pd.read_csv(DATA / "eventos_catalogo.csv")
    visibility_first = process_events(store, embedder, events)
    final_count_first = store.verify_ready()
    visibility_second = process_events(store, embedder, events)
    final_count_second = store.verify_ready()

    service = SearchService(store, embedder)

    filtered = pd.read_csv(DATA / "consultas_filtradas.csv")
    filter_rows = []
    for row in filtered.to_dict("records"):
        results = service.search(str(row["query"]), top_k=10, brand=str(row["brand_norm"]))
        filter_rows.append({
            "query": row["query"],
            "brand_norm": row["brand_norm"],
            "rows": len(results),
            "foreign_brand_rows": sum(item["brand"].strip().lower() not in {str(row["brand_norm"]), ""} for item in results),
        })
    pd.DataFrame(filter_rows).to_csv(ARTIFACTS / "filtros_validacion.csv", index=False)

    development = pd.read_csv(DATA / "consultas_desarrollo.csv")
    judgments = {}
    for query_id, group in development.groupby("query_id"):
        judgments[str(query_id)] = dict(zip(group["product_id"].astype(str), group["esci_label"].astype(str)))

    retrieved_ann = {}
    retrieved_exact = {}
    for query_id, group in development.groupby("query_id"):
        query = str(group["query"].iloc[0])
        ann = service.search(query, top_k=10, exact=False, hnsw_ef=config["graph"]["hnsw_ef"])
        exact = service.search(query, top_k=10, exact=True)
        retrieved_ann[str(query_id)] = [item["product_id"] for item in ann]
        retrieved_exact[str(query_id)] = [item["product_id"] for item in exact]

    metrics = build_metrics(retrieved_ann, judgments)

    # Fidelidad de conjuntos en el top-10.
    fidelities = []
    for query_id in retrieved_ann:
        exact_ids = set(retrieved_exact[query_id])
        ann_ids = set(retrieved_ann[query_id])
        fidelities.append(len(exact_ids & ann_ids) / 10)

    # Detección de duplicados y barrido de umbral.
    altas = pd.read_csv(DATA / "altas_desarrollo.csv")
    duplicate_rows = []
    for row in altas.to_dict("records"):
        candidates = store.search(embedder.encode([row["candidate_text"]])[0], top_k=2)
        top1 = candidates[0] if candidates else {"product_id": "", "score": 0.0}
        top2 = candidates[1] if len(candidates) > 1 else {"score": 0.0}
        duplicate_rows.append({
            "alta_id": row["alta_id"],
            "expected_duplicate": int(row["duplicate_label"]),
            "id_top1": top1["product_id"],
            "score_top1": float(top1["score"]),
            "margin": float(top1["score"] - top2["score"]),
        })

    duplicate_df = pd.DataFrame(duplicate_rows)
    threshold_rows = []
    for threshold in np.arange(0.75, 0.951, 0.01):
        predicted = (duplicate_df["score_top1"] >= threshold).astype(int)
        actual = duplicate_df["expected_duplicate"]
        tp = int(((predicted == 1) & (actual == 1)).sum())
        fp = int(((predicted == 1) & (actual == 0)).sum())
        fn = int(((predicted == 0) & (actual == 1)).sum())
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        threshold_rows.append({"threshold": round(float(threshold), 2), "precision": precision, "recall": recall, "f1": f1})
    threshold_df = pd.DataFrame(threshold_rows)
    threshold_best = threshold_df.loc[threshold_df["f1"].idxmax()] if not threshold_df.empty else {"threshold": 0.85, "precision": 0.0, "recall": 0.0, "f1": 0.0}

    duplicate_df["decision"] = (duplicate_df["score_top1"] >= threshold_best["threshold"]).astype(int)
    duplicate_df.to_csv(ARTIFACTS / "resultados_duplicados.csv", index=False)
    threshold_df.to_csv(ARTIFACTS / "calibracion_duplicados.csv", index=False)

    search_rows = []
    for query_id, ids in retrieved_ann.items():
        for position, product_id in enumerate(ids, start=1):
            search_rows.append({"query_id": query_id, "position": position, "product_id": product_id})
    pd.DataFrame(search_rows).to_csv(ARTIFACTS / "resultados_busqueda.csv", index=False)

    for _ in range(5):
        service.search("prueba de calentamiento", top_k=10)
    timings = []
    for _ in range(100):
        started = time.perf_counter()
        service.search("medidor de latencia", top_k=10)
        timings.append((time.perf_counter() - started) * 1000)

    result = {
        "ingestion": {"first": first, "second": second},
        "events": {
            "first_pass_visibility": visibility_first,
            "second_pass_visibility": visibility_second,
            "count_first": final_count_first,
            "count_second": final_count_second,
        },
        "filters": filter_rows,
        "metrics": metrics,
        "ann_fidelity_top10_mean": float(np.mean(fidelities)),
        "latency_ms": {"p50": float(np.percentile(timings, 50)), "p95": float(np.percentile(timings, 95))},
        "hardware": {"platform": platform.platform(), "processor": platform.processor()},
        "duplicate_threshold": threshold_best.to_dict(),
    }
    (ARTIFACTS / "metricas_desarrollo.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.DataFrame([{
        "sequence": len(visibility_second),
        "count_first": final_count_first["points_count"],
        "count_second": final_count_second["points_count"],
    }]).to_csv(ARTIFACTS / "eventos_validacion.csv", index=False)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
