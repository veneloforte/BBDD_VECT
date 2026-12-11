# Aurum Market

Motor local de búsqueda semántica y control de duplicados sobre Qdrant. No utiliza LLMs ni RAG en tiempo de ejecución.

## Objetivo

1. Devolver `top-k` semántico con filtros nativos por metadatos.
2. Clasificar productos nuevos como duplicados usando el candidato más parecido y un umbral calibrado.
3. Mantener el catálogo mediante eventos `INSERT`, `UPDATE` y `DELETE`, con ingesta idempotente.

## Arquitectura

```text
CSV → limpieza y texto enriquecido → embeddings → Qdrant/HNSW
                                                  ├→ búsqueda y filtros
                                                  └→ detección de duplicados
```

## Plan de implementación

### Fase 1 — Entorno y datos
- Arrancar Qdrant con `docker compose up -d`.
- Colocar los CSV proporcionados en `data/`.
- Inspeccionar columnas, UUIDs y nulos.
- Normalizar `brand` a `brand_norm` y conservar `brand_raw`.
- Construir el texto de cada producto sin omitir campos útiles ni incluir campos vacíos.

### Fase 2 — Baseline léxico
- Implementar BM25 o TF-IDF.
- Evaluar sobre `consultas_desarrollo.csv`.
- Registrar nDCG@10, Recall@10 y MRR@10.

### Fase 3 — Experimentos de embeddings
- Experimento A: título frente a texto enriquecido.
- Experimento B: modelo simétrico ligero frente a modelo E5 multilingüe con prefijos `query:` y `passage:`.
- Usar coseno y embeddings normalizados L2.

### Fase 4 — Qdrant e ingesta
- Crear colección con HNSW `m=16`, `ef_construct=100` y distancia coseno.
- Crear índice de payload KEYWORD sobre `brand_norm`.
- Ejecutar upsert por lotes de 256 usando el UUID como ID.
- Repetir la ingesta completa y verificar que el conteo sigue siendo 15.000.

### Fase 5 — Mutaciones
- Procesar `eventos_catalogo.csv` estrictamente por `sequence`.
- INSERT/CREATE hace upsert.
- UPDATE recalcula el embedding y hace upsert sobre el UUID.
- DELETE elimina el punto.
- Verificar retrieve y búsqueda después de cada operación y repetir todo el flujo.

### Fase 6 — Duplicados
- Obtener top-2 para las 14 fichas de altas.
- Registrar candidato, score y margen.
- Barrer umbrales y maximizar Precision, Recall y F1.
- Guardar decisión final y producto candidato.

### Fase 7 — Rendimiento y rigor
- Comparar búsqueda exacta con HNSW `ef=64`.
- Medir coincidencia top-10; objetivo >98%.
- Calentar 5 veces y medir 100 búsquedas: p50 y p95.
- Documentar hardware y atribuir tres fallos reales.

## Métricas

- ESCI: Exact=3, Substitute=2, Complement=1, Irrelevant=0.
- nDCG@10 usa ganancias graduadas.
- Recall@10 y MRR@10 consideran relevantes únicamente `E` y `S`.

## Ejecución prevista

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose up -d
python scripts/run_experiments.py
python scripts/run_pipeline.py
pytest -q
```

## Artefactos finales

- `artifacts/resultados_busqueda.csv`
- `artifacts/resultados_duplicados.csv`
- `artifacts/metricas_desarrollo.json`
- `config.yaml`

## Directorio de entrega

La carpeta [`entrega/`](entrega/) contiene el paquete listo para presentar y entregar:

- `INFORME_ENTREGA.pdf`: informe académico final en PDF, limitado a 8 páginas.
- `INFORME_ENTREGA.md`: versión editable del informe.
- `RESUMEN_EJECUTIVO.md`: resumen breve de objetivos, resultados y conclusiones.
- `MANIFEST.md`: inventario y descripción de todos los documentos entregados.
- `ENTREGA_AURUM_MARKET.zip`: archivo comprimido con el paquete completo.
- `metricas_desarrollo.json` y `experimentos.json`: métricas ESCI, latencia, ANN y comparación de modelos.
- `resultados_busqueda.csv` y `resultados_duplicados.csv`: resultados de búsqueda y decisiones de duplicado.
- `calibracion_duplicados.csv`, `filtros_validacion.csv` y `eventos_validacion.csv`: evidencias de calibración, filtros y mutaciones.
- `config.yaml`, `docker-compose.yml`, `requirements.txt` y `README_REPOSITORIO.md`: configuración reproducible del entorno y resumen del proyecto.

Este directorio no contiene los datos originales, secretos, `qdrant_storage/` ni la guía privada de reproducción.

## Checklist

- [ ] Ingesta repetida mantiene exactamente 15.000 puntos.
- [ ] Los filtros nativos devuelven solo la marca solicitada.
- [ ] Los 24 eventos producen el estado final esperado e son idempotentes.
- [ ] Los resultados ciegos contienen IDs válidos y únicos.
- [ ] Los artefactos están generados y reproducibles.
- [ ] La entrega no incluye datos originales, secretos ni `qdrant_storage/`.
- [ ] El informe PDF tiene como máximo 10 páginas principales.

## Datos disponibles

Se han descargado los archivos oficiales del conjunto Shopping Queries Dataset de Amazon ESCI:

- `data/shopping_queries_dataset_products.parquet`: 1.814.924 productos originales.
- `data/shopping_queries_dataset_examples.parquet`: 2.621.288 pares consulta–producto con etiquetas ESCI.
- `data/shopping_queries_dataset_sources.csv`: metadatos de origen de las consultas.

A partir de los registros españoles se han generado archivos compatibles con el proyecto:

- `data/catalogo_muestra.csv`: 1.500 productos con UUID v5 deterministas.
- `data/catalogo_15k.csv`: 15.000 productos con UUID v5 deterministas.
- `data/consultas_desarrollo.csv`: 516 juicios ESCI correspondientes a 8 consultas españolas.

Los identificadores Amazon originales se conservan en `original_product_id` o `product_id_original`.
