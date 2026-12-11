# Informe formal de pruebas — Proyecto Aurum Market

**Asignatura:** Bases de Datos Vectoriales (Pontia)  
**Proyecto:** Aurum Market  
**Fecha del informe:** 11 de diciembre de 2026  
**Estado:** verificaciones iniciales completadas; pruebas de ingesta, ANN y evaluación pendientes de ejecución completa

---

## 1. Objeto del informe

Este documento registra el diseño y los resultados de las pruebas realizadas sobre el proyecto Aurum Market. El objetivo es demostrar la reproducibilidad de la preparación de datos, la idempotencia de las operaciones vectoriales, la calidad de búsqueda y la robustez de la detección de duplicados.

Las pruebas se basan en los requisitos siguientes:

- Uso de Qdrant con Docker y cliente Python.
- Empleamiento exclusivo de modelos de embeddings, sin LLM ni RAG.
- Ingesta idempotente con UUID como identificador de punto.
- Filtrado nativo por `brand_norm`.
- Métricas ESCI nDCG@10, Recall@10 y MRR@10.
- Mutaciones `INSERT`, `UPDATE` y `DELETE` con espera de escritura.
- Calibración de duplicados, fidelidad ANN y latencia.

## 2. Entorno de ejecución

| Elemento | Configuración registrada |
|---|---|
| Sistema operativo | Windows local |
| Versión Python | 3.14.6 en entorno `.venv` |
| Gestor de paquetes | pip |
| Contenedor vectorial | Qdrant 1.12.1 |
| Persistencia | volumen local `qdrant_storage/` |
| Dependencias clave | qdrant-client, sentence-transformers, pandas, pyarrow, NumPy, rank-bm25, scikit-learn, pytest |
| Motor de persistencia previsto | Docker Compose |

Python 3.14.6 supera el mínimo requerido por el proyecto, aunque debe comprobarse la compatibilidad de todas las librerías antes de la ejecución final. El informe final debe añadir el modelo CPU, memoria RAM y sistema Windows exacto usados en las mediciones de latencia.

## 3. Datos utilizados

### 3.1 Fuente pública

Se utilizaron los archivos originales de Amazon Shopping Queries Dataset:

- `shopping_queries_dataset_products.parquet`
- `shopping_queries_dataset_examples.parquet`
- `shopping_queries_dataset_sources.csv`

Los archivos públicos no contienen los nombres exactos de los siete CSV definidos por la guía de asignatura. Por ello se ejecutó el generador reproducible `scripts/derive_assignment_data.py`.

### 3.2 Datos derivados

| Archivo | Conteo validado | Uso |
|---|---:|---|
| `catalogo_productos.csv.gz` | 15.000 | Colección final |
| `catalogo_muestra.csv` | 1.500 | Pruebas rápidas |
| `consultas_desarrollo.csv` | 299 juicios, 8 consultas | Evaluación de desarrollo |
| `consultas_evaluacion.csv` | 424 candidatos, 12 consultas | Evaluación sin etiquetas visibles |
| `consultas_filtradas.csv` | 4 | Comprobación de filtros por marca |
| `altas_desarrollo.csv` | 14, 7 positivas y 7 negativas | Calibración |
| `altas_evaluacion.csv` | 14 | Decisión ciega |
| `eventos_catalogo.csv` | 24, 8 por operación | Mutaciones |

### 3.3 Identificadores

Los UUID son deterministas y se generan mediante UUIDv5 a partir de los identificadores originales de ESCI. Esto permite conservar trazabilidad y utilizar el UUID como ID de punto de Qdrant sin duplicidad entre ejecuciones.

## 4. Pruebas ejecutadas

### 4.1 Validación de la configuración Docker

**Procedimiento:** `docker compose config`.

**Resultado:** aprobado.

**Evidencia:** Docker Compose resolvió correctamente:

- Imagen `qdrant/qdrant:v1.12.1`.
- Puertos `6333` y `6334`.
- Volumen local `./qdrant_storage:/qdrant/storage`.
- Política de reinicio `unless-stopped`.

**Conclusión:** la infraestructura declarada tiene sintaxis y rutas válidas.

### 4.2 Pruebas unitarias iniciales

