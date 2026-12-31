"""Ejecuta los notebooks en orden y exporta su versión HTML a docs/notebooks/. Se detiene si un control falla.
Uso: .venv/bin/python ejecutar.py [07 08 09 ...]   sin argumentos corre todos."""
import sys, time, os, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import nbformat
from nbclient import NotebookClient
from nbconvert import HTMLExporter
N = Path(__file__).resolve().parent/"notebooks"
FASES = [["00","01","02","03","04","05","13"], ["06","07"], ["08","14"], ["09"], ["10","15"], ["11"], ["12"]]
INTERNOS = {"10","11","12","15"}   # nunca se exportan a docs/
OPCIONALES = {"13","14"}      # fuentes complementarias: si fallan, se conserva su resultado anterior y el resto sigue
sys.path.insert(0, str(N.parent/"etl"))
from comun import aviso
def corre(p):
    if p.name.startswith("06") and not list((N.parent/"data/raw/enigh").glob("*.zip")): return f"{p.stem}: sin microdatos aquí, se conserva el resultado guardado"
    t = time.time(); b = nbformat.read(p, 4)
    NotebookClient(b, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(N)}}).execute()
    nbformat.write(b, p)
    if p.name[:2] not in INTERNOS:
        h, _ = HTMLExporter(template_name="lab").from_notebook_node(b, resources={"metadata": {"name": p.stem}})
        for x in (str(N.parent), str(Path.home())): assert x not in h, f"{p.name}: aparece una ruta local"
        (N.parent/"docs/notebooks"/(p.stem+".html")).write_text(h)
    return f"{p.stem}: ok, {time.time()-t:.0f} s"
def corre_(p):
    try: return corre(p)
    except Exception as e:
        if p.name[:2] not in OPCIONALES: raise
        aviso(p.stem, "falló; se conserva su resultado anterior:", re.sub(r"\x1b\[[\d;]*m", "", str(e).strip().splitlines()[-1])[:160]); return f"{p.stem}: con aviso"
if __name__ == "__main__":
    os.environ["PATH"] = str(Path(sys.executable).parent)+":"+os.environ["PATH"]; pide = sys.argv[1:]
    for f in FASES:
        ps = [p for n in f if not pide or n in pide for d in (N, N.parent/"interno") for p in d.glob(n+"_*.ipynb")]
        with ThreadPoolExecutor(3) as e:
            for m in e.map(corre_, ps): print(m, flush=True)
