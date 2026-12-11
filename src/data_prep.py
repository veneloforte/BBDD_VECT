import math
import pandas as pd


def normalize_brand(value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "sin_marca"
    text = str(value).strip().lower()
    return text or "sin_marca"


def build_product_text(row: dict) -> str:
    parts = [f"Producto: {row.get('title', '')}".strip()] if row.get("title") else []
    if row.get("brand"):
        parts.append(f"Marca: {row['brand']}")
    if row.get("category"):
        parts.append(f"Categoría: {row['category']}")
    if row.get("description"):
        parts.append(f"Descripción: {str(row['description'])[:500]}")
    return " | ".join(parts)


def prepare_catalog(frame: pd.DataFrame) -> pd.DataFrame:
    prepared = frame.copy()
    prepared["brand_raw"] = prepared["brand"].where(prepared["brand"].notna(), "") if "brand" in prepared else ""
    prepared["brand_norm"] = prepared["brand_raw"].map(normalize_brand)
    prepared["product_text"] = prepared.apply(build_product_text, axis=1)
    return prepared
