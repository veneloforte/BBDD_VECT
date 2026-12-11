# Aurum Market — Resumen ejecutivo de resultados

## Objetivo
Aurum Market implementa búsqueda semántica, control de duplicados y mantenimiento de catálogo con Qdrant. No utiliza LLM, RAG ni reordenamiento generativo.

## Resultados comprobados

| Área | Resultado |
|---|---|
| Pruebas unitarias | 2 aprobadas, 0 fallidas |
| Ingesta idempotente | 15.000 puntos antes y después de repetir el upsert |
| Estado Qdrant | GREEN |
| Mutaciones | 8 INSERT recuperables, 8 UPDATE recuperables y 8 DELETE ausentes |
| Idempotencia de eventos | Estado estable tras repetir los 24 eventos |
| Estado después de eliminar 8 productos | 14.992 puntos |
| Filtros por marca | 4 consultas evaluadas, 0 resultados ajenos |
| Fidelidad ANN top-10 | 100% frente a búsqueda exacta |
| Latencia | p50 33.739 ms; p95 53.314 ms |
| Duplicados derivados | Precision 0.50, Recall 1.00, F1 0.6667 |

## Experimentos de representación

| Configuración | nDCG@10 | Recall@10 | MRR@10 |
|---|---:|---:|---:|
| BM25 léxico | 0.121943 | 0.031250 | 0.125000 |
| MiniLM, título | 0.472789 | 0.182329 | 0.625000 |
| MiniLM, texto enriquecido | 0.531649 | 0.192731 | 0.718750 |
| E5 enriquecido con prefijos | 0.660892 | 0.274222 | 0.736607 |

**Conclusión técnica:** E5 con texto enriquecido y prefijos asimétricos obtuvo el mejor resultado sobre la muestra ejecutada.

## Conclusión académica

El proyecto demuestra la parte central de la ingeniería vectorial exigida: esquema HNSW, ingesta por lotes, mutaciones persistentes, filtros nativos, métricas ESCI, fidelidad ANN y medición de latencia.

La calibración de duplicados no debe considerarse definitiva porque los fichajes derivados no sustituyen los CSV privados oficiales de la asignatura. Los artefactos muestran el flujo completo y permiten repetirlo con los archivos oficiales cuando estén disponibles.
