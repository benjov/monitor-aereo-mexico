"""Baja del INEGI el INPC general, del autobús foráneo y del transporte aéreo: nacional (mensual y quincenal) y 55 ciudades.
Usa la exportación pública de https://www.inegi.org.mx/app/indicesdeprecios/ , que no pide clave.

  python etl/inpc.py             baja los datos con el catálogo guardado en config/series_inpc.csv
  python etl/inpc.py --catalogo  vuelve a buscar los números de serie (solo si el INEGI cambia la canasta)"""
import csv, datetime, io, re, sys, time, requests
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from comun import RAW, CONF, MESES, norm
W = "https://www.inegi.org.mx/app/"; UA = {"User-Agent": "Mozilla/5.0"}; D = RAW/"inpc"; CAT = CONF/"series_inpc.csv"
GEN = {"Índice general": "general", "222 Autobús foráneo": "autobus", "227 Transporte aéreo": "aereo"}
NODOS = {"mensual": "112001700030", "quincenal": "112001600030"}; CIUDADES = "112001700060"; CIUDAD = CIUDADES[:11]+"{:04d}0"   # canasta 2024; ciudades 1 a 55

def pide(f, n=3):
    for i in range(n):
        try:
            r = f(); r.raise_for_status(); return r
        except requests.RequestException as e:
            if i == n-1: raise
            time.sleep(4*(i+1))

def nodo(c):
    d = pide(lambda: requests.get(W+"api/inp/datos/Estructura/"+c, headers=UA, timeout=60)).json()
    N = (d.get("data") or {}).get("nodos") or []
    if not d.get("success") or not N: sys.exit(f"INEGI: el nodo {c} no trae series")
    s = {}
    for x in N:   # la primera aparición es la clasificación por objeto del gasto
        k = GEN.get((x["descripcion"] or "").strip())
        if k and x["numeroSerie"] and "por objeto del gasto" in x["tematica"]: s.setdefault(k, x["numeroSerie"])
    if set(s) != set(GEN.values()): sys.exit(f"INEGI: en {c} faltan series: {s}")
    return N[0]["descripcion"], s

def clave(t):
    t = norm(re.sub(r"^\d+\.\s*", "", t)).lower().split(",")[0]
    return "cdmx" if "cd. de mexico" in t else re.sub(r"[^a-z]+", "_", t).strip("_")

def catalogo():
    F = []
    for fr, c in NODOS.items(): F += [("nacional", "Nacional", fr, k, v) for k, v in nodo(c)[1].items()]
    with ThreadPoolExecutor(3) as e:
        for t, s in e.map(nodo, [CIUDAD.format(i) for i in range(1, 56)]): F += [(clave(t), t, "mensual", k, v) for k, v in s.items()]
    d = pd.DataFrame(F, columns="ciudad nombre frecuencia serie numero".split())
    if d.ciudad.nunique() != 56 or d.numero.duplicated().any(): sys.exit(f"catálogo incompleto: {d.ciudad.nunique()} lugares")
    d.to_csv(CAT, index=False); print("catálogo:", len(d), "series de", d.ciudad.nunique()-1, "ciudades y el nacional")

def exporta(num, cuadro):
    f = {"_anioI": "2018", "_anioF": str(datetime.date.today().year), "_orient": "vertical", "_meta": "1", "_tipo": "Niveles", "_info": "Índices", "_formato": "CSV",
         "_series": "e|"+",".join(map(str, num)), "idEstructura": cuadro, "cuadro": cuadro, "cvEstructura": cuadro, "esquema": "INP", "pf": "inp", "titulo": "INPC", "st": ""}
    return pide(lambda: requests.post(W+"indicesdeprecios/Exportacion.aspx?INPtipoExporta=CSV", data=f, headers=UA, timeout=90)).content

def lee(b):
    """CSV del INEGI a filas (número de serie, periodo, valor) y títulos por número de serie."""
    R = list(csv.reader(io.StringIO(b.decode("cp1252")))); h = next((x for x in R if x and x[0] == "Fecha"), None); t = next((x for x in R if x and x[0] == "Título"), None)
    if not h or not t: raise ValueError("el INEGI no devolvió el formato esperado")
    n = [int(x) for x in h[1:] if x.strip()]; F = []
    for x in R[R.index(h)+1:]:
        if x and re.fullmatch(r"([12]Q )?[A-Z][a-z]{2} \d{4}", x[0]): F += [(k, x[0], float(v)) for k, v in zip(n, x[1:]) if re.fullmatch(r"-?\d+(\.\d+)?", v.strip())]
    return F, dict(zip(n, t[1:]))

def lugar(p): q = p.split(); return int(q[-1])*12+MESES.index(q[-2])

def baja():
    c = pd.read_csv(CAT); D.mkdir(exist_ok=True); hoy = datetime.date.today(); gen = {v: k for k, v in GEN.items()}
    P = {"inegi_mensual_nacional.csv": (c[(c.ciudad == "nacional") & (c.frecuencia == "mensual")], NODOS["mensual"]),
         "inegi_quincenal_nacional.csv": (c[c.frecuencia == "quincenal"], NODOS["quincenal"]), "inegi_mensual_ciudades.csv": (c[c.ciudad != "nacional"], CIUDADES)}
    with ThreadPoolExecutor(3) as e: R = dict(zip(P, e.map(lambda p: exporta(p[0].numero.tolist(), p[1]), P.values())))
    for f, (q, _) in P.items():
        F, T = lee(R[f]); q = q.set_index("numero")
        if set(T) != set(q.index): sys.exit(f"INEGI, {f}: pedí {len(q)} series y llegaron {len(T)}")
        for n, z in q.iterrows():
            if not T[n].strip().endswith(gen[z.serie]) or (z.ciudad != "nacional" and z.nombre not in T[n]): sys.exit(f"INEGI: la serie {n} ya no es {z.nombre}, {z.serie}. Corre --catalogo")
        ult = max((p for _, p, _ in F), key=lugar)
        if hoy.year*12+hoy.month-1-lugar(ult) > 3: sys.exit(f"INEGI: {f} se quedó en {ult}. Quizá cambió la canasta: actualiza NODOS y corre --catalogo")
        print("INPC", f, len(q), "series, a", ult)
    for f, x in R.items(): (D/f).write_bytes(x)   # se escribe solo si las tres llegaron completas

if __name__ == "__main__":
    if "--catalogo" in sys.argv or not CAT.exists(): catalogo()
    baja()
