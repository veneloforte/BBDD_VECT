from typing import Any, Dict, List, Optional

from qdrant_client import QdrantClient, models


class AurumVectorStore:
    def __init__(self, url="http://localhost:6333", collection_name="aurum_catalogo"):
        self.client = QdrantClient(url=url, timeout=30.0)
        self.collection_name = collection_name

    def recreate_collection(self, vector_size: int, m=16, ef_construct=100) -> None:
        if self.client.collection_exists(self.collection_name):
            self.client.delete_collection(self.collection_name)
        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
            hnsw_config=models.HnswConfigDiff(m=m, ef_construct=ef_construct),
        )
        self.client.create_payload_index(
            collection_name=self.collection_name,
            field_name="brand_norm",
            field_schema=models.PayloadSchemaType.KEYWORD,
        )

    def upsert_batch(self, items: List[Dict[str, Any]], vectors: List[List[float]], batch_size=256) -> None:
        for start in range(0, len(items), batch_size):
            batch_items = items[start:start + batch_size]
            batch_vectors = vectors[start:start + batch_size]
            points = [
                models.PointStruct(
                    id=str(item["product_id"]),
                    vector=vector,
                    payload={
                        "product_id": str(item["product_id"]),
                        "title": item.get("title", ""),
                        "brand_raw": item.get("brand_raw", ""),
                        "brand_norm": item.get("brand_norm", "sin_marca"),
                        "category": item.get("category", ""),
                    },
                )
                for item, vector in zip(batch_items, batch_vectors)
            ]
            self.client.upsert(collection_name=self.collection_name, points=points, wait=True)

    def verify_ready(self) -> Dict[str, Any]:
        info = self.client.get_collection(self.collection_name)
        count = self.client.count(self.collection_name, exact=True).count
        return {"status": str(info.status), "points_count": count, "indexed_vectors_count": info.indexed_vectors_count}

    def search(self, query_vector, top_k=10, brand=None, exact=False, hnsw_ef=64):
        if not self.client.collection_exists(self.collection_name):
            raise RuntimeError(f"La colección '{self.collection_name}' no existe")
        if self.client.count(self.collection_name, exact=True).count == 0:
            return []

        query_filter = None
        if brand:
            query_filter = models.Filter(must=[
                models.FieldCondition(key="brand_norm", match=models.MatchValue(value=brand.strip().lower()))
            ])

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=query_filter,
            limit=top_k,
            with_payload=True,
            search_params=models.SearchParams(exact=exact, hnsw_ef=hnsw_ef),
        )
        results = []
        for rank, point in enumerate(response.points, start=1):
            payload = point.payload or {}
            results.append({
                "position": rank,
                "product_id": payload.get("product_id", str(point.id)),
                "title": payload.get("title", ""),
                "brand": payload.get("brand_raw", ""),
                "score": round(float(point.score), 6),
            })
        return results

    def delete_product(self, product_id: str) -> None:
        self.client.delete(collection_name=self.collection_name, points_selector=models.PointIdsList(points=[str(product_id)]), wait=True)

    def get_by_id(self, product_id: str) -> Optional[Dict[str, Any]]:
        points = self.client.retrieve(collection_name=self.collection_name, ids=[str(product_id)], with_payload=True)
        return points[0].payload if points else None