**Procedimiento:** `python -m pytest -q`.

**Resultado:** **2 pruebas aprobadas, 0 fallidas**.

| Prueba | Resultado | Comportamiento observado |
|---|---|---|
| Normalización de marca | Aprobada | Convierte mayúsculas y espacios; produce `sin_marca` ante nulo |
| Construcción de texto | Aprobada | Excluye marca y descripción vacías; conserva título y marca |

**Conclusión:** las funciones iniciales de saneamiento cumplen su comportamiento básico.

### 4.3 Generación reproducible de datos

**Procedimiento:** `python scripts/derive_assignment_data.py`.

**Resultado:** aprobado.

**Evidencia:** se generaron los siete conjuntos requeridos por el enunciado y `MANIFEST.csv`.

**Conclusión:** el proceso puede reproducir los CSV derivados a partir de las fuentes públicas sin intervención manual.

### 4.4 Integridad del catálogo derivado

**Procedimiento:** lectura de `catalogo_productos.csv.gz` y validación de UUID.

**Resultado:** aprobado.

| Comprobación | Resultado esperado | Resultado obtenido |
|---|---:|---:|
| Filas del catálogo | 15.000 | 15.000 |
| UUID únicos | 15.000 | 15.000 |
| UUID válidos | 100% | 100% |
| Filas de muestra | 1.500 | 1.500 |

### 4.5 Separación de datos de evaluación

**Procedimiento:** inspección de las columnas de evaluación y altas ciegas.

**Resultado:** aprobado.

- `consultas_evaluacion.csv` no contiene `esci_label`.
- `altas_evaluacion.csv` no contiene `duplicate_label`.
- Las etiquetas permanecen separadas en los archivos de desarrollo.

**Conclusión:** los conjuntos ciegos pueden usarse en la evaluación final sin exponer respuestas visibles.

### 4.6 Sin errores estáticos iniciales

**Procedimiento:** diagnóstico del editor sobre `src/`, `scripts/` y `tests/`.

**Resultado:** aprobado sin errores sintácticos o diagnósticos detectados en la inspección realizada.

## 5. Diseño de pruebas pendientes

### 5.1 Ingesta idempotente

**Procedimiento previsto:**

1. Recrear la colección.
2. Ingerir los 15.000 registros por lotes de 256 con `wait=True`.
3. Registrar el conteo exacto.
4. Repetir exactamente la misma ingesta.
5. Comprobar que el conteo sigue siendo 15.000.
6. Verificar que el estado de colección sea `GREEN`.

**Criterio de aceptación:** conteo constante y estado válido tras ambas ejecuciones.

### 5.2 Filtros nativos por marca

**Procedimiento previsto:** ejecutar las cuatro consultas filtradas mediante `query_filter` de Qdrant y leer únicamente resultados devueltos por la base vectorial.

**Criterio de aceptación:** 100% de resultados pertenecientes a `brand_norm` solicitado y ninguna salida de otra marca.

**Prohibición:** no se admite filtrado posterior sobre listas de resultados en Python.

### 5.3 Mutaciones de catálogo

**Procedimiento previsto:** procesar `eventos_catalogo.csv` por `sequence`.

| Operación | Comprobación |
|---|---|
| INSERT | Upsert con `wait=True` y retrieve inmediato |
| UPDATE | Recalcular embedding, upsert y comprobar payload nuevo |
| DELETE | Eliminar con `wait=True` y comprobar ausencia mediante retrieve |

Después ejecutar una segunda vez el mismo archivo.

**Criterio de aceptación:** estado final idéntico y sin duplicados ni residuos tras la segunda ejecución.

### 5.4 Métricas de búsqueda

**Procedimiento previsto:** evaluar sobre `consultas_desarrollo.csv`.

| Métrica | Definición |
|---|---|
| nDCG@10 | Ganancias ESCI E=3, S=2, C=1, I=0 |
| Recall@10 | Relevantes definidos como E y S |
| MRR@10 | Relevantes definidos como E y S |

**Criterio de aceptación:** métricas reproducibles, promedio por consulta y definición fijada en código e informe.

### 5.5 Experimentos de representación

