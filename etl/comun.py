"""Rutas y utilidades compartidas."""
import os, re, unicodedata
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
RAW, PROC, CONF = RAIZ/"data/raw", RAIZ/"data/processed", RAIZ/"config"
MESES = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"]

def norm(s):
    """MAYÚSCULAS sin acentos ni espacios dobles: AFAC cambia la grafía entre años."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().upper()

def aviso(*x):
    """Problema que no detiene el resto. En GitHub aparece también en el resumen de la corrida."""
    t = "AVISO "+" ".join(map(str, x)); print(t, flush=True); f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f: open(f, "a").write(f"- {t}\n")

def num(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0
