"""Rutas y utilidades compartidas."""
import re, unicodedata
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
RAW, PROC, CONF = RAIZ/"data/raw", RAIZ/"data/processed", RAIZ/"config"
MESES = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"]

def norm(s):
    """MAYÚSCULAS sin acentos ni espacios dobles: AFAC cambia la grafía entre años."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().upper()

def num(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0