**Experimento A — impacto del texto:**

- Configuración 1: título únicamente.
- Configuración 2: título, marca, categoría y descripción.

**Experimento B — arquitectura y prefijos:**

- Modelo ligero: `paraphrase-multilingual-MiniLM-L12-v2`, 384 dimensiones.
- Modelo E5: `intfloat/multilingual-e5-base`, 768 dimensiones.
- Prefijos: `query: ` para consultas y `passage: ` para productos.

**Criterio:** cada configuración varía una sola dimensión principal y conserva coseno y normalización L2.

### 5.6 Detección de duplicados

**Procedimiento:** generar embedding de cada alta, recuperar top-2, registrar score superior, candidato y margen.

**Criterios:** barrido de umbrales desde 0.75 hasta 0.95, selección por F1 y análisis separado de Precision y Recall.

**Análisis de errores:** un falso positivo bloquea ventas; un falso negativo deja pasar duplicados y fragmenta reseñas.

### 5.7 Fidelidad ANN

**Procedimiento:** ejecutar las consultas de desarrollo con búsqueda exacta y búsqueda aproximada `hnsw_ef=64`.

**Métrica:** porcentaje de IDs coincidentes en top-10.

**Criterio propuesto:** fidelidad superior al 98%.

### 5.8 Latencia

**Procedimiento:** cinco consultas de calentamiento seguidas de 100 mediciones independientes por consulta o lote.

**Métricas:** p50 y p95 de `time.perf_counter()`.

**Criterio:** informar hardware, modelo, tamaño de colección, filtros y configuración HNSW. No se establece una mejora sin una medición real.

## 6. Criterios globales de aceptación

| ID | Prueba | Criterio |
|---|---|---|
| CT-01 | Datos | UUID único y válido |
| CT-02 | Ingesta | 15.000 puntos tras dos ejecuciones |
| CT-03 | Colección | Estado `GREEN` |
| CT-04 | Filtros | Ningún resultado ajeno a la marca |
| CT-05 | Eventos | Estado final estable tras repetirlos |
| CT-06 | Eventos | `wait=True`, retrieve y búsqueda tras mutaciones |
| CT-07 | Métricas | ESCI, Recall@10 y MRR@10 reproducibles |
| CT-08 | Duplicados | Umbral calibrado con Precision, Recall y F1 |
| CT-09 | ANN | Coincidencia top-10 con exacta >98% si se alcanza |
| CT-10 | Ciego | Sin etiquetas ESCI o duplicado en evaluación |
| CT-11 | Entrega | Sin datos originales, secretos ni `qdrant_storage/` |

## 7. Incidencias y limitaciones conocidas

1. El repositorio público ESCI no proporciona los CSV sintéticos privados definidos por la asignatura.
2. Los CSV derivados son reproducibles pero no sustituyen los archivos oficiales si el profesor proporciona una distribución distinta.
3. `run_experiments.py` y `run_pipeline.py` están inicialmente preparados como puntos de entrada, pero todavía requieren implementación de lectura de datos y generación de artefactos.
4. Falta arrancar Qdrant y ejecutar ingesta real sobre 15.000 puntos.
5. Falta medir la latencia sobre hardware real.
6. Falta atribuir tres fallos reales con evidencia de resultados.

## 8. Trazabilidad de artefactos

| Artefacto | Estado previsto |
|---|---|
| `artifacts/resultados_busqueda.csv` | Pendiente de generación |
| `artifacts/resultados_duplicados.csv` | Pendiente de generación |
| `artifacts/metricas_desarrollo.json` | Pendiente de generación |
| `config.yaml` | Disponible y sujeto a modificación tras experimentos |
| Este informe | Disponible en borrador formal |

## 9. Conclusión inicial

La preparación estructural del proyecto, el entorno Docker, la generación reproducible de datos, los UUID y las pruebas unitarias iniciales están validados. Los resultados de la calidad semántica, la idempotencia Qdrant, el ANN, la latencia y la duplicación no deben presentarse como obtenidos hasta ejecutar las pruebas reales correspondientes.

Este enfoque evita atribuir al sistema métricas no calculadas y mantiene la trazabilidad exigida por una entrega académica reproducible.
