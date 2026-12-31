#!/usr/bin/env bash
# Actualiza el monitor completo. Uso: ./actualizar.sh   (--sin-descarga para solo recalcular)
# Lo corren igual tu computadora y GitHub (.github/workflows/actualizar.yml).
set -eo pipefail
cd "$(dirname "$0")"
[ -d .venv ] || { python3 -m venv .venv; .venv/bin/pip -q install -r requirements.txt; }
if [ "$1" != "--sin-descarga" ]; then
  (cd etl && ../.venv/bin/python descarga.py) & a=$!
  (cd etl && ../.venv/bin/python presencia.py) & b=$!
  (cd etl && ../.venv/bin/python inpc.py) & c=$!
  (cd etl && ../.venv/bin/python operacion.py) & d=$!
  (cd etl && ../.venv/bin/python sitios.py) & e=$!
  wait $a; wait $b; wait $c; wait $d; wait $e
fi
.venv/bin/python -W ignore ejecutar.py
