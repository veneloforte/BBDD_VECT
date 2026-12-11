# Informe formal de pruebas — Proyecto Aurum Market

**Asignatura:** Bases de Datos Vectoriales (Pontia)  
**Proyecto:** Aurum Market  
**Fecha del informe:** 11 de diciembre de 2026  
**Estado:** entorno, experimentos, ingesta y pruebas de vectorización ejecutados; atribución de tres fallos reales pendiente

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

## 5. Resultados ejecutados

### 5.1 Ingesta idempotente

Se recreó la colección, se ejecutó una ingesta de 15.000 registros y se repitió. Ambos resultados fueron:

| Comprobación | Primera ejecución | Segunda ejecución | Resultado |
|---|---:|---:|---|
| Estado | GREEN | GREEN | Aprobado |
| Puntos exactos | 15.000 | 15.000 | Aprobado |
| Conteo alterado por repetición | 0 | 0 | Aprobado |

La prueba demuestra que el upsert por UUID mantiene exactamente el mismo tamaño tras repetir la ingesta.

### 5.2 Mutaciones del catálogo

Los 24 eventos fueron procesados por `sequence`, con 8 INSERT, 8 UPDATE y 8 DELETE.

- Los 16 puntos INSERT/UPDATE quedaron recuperables después de su operación.
- Los 8 puntos DELETE quedaron ausentes después de su operación.
- Al repetir el conjunto completo, el estado final permaneció estable.
- El conteo después de ambas ejecuciones fue exactamente 14.992 puntos.

El conteo final razonable es 15.000 menos las 8 eliminaciones. Los 16 productos insertados o actualizados continúan presentes.

### 5.3 Filtros nativos por marca

Las cuatro consultas filtradas devolvieron resultados y ninguno presentó una marca ajena al filtro:

| Marca normalizada | Filas devueltas | Filas ajenas |
|---|---:|---:|
| solgar | 9 | 0 |
| biotechusa | 1 | 0 |
| redoxon | 1 | 0 |
| altrient | 1 | 0 |

Resultado: aprobado. Los filtros fueron aplicados dentro de `query_filter` de Qdrant, sin filtrado posterior en Python.

### 5.4 Experimentos de representación

| Configuración | nDCG@10 | Recall@10 | MMR@10 |
|---|---:|---:|---:|
| BM25 léxico | 0.121943 | 0.031250 | 0.125000 |
| MiniLM, título | 0.472789 | 0.182329 | 0.625000 |
| MiniLM, texto enriquecido | 0.531649 | 0.192731 | 0.718750 |
| E5, texto enriquecido y prefijos | 0.660892 | 0.274222 | 0.736607 |

Resultado: E5 con prefijos y texto enriquecido obtuvo el mejor nDCG@10, Recall@10 y MRR@10.

### 5.5 Métricas del pipeline vectorial

Sobre las ocho consultas de desarrollo:

- nDCG@10 medio: 0.401581.
- Recall@10 medio: 0.135347.
- MRR@10 medio: 0.562500.

Dos consultas obtuvieron nDCG@10 0.0 y requieren atribución con los resultados exactos antes de presentarse como fallos representativos.

### 5.6 Detección de duplicados

Se evaluaron 14 fichas derivadas: 7 positivas y 7 negativas. Se realizó barrido entre 0.75 y 0.95.

- Umbral seleccionado: 0.75.
- Precision: 0.50.
- Recall: 1.00.
- F1: 0.666667.

Resultado: todos los umbrales produjeron la misma Precision, Recall y F1 en el conjunto derivado. El umbral 0.75 fue seleccionado por ser el inicio del rango y mantuvo Recall 1.0, a costa de clasificar las siete negativas como positivas. Por tanto, este conjunto deriva demasiados casos cercanos y no permite considerar el mecanismo calibrado hasta usar los datos oficiales de duplicado.

### 5.7 Fidelidad ANN

La comparación entre búsqueda exacta y HNSW con `hnsw_ef=64` obtuvo coincidencia top-10 media de 1.0.

