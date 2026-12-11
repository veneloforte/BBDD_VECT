from pathlib import Path
import uuid
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
NAMESPACE = uuid.UUID("4d0e5f80-3a5a-4a2e-9a5e-8a3f4a9b8c2d")


def product_uuid(product_id: str) -> str:
    return str(uuid.uuid5(NAMESPACE, str(product_id)))


def load_catalog(priority_product_ids=None) -> pd.DataFrame:
    products = pd.read_parquet(DATA / "shopping_queries_dataset_products.parquet")
    catalog = products.loc[products["product_locale"].eq("es")].drop_duplicates("product_id").copy()
    if priority_product_ids:
        priority = list(dict.fromkeys(priority_product_ids))
        priority_rows = catalog[catalog["product_id"].isin(priority)].copy()
        remaining = catalog[~catalog["product_id"].isin(priority)].copy()
        catalog = pd.concat([priority_rows, remaining], ignore_index=True)
    catalog = catalog.head(15_000).copy()
    catalog["product_id"] = catalog["original_product_id"] = catalog["product_id"]
    catalog["uuid"] = catalog["original_product_id"].map(product_uuid)
    catalog["title"] = catalog["product_title"]
    catalog["brand_raw"] = catalog["product_brand"]
    catalog["brand_norm"] = catalog["brand_raw"].fillna("").map(
        lambda value: str(value).strip().lower() if str(value).strip() else "sin_marca"
    )
    catalog["category"] = catalog["product_bullet_point"].fillna("").astype(str).str.split("\n").str[0].str[:200]
    catalog["description"] = catalog["product_description"]
    catalog["color"] = catalog["product_color"]
    catalog["product_locale"] = "es"
    return catalog[["uuid", "original_product_id", "title", "brand_raw", "brand_norm", "category", "description", "color", "product_locale"]].rename(columns={"uuid": "product_id"})


def main() -> None:
    examples = pd.read_parquet(DATA / "shopping_queries_dataset_examples.parquet")
    spanish = examples.loc[examples["product_locale"].eq("es") & examples["large_version"].eq(1)].copy()

    selected = []
    for query_id, group in spanish.groupby("query_id", sort=False):
        if len(group) >= 10:
            selected.append(query_id)
        if len(selected) == 8:
            break
    development = spanish.loc[spanish["query_id"].isin(selected)].copy()

    unused = spanish.loc[~spanish["query_id"].isin(selected)].copy()
    evaluation_query_ids = unused.loc[unused["split"].eq("test"), "query_id"].drop_duplicates().head(12).tolist()
    priority_product_ids = list(dict.fromkeys(
        development["product_id"].tolist() + unused.loc[unused["query_id"].isin(evaluation_query_ids), "product_id"].tolist()
    ))

    catalog = load_catalog(priority_product_ids)
    catalog.to_csv(DATA / "catalogo_productos.csv.gz", index=False, compression="gzip")
    catalog.head(1_500).to_csv(DATA / "catalogo_muestra.csv", index=False)

    development["product_id_original"] = development["product_id"]
    development["product_id"] = development["product_id_original"].map(product_uuid)
    development.to_csv(DATA / "consultas_desarrollo.csv", index=False)

    unused = spanish.loc[~spanish["query_id"].isin(selected)].copy()
    evaluation_query_ids = unused.loc[unused["split"].eq("test"), "query_id"].drop_duplicates().head(12).tolist()
    evaluation = unused.loc[unused["query_id"].isin(evaluation_query_ids)].copy()
    evaluation["product_id_original"] = evaluation["product_id"]
    evaluation["product_id"] = evaluation["product_id_original"].map(product_uuid)
    evaluation = evaluation.drop(columns=["esci_label"])
    evaluation.to_csv(DATA / "consultas_evaluacion.csv", index=False)

    brand_rows = catalog.loc[catalog["brand_norm"].ne("sin_marca")].drop_duplicates("brand_norm")
    filtered = []
    for _, row in brand_rows.head(4).iterrows():
        query = development.loc[development["esci_label"].isin(["E", "S"]), "query"]
        if not query.empty:
            filtered.append({"brand_norm": row["brand_norm"], "brand": row["brand_raw"], "query": query.iloc[len(filtered) % len(query)]})
    pd.DataFrame(filtered).to_csv(DATA / "consultas_filtradas.csv", index=False)

    positive_catalog = catalog.head(7).copy()
    negative_catalog = catalog.iloc[1000:1007].copy()
    alta_rows = []
    for index, row in enumerate(pd.concat([positive_catalog, negative_catalog]).itertuples(), start=1):
        parts = [f"Producto: {row.title}"]
        if pd.notna(row.brand_raw) and str(row.brand_raw).strip():
            parts.append(f"Marca: {row.brand_raw}")
        if pd.notna(row.category) and str(row.category).strip():
            parts.append(f"Categoría: {row.category}")
        if pd.notna(row.description) and str(row.description).strip():
            parts.append(f"Descripción: {str(row.description)[:500]}")
        alta_rows.append({
            "alta_id": f"ALT-D-{index:03d}",
            "candidate_id": row.product_id,
            "candidate_text": " | ".join(parts),
            "duplicate_label": 1 if index <= 7 else 0,
        })
    alt_development = pd.DataFrame(alta_rows)
    alt_development.to_csv(DATA / "altas_desarrollo.csv", index=False)

    alt_evaluation = alt_development[["alta_id", "candidate_text"]].copy()
    alt_evaluation["alta_id"] = alt_evaluation["alta_id"].str.replace("ALT-D", "ALT-E", regex=False)
    alt_evaluation.to_csv(DATA / "altas_evaluacion.csv", index=False)

    event_catalog = catalog.head(24).copy()
    operations = ["INSERT"] * 8 + ["UPDATE"] * 8 + ["DELETE"] * 8
    events = event_catalog[["product_id", "title", "brand_raw", "brand_norm", "category", "description"]].copy()
    events["sequence"] = range(1, 25)
    events["operation"] = operations
    events["action"] = events["operation"]
    events.to_csv(DATA / "eventos_catalogo.csv", index=False)

    manifest = pd.DataFrame([
        {"file": "shopping_queries_dataset_products.parquet", "role": "source_catalog"},
        {"file": "shopping_queries_dataset_examples.parquet", "role": "source_judgments"},
        {"file": "catalogo_productos.csv.gz", "role": "derived_catalog"},
        {"file": "catalogo_muestra.csv", "role": "derived_sample"},
        {"file": "consultas_desarrollo.csv", "role": "derived_development"},
        {"file": "consultas_evaluacion.csv", "role": "blind_evaluation"},
        {"file": "consultas_filtradas.csv", "role": "brand_filter_queries"},
        {"file": "altas_desarrollo.csv", "role": "derived_duplicate_labels"},
        {"file": "altas_evaluacion.csv", "role": "blind_duplicate_evaluation"},
        {"file": "eventos_catalogo.csv", "role": "derived_mutation_events"},
    ])
    manifest.to_csv(DATA / "MANIFEST.csv", index=False)


if __name__ == "__main__":
    main()
