# Monitor aéreo México
Seguimiento, con datos públicos, de la fusión Viva–Volaris (CNA, expediente CNT-181-2025).

- **Página:** https://benjov.github.io/monitor-aereo-mexico/ (se genera en `docs/index.html`).
- **Cálculo:** `notebooks/`, ejecutados y en orden. La pestaña “Método” enlaza cada sección con su notebook.
- **Actualización automática:** GitHub la corre los días 1, 10 y 25 (`.github/workflows/actualizar.yml`) y guarda los cambios solo si hay datos nuevos. También a mano: pestaña Actions, “Actualizar monitor”, “Run workflow”.
- **En tu computadora:** `./actualizar.sh` (descarga y recalcula) o `./actualizar.sh --sin-descarga`. Requiere Python 3.14 y `pdftotext` (poppler).
- **Datos crudos:** en `data/raw/`, salvo los microdatos de la ENIGH, que no caben; su resultado está en `data/processed/enigh.json`. `data/processed/fuentes.csv` lista cada archivo con su origen y huella SHA-256.
- **Notas:** `notas/mejores-practicas.md`, `notas/diseno-experimento.md` y `notas/revision-2026-12-30.md` (qué se revisó y qué cambió).

Los índices de concentración son un tamizaje, no una definición de mercado relevante ni una opinión sobre la operación.