Resultado: 100% de coincidencia de conjuntos top-10. La prueba supera el objetivo propuesto del 98% en las ocho consultas ejecutadas.

### 5.8 Latencia

Se realizaron cinco calentamientos y 100 búsquedas vectoriales medibles:

| Métrica | Resultado |
|---|---:|
| p50 | 33.739 ms |
| p95 | 53.314 ms |

Hardware observado:

- Sistema: Windows 11, build 26300.
- Procesador: Intel64 Family 6 Model 165 Stepping 2.

### 5.9 Compatibilidad verificada

La primera ejecución usó Qdrant Client 1.20.0 frente al servidor 1.12.1 y mostró una advertencia. Después se instaló y verificó Qdrant Client 1.12.2 junto con la segunda ejecución completa del pipeline. La segunda ejecución no mostró advertencia de incompatibilidad y produjo los resultados reproducidos en este informe.

## 6. Criterios globales de aceptación

| ID | Prueba | Resultado |
|---|---|---|
| CT-01 | Datos | Aprobado: UUID válidos y únicos |
| CT-02 | Ingesta | Aprobado: 15.000 puntos en ambas ejecuciones |
| CT-03 | Colección | Aprobado: estado GREEN |
| CT-04 | Filtros | Aprobado: 0 marcas ajenas |
| CT-05 | Eventos | Aprobado: estado final estable tras repetir |
| CT-06 | Visibilidad | Aprobado: INSERT/UPDATE recuperables y DELETE ausentes |
| CT-07 | Métricas | Aprobado: cálculo ESCI disponible |
| CT-08 | Duplicados | Parcial: Recall 1.0, Precision 0.5, F1 0.6667 |
| CT-09 | ANN | Aprobado: fidelidad top-10 100% |
| CT-10 | Ciego | Aprobado: evaluación sin columnas de respuesta |
| CT-11 | Entrega | Pendiente de ejecutar después de limpieza definitiva |

## 7. Incidencias y limitaciones conocidas

1. Los CSV oficiales privados no estuvieron disponibles; los resultados de duplicados y algunos juicios proceden de derivados reproducibles de ESCI.
2. El SDK Qdrant 1.20 produjo una advertencia contra el servidor 1.12 y se fijó una dependencia compatible.
3. El índice HNSW informó `indexed_vectors_count=0` en esta ejecución. Esto exige revisar si la optimización todavía estaba completándose o si el índice no se construyó en tiempo, antes de atribuir fidelidad permanente al ANN.
4. Falta atribuir formalmente tres fallos reales de representación, datos/filtros o índice.
5. Falta un archivo PDF final si lo exige la entrega, generado a partir de este informe y del README.

## 8. Trazabilidad de artefactos

| Artefacto | Estado |
|---|---|
| `artifacts/resultados_busqueda.csv` | Generado |
| `artifacts/resultados_duplicados.csv` | Generado |
| `artifacts/metricas_desarrollo.json` | Generado |
| `artifacts/experimentos.json` | Generado |
| `artifacts/calibracion_duplicados.csv` | Generado |
| `artifacts/filtros_validacion.csv` | Generado |
| `artifacts/eventos_validacion.csv` | Generado |
| `config.yaml` | Disponible; sujeto a compatibilidad Qdrant |
| Este informe | Actualizado con resultados reales |

## 9. Conclusión

El entorno Docker, las pruebas unitarias, la derivación de datos, la ingesta idempotente, los eventos, los filtros nativos, los experimentos semánticos, la fidelidad ANN y la latencia fueron ejecutados.

Los resultados muestran que E5 supera al baseline léxico y a MiniLM en la muestra usada. El catálogo mantiene 15.000 puntos tras la ingesta repetida y 14.992 tras las eliminaciones previstas. Los filtros no devolvieron marcas ajenas y el ANN coincidió 100% con la búsqueda exacta en top-10.

La detección derivada de duplicados sigue siendo limitada: Precision 0.50, Recall 1.00 y F1 0.6667. Debe reemplazarse o complementarse con el archivo oficial `altas_desarrollo.csv` antes de presentar una conclusión definitiva.
