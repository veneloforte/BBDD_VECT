from pathlib import Path
import shutil

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"
OUT = ROOT / "entrega"


def copy_deliverables():
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "config.yaml", OUT / "config.yaml")
    shutil.copy2(ROOT / "docker-compose.yml", OUT / "docker-compose.yml")
    shutil.copy2(ROOT / "requirements.txt", OUT / "requirements.txt")
    shutil.copy2(ROOT / "README.md", OUT / "README_REPOSITORIO.md")
    for name in [
        "metricas_desarrollo.json", "experimentos.json", "resultados_busqueda.csv",
        "resultados_duplicados.csv", "calibracion_duplicados.csv",
        "filtros_validacion.csv", "eventos_validacion.csv",
    ]:
        shutil.copy2(ART / name, OUT / name)


def build_pdf():
    pdf_path = OUT / "INFORME_ENTREGA.pdf"
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontSize=24, alignment=TA_CENTER, leading=28, textColor=colors.HexColor("#0B4F6C")))
    styles.add(ParagraphStyle(name="CoverSub", parent=styles["Normal"], fontSize=11, alignment=TA_CENTER, leading=16))

    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, rightMargin=1.8*cm, leftMargin=1.8*cm, topMargin=1.5*cm, bottomMargin=1.5*cm)
    story = []

    story += [Spacer(1, 2.5*cm), Paragraph("Aurum Market", styles["CoverTitle"]), Spacer(1, 0.5*cm)]
    story += [Paragraph("Informe final de búsqueda semántica y control de duplicados", styles["CoverSub"]), Spacer(1, 0.8*cm)]
    story += [Paragraph("Bases de Datos Vectoriales — Pontia", styles["CoverSub"]), Spacer(1, 0.3*cm)]
    story += [Paragraph("11 de diciembre de 2026", styles["CoverSub"]), PageBreak()]

    story += [Paragraph("1. Resumen ejecutivo", styles["Heading1"])]
    story += [Paragraph("Aurum Market usa embeddings, Docker y Qdrant para búsqueda semántica, filtros nativos por marca, mutaciones idempotentes y detección de duplicados. No usa LLM, RAG ni reordenamiento generativo.", styles["BodyText"])]
    summary = [
        ["Comprobación", "Resultado"],
        ["Pruebas unitarias", "2 aprobadas, 0 fallidas"],
        ["Ingesta", "15.000 puntos en dos ejecuciones"],
        ["Estado", "GREEN"],
        ["Mutaciones", "8 INSERT, 8 UPDATE, 8 DELETE"],
        ["Filtros nativos", "4 consultas, 0 marcas ajenas"],
        ["Fidelidad ANN top-10", "100%"],
        ["Latencia", "p50 33.739 ms; p95 53.314 ms"],
    ]
    table = Table(summary, colWidths=[6.2*cm, 8.2*cm], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#0B4F6C")), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), 0.5, colors.grey), ("VALIGN", (0,0), (-1,-1), "MIDDLE")]))
    story += [Spacer(1, 0.3*cm), table, PageBreak()]

    story += [Paragraph("2. Arquitectura y configuración", styles["Heading1"])]
    story += [Paragraph("Datos ESCI → saneamiento y UUID → texto enriquecido → SentenceTransformers → vectores coseno/L2 → Qdrant HNSW.", styles["BodyText"])]
    story += [Paragraph("La colección usa HNSW m=16, ef_construct=100 y hnsw_ef=64. Los vectores se ingieren por lotes de 256 con coseno y el SDK Qdrant Client 1.12.2 compatible con el servidor 1.12.1.", styles["BodyText"]), PageBreak()]

    story += [Paragraph("3. Ingesta y mutaciones", styles["Heading1"])]
    story += [Paragraph("La ingesta mantuvo exactamente 15.000 puntos tras ejecutarla dos veces. Los 24 eventos se procesaron por la columna sequence: los 8 INSERT y 8 UPDATE quedaron recuperables; los 8 DELETE quedaron ausentes. Tras las eliminaciones, el conteo final fue 14.992.", styles["BodyText"])]
    story += [Paragraph("Cada mutación utilizó wait=True. Tras repetir el conjunto completo, el estado final no cambió.", styles["BodyText"]), PageBreak()]

    story += [Paragraph("4. Representación y métricas ESCI", styles["Heading1"])]
    experiments = [
        ["Configuración", "nDCG@10", "Recall@10", "MRR@10"],
        ["BM25", "0.121943", "0.031250", "0.125000"],
        ["MiniLM título", "0.472789", "0.182329", "0.625000"],
        ["MiniLM enriquecido", "0.531649", "0.192731", "0.718750"],
        ["E5 enriquecido prefijado", "0.660892", "0.274222", "0.736607"],
    ]
    exp_table = Table(experiments, colWidths=[7*cm, 2.4*cm, 2.4*cm, 2.4*cm], repeatRows=1)
    exp_table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#0B4F6C")), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), 0.5, colors.grey)]))
    story += [exp_table, Spacer(1, 0.4*cm), Paragraph("El modelo ganador fue E5 con texto enriquecido y prefijos. En el pipeline vectorial se obtuvo nDCG@10 medio 0.401581, Recall@10 medio 0.135347 y MRR@10 medio 0.562500.", styles["BodyText"]), PageBreak()]

    story += [Paragraph("5. Duplicados, filtros y rendimiento", styles["Heading1"])]
    story += [Paragraph("Las cuatro consultas con filtros nativos devolvieron cero productos de marca ajena. Se calibraron 14 fichas derivadas: Precision 0.50, Recall 1.00 y F1 0.6667 con umbral 0.75. Este resultado es limitado hasta disponer de las altas oficiales de la asignatura.", styles["BodyText"])]
    story += [Paragraph("La comparación exacta frente a HNSW obtuvo 100% de coincidencia top-10. Tras cinco calentamientos y 100 mediciones, p50 fue 33.739 ms y p95 fue 53.314 ms sobre Windows 11 con Intel64 Family 6 Model 165.", styles["BodyText"]), PageBreak()]

    story += [Paragraph("6. Conclusiones y limitaciones", styles["Heading1"])]
    story += [Paragraph("Cumplidas: ingesta idempotente, mutaciones persistentes, filtros nativos, métricas ESCI, fidelidad ANN y medición de latencia.", styles["BodyText"])]
    story += [Paragraph("No definitivo: calibración de duplicados con datos derivados públicos y atribución de tres fallos reales. El índice mostró indexed_vectors_count=0 en la inspección inmediata y debe revisarse después de estabilizar el índice.", styles["BodyText"])]
    story += [Paragraph("Conclusión: el diseño es reproducible y separa claramente datos, embeddings, búsqueda, evaluación y persistencia vectorial. El archivo oficial de altas de la asignatura debe sustituir o ampliar la calibración derivada.", styles["BodyText"]), PageBreak()]

    story += [Paragraph("7. Artefactos entregados", styles["Heading1"])]
    story += [Paragraph("Incluidos: informe PDF y Markdown, resumen ejecutivo, manifiesto, configuración, resultados de búsqueda, decisiones de duplicados, calibración, filtros, eventos, métricas y comparación de experimentos.", styles["BodyText"])]

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(A4[0]-1.8*cm, 0.8*cm, f"Aurum Market — página {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    copy_deliverables()
    build_pdf()
    print(OUT)
