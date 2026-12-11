# Manifiesto de entrega

## Contenido obligatorio

- `INFORME_ENTREGA.pdf`: informe académico final, 8 páginas.
- `INFORME_ENTREGA.md`: versión editable del informe académico principal.
- `RESUMEN_EJECUTIVO.md`: resumen breve de resultados.
- `MANIFEST.md`: descripción de cada archivo entregado.
- `metricas_desarrollo.json`: métricas vectoriales ejecutadas.
- `experimentos.json`: comparación de modelos y representaciones.
- `resultados_busqueda.csv`: IDs recuperados por consulta.
- `resultados_duplicados.csv`: decisión y score de duplicados derivados.
- `calibracion_duplicados.csv`: barrido de umbrales.
- `filtros_validacion.csv`: evidencia de filtros nativos.
- `eventos_validacion.csv`: resumen de validación de mutaciones.
- `config.yaml`: configuración ganadora o utilizada.
- `ENTREGA_AURUM_MARKET.zip`: paquete comprimido con el conjunto entregable.

## Archivos excluidos

No deben incluirse:

- `data/` y sus CSV, Parquet o originales ESCI.
- `qdrant_storage/`.
- `.venv/` y `.pytest_cache/`.
- `.env`.
- `GUIA_REPRODUCCION.md`.

## Comprobación mínima

1. Ejecutar `pytest -q`.
2. Ejecutar `docker compose up -d`.
3. Ejecutar `python scripts/run_pipeline.py`.
4. Revisar `metricas_desarrollo.json`.
5. No versionar los archivos excluidos.
