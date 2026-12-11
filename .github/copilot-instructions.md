# Aurum Market — instrucciones del proyecto

- Python 3.11+, Windows local, Docker y Qdrant.
- Mantener una separación clara entre preparación de datos, embeddings, búsqueda, evaluación y persistencia vectorial.
- No usar LLMs, RAG, reordenamiento generativo ni etiquetado automático.
- La marca normalizada se almacena como `brand_norm`; el texto original visible se conserva como `brand_raw`.
- Los identificadores de producto son UUID strings y deben usarse como IDs de puntos Qdrant.
- Toda búsqueda semántica usa filtros Qdrant nativos, nunca filtrado posterior en Python.
- Mantener métricas reproducibles: nDCG@10 con escalas ESCI, Recall@10 y MRR@10 con relevancia `E/S`.
- Las mutaciones deben esperar a la escritura (`wait=True`) y quedar verificadas mediante retrieve y búsqueda.
- Los datos originales y `qdrant_storage/` no deben versionarse.
