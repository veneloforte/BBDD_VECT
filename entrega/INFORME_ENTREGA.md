# Informe de entrega — Aurum Market

**Asignatura:** Bases de Datos Vectoriales  
**Proyecto:** Motor semántico y control de duplicados con Qdrant  
**Fecha:** 11 de diciembre de 2026

## 1. Resumen

Aurum Market se ha diseñado como una solución local de búsqueda semántica y control de duplicados sin LLM ni RAG. La implementación usa embeddings, Qdrant, Docker, filtros nativos y métricas ESCI reproducibles.

## 2. Arquitectura

```text
Datos ESCI
  ↓
Preparación y UUID deterministas
  ↓
Texto enriquecido → SentenceTransformers → vectores L2/coseno
  ↓
Qdrant HNSW
  ├── búsqueda con filtros brand_norm
  ├── UPDATE/INSERT/DELETE
  └── top-k y top-2 de duplicados
```

Configuración final de ejecución:

- Qdrant: 1.12.1.
- Qdrant Client reproducible: 1.12.2.
- HNSW: m=16, ef_construct=100.
- Búsqueda: hnsw_ef=64.
- Distancia: coseno.
- Lote de ingesta: 256.
- Modelo ganador de experimentación: `intfloat/multilingual-e5-base` con prefijos.

## 3. Prueba de ingesta

Se recreó la colección, se ingirieron 15.000 registros y se repitió la operación completa.

- Estado GREEN en ambas ejecuciones.
- 15.000 puntos en ambas ejecuciones.
- Los puntos se identificaron con UUID derivados deterministas.
- Los upserts esperaron a la escritura con `wait=True`.

## 4. Mutaciones

Los 24 eventos fueron procesados por secuencia:

- 8 INSERT: recuperables inmediatamente.
- 8 UPDATE: recalcularon embedding y quedaron recuperables.
- 8 DELETE: ausentes inmediatamente mediante retrieve.
- Segunda ejecución: estado idéntico tras repetición.
- Conteo final tras DELETE: 14.992.

## 5. Filtros nativos

Las cuatro consultas filtradas fueron ejecutadas dentro de `query_filter` de Qdrant. Ninguna devolvió una marca ajena:

- solgar: 9 resultados, 0 ajenos.
- biotechusa: 1 resultado, 0 ajenos.
- redoxon: 1 resultado, 0 ajenos.
- altrient: 1 resultado, 0 ajenos.

## 6. Evaluación semántica

### Reglas ESCI

- Exact=3.
- Substitute=2.
- Complement=1.
- Irrelevant=0.
- Recall@10 y MRR@10 consideran relevantes E y S.

### Experimentos

| Configuración | nDCG@10 | Recall@10 | MRR@10 |
|---|---:|---:|---:|
| BM25 | 0.121943 | 0.031250 | 0.125000 |
| MiniLM título | 0.472789 | 0.182329 | 0.625000 |
| MiniLM enriquecido | 0.531649 | 0.192731 | 0.718750 |
| E5 enriquecido prefijado | 0.660892 | 0.274222 | 0.736607 |

El pipeline vectorial sobre ocho consultas obtuvo nDCG@10 0.401581, Recall@10 0.135347 y MRR@10 0.562500. Dos consultas obtuvieron nDCG@10 cero y quedan documentadas para atribución posterior.

## 7. Duplicados

Se evaluaron 14 fichas derivadas de ESCI: 7 positivas y 7 negativas.

- Umbral seleccionado: 0.75.
- Precision: 0.50.
- Recall: 1.00.
- F1: 0.666667.

El umbral conserva Recall máximo, pero las negativas derivadas fueron clasificadas como positivas. Por ello la calibración no sustituye el archivo oficial `altas_desarrollo.csv` de la asignatura.

## 8. Fidelidad ANN y latencia

- Coincidencia top-10 entre búsqueda exacta y HNSW: 100%.
- p50: 33.739 ms.
- p95: 53.314 ms.
- Hardware: Windows 11 26300, procesador Intel64 Family 6 Model 165.

## 9. Riesgos y decisiones

- Falso positivo: bloquea una ficha y requiere revisión manual.
- Falso negativo: permite duplicados y puede dividir reseñas o inventario.
- Compatibilidad: se fijó Qdrant Client 1.12.2 para acompañar al servidor 1.12.1.
- Índice: `indexed_vectors_count=0` fue observado en el estado inmediato tras carga. Se recomienda revisar la construcción tras optimización antes de presentar el índice como plenamente calentado.

## 10. Conclusión

La solución cumple las comprobaciones centrales de idempotencia, visibilidad, filtros nativos y medición reproducible. E5 enriquecido supera al baseline léxico y a MiniLM. ANN conserva el top-10 respecto a búsqueda exacta en las consultas ejecutadas.

La conclusión final de duplicados debe actualizarse con los archivos privados oficiales si difieren de los derivados públicos.
