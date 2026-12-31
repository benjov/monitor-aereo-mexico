"""Puntualidad por aerolínea en el AICM (AFAC), horarios asignados del AICM, estados financieros de Volaris (SEC) y precio de la turbosina (IMT).
Son fuentes complementarias: si una no responde, se conserva lo último y el resto del monitor sigue."""
import os, re, io, sys, json, time, html, signal, datetime, requests, openpyxl, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from comun import RAW, aviso
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140 Safari/537.36"}
PUNT = "https://www.gob.mx/afac/acciones-y-programas/aeropuerto-internacional-de-la-ciudad-de-mexico-aicm-280442"
AICM = "https://www.aicm.com.mx/aicm/negocios/slots"
SEC = "https://data.sec.gov/api/xbrl/companyfacts/CIK0001520504.json"
def baja(u, h=UA):
    r = requests.get(u, headers=h, timeout=60); r.raise_for_status(); return r
def guarda(f, c):
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists() or f.read_bytes() != c: f.write_bytes(c); print("nuevo", f.name)

# --- puntualidad
def baja_puntualidad(desde=2018):
    L = {}
    for u, t in re.findall(r'<a[^>]*href="([^"]*cms/uploads/attachment/file/[^"]*)"[^>]*>(.*?)</a>', baja(PUNT).text, re.S):
        if m := re.search(r"AICM\s+(20\d\d)", html.unescape(re.sub("<[^>]+>", "", t))): L[int(m[1])] = u if u[0] == "h" else "https://www.gob.mx"+u
    L = {y: u for y, u in L.items() if y >= desde}; assert len(L) >= 8, "AFAC cambió la página de puntualidad"
    def una(y):
        c = baja(L[y]).content; assert c[:2] == b"PK", f"puntualidad {y}: no es Excel"; guarda(RAW/f"puntualidad/aicm-{y}.xlsx", c)
    with ThreadPoolExecutor(3) as e: list(e.map(una, sorted(L)))
CLAVE = {"VIV": "Viva", "VOI": "Volaris", "AMX": "Aeroméxico", "SLI": "Aeroméxico"}   # SLI es Connect
MED = [("total de operaciones", "ops"), ("% operaciones a tiempo", "a_tiempo"), ("% operaciones con demora imputable", "imputable"), ("% operaciones con demora", "demora"), ("índice de puntualidad", "indice")]
def lee_puntualidad():
    """Una fila por aerolínea y mes. El índice de AFAC solo descuenta las demoras imputables a la aerolínea; `a_tiempo` descuenta todas."""
    o = []
    for f in sorted((RAW/"puntualidad").glob("aicm-*.xlsx")):
        y, e, meses = int(f.stem[-4:]), None, None
        for r in openpyxl.load_workbook(f, data_only=True, read_only=True)["Operación"].iter_rows(values_only=True):
            r = list(r); s = [re.sub(r"\s+", " ", str(x)).strip() if isinstance(x, str) else x for x in r]
            if "IATA" in s: meses = [i for i, x in enumerate(s) if isinstance(x, str) and re.match(r"[A-Z][a-z]{2} ?/", x)][:12]; e = None; continue
            c = next((x for x in s if isinstance(x, str) and re.fullmatch(r"[A-Z0-9]{3}", x)), None)
            if c: e = c
            elif any(isinstance(x, str) and re.match("promedio|empresas", x, re.I) for x in s): e = None
            if e not in CLAVE or not meses: continue
            k = next((m for x in s if isinstance(x, str) for t, m in MED if x.lower().startswith(t)), None)
            if k: o += [(CLAVE[e], e, y, j+1, k, float(r[i])) for j, i in enumerate(meses) if i < len(r) and isinstance(r[i], (int, float))]
    d = pd.DataFrame(o, columns="aerolinea clave anio mes medida valor".split())
    assert not d.duplicated(["clave", "anio", "mes", "medida"]).any(), "renglones repetidos"
    return d.pivot(index=["aerolinea", "clave", "anio", "mes"], columns="medida", values="valor").reset_index().query("ops > 0")

# --- horarios del AICM
def tabla_slots(t):
    f = [[x.strip() for x in re.sub(r"\s+", " ", re.sub("<[^>]+>", "|", r)).split("|") if x.strip()] for r in re.findall(r"<tr.*?</tr>", t, re.S)]; f = [r for r in f if r]
    dias = [x for x in f[0] if re.fullmatch(r"20\d\d-\d\d-\d\d", x)]; assert len(dias) == 7, "cambió la tabla de horarios"
    o = [(d, int(r[0][:2]), int(v)) for r in f[1:] if re.match(r"\d\d:00", r[0]) for d, v in zip(dias, r[2:])]
    tot = next(r for r in f if r[0] == "Total")[1:]; assert len(o) == 168 and all(sum(v for d, _, v in o if d == x) == int(t) for x, t in zip(dias, tot)), "los horarios no suman el total impreso"
    return o
def detalle_slots(t, h):
    """Al dar clic en una hora, el AICM lista cada horario con el código OACI de su aerolínea."""
    f = [[x.strip() for x in re.sub(r"<[^>]+>", "|", r).split("|") if x.strip()] for r in re.findall(r"<tr.*?</tr>", t, re.S)]
    o = [r for r in f if r and re.fullmatch(r"\d\d:\d\d:\d\d", r[0])]
    assert all(len(r) == 3 and int(r[0][:2]) == h and re.fullmatch(r"[A-Z0-9]{2,3}", r[2]) for r in o), "cambió el detalle de horarios"
    return [r[2] for r in o]
def semanas_slots():
    p = [html.unescape(x) for x in dict.fromkeys(re.findall(r'href="(/aicm/negocios/slots/(?:slots-vigentes|actualizacion)[^"]*fechaini=[^"]*)"', baja(AICM).text))]
    hoy = datetime.date.today().isoformat(); p = sorted({x[-10:]: "https://www.aicm.com.mx"+x for x in p if x[-10:] >= hoy}.items())[:4]   # las cuatro semanas siguientes
    assert p, "no hay semanas publicadas hacia adelante"; return p
def baja_slots():
    o = []
    for _, u in semanas_slots(): o += tabla_slots(baja(u).text); time.sleep(1)
    guarda(RAW/"slots/semanas.csv", pd.DataFrame(o, columns=["fecha", "hora", "asignados"]).sort_values(["fecha", "hora"]).to_csv(index=False).encode())
def baja_aerolineas():
    """De quién es cada horario, en una sola semana: son 168 consultas a un sitio lento, así que solo se renueva cada dos semanas."""
    f = RAW/"slots/aerolineas.csv"
    if f.exists() and pd.read_csv(f).fecha.max() >= datetime.date.today().isoformat(): return
    ini, u = semanas_slots()[-2:][0]; T = {(d, h): v for d, h, v in tabla_slots(baja(u).text)}; dias = sorted({d for d, _ in T}); assert dias[0] == ini
    def una(k):
        i, h = k; q = detalle_slots(baja(u.replace("periodo=0", f"periodo=0&dia={i+1}&hora={h}")).text, h); time.sleep(.3)
        assert len(q) == T[dias[i], h], f"el detalle de {dias[i]} {h} h trae {len(q)} horarios y la tabla {T[dias[i], h]}"
        return [(dias[i], h, a) for a in q]
    with ThreadPoolExecutor(3) as e: A = [x for r in e.map(una, [(i, h) for i in range(7) for h in range(24) if T[dias[i], h]]) for x in r]
    guarda(RAW/"slots/aerolineas_tabla.csv", pd.DataFrame([(d, h, v) for (d, h), v in sorted(T.items())], columns=["fecha", "hora", "asignados"]).to_csv(index=False).encode())   # la tabla de esa misma consulta: después puede cambiar
    guarda(f, pd.DataFrame(A, columns=["fecha", "hora", "aerolinea"]).value_counts().rename("asignados").reset_index().sort_values(["fecha", "hora", "aerolinea"]).to_csv(index=False).encode())

# --- Volaris ante la SEC
TAGS = {"ingresos": "RevenueFromRenderingOfTransportServices", "pasaje": "RevenueFromRenderingOfPassengerTransportServices", "combustible": "FuelExpense", "operacion": "ProfitLossFromOperatingActivities", "neta": "ProfitLoss"}
def baja_sec():
    c = baja(SEC, {"User-Agent": "monitor-aereo/1.0"}).content; json.loads(c); guarda(RAW/"sec/volaris.json", c)
def lee_sec():
    """Años completos del informe 20-F. Si un año aparece en varios informes, vale el más reciente."""
    h = json.loads((RAW/"sec/volaris.json").read_bytes())["facts"]["ifrs-full"]; o = {}
    for n, t in TAGS.items():
        for x in sorted(h[t]["units"]["USD"], key=lambda x: x["filed"]):
            if x["form"].startswith("20-F") and x.get("start", "")[5:] == "01-01" and x["end"][5:] == "12-31" and x["start"][:4] == x["end"][:4]: o[(int(x["end"][:4]), n)] = x["val"]/1e6
    return pd.Series(o).unstack().rename_axis("anio").reset_index()

# --- turbosina: el IMT publica el promedio mensual en una nota; aquí se acumulan
IMT = "https://www.gob.mx"
def baja_turbosina():
    f = RAW/"imt/turbosina.csv"; v = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["anio", "mes", "precio", "url"])
    pag = lambda p: baja(f"{IMT}/imt/archivo/articulos?order=DESC&page={p}").text.replace("\\/", "/")
    with ThreadPoolExecutor(4) as e: L = "".join(e.map(pag, range(1, 5 if len(v) else 23)))
    L = [IMT+a for a in dict.fromkeys(re.findall(r'(/imt/(?:es/)?articulos/[^"?\\]+)', L)) if re.search("turbos|aere|carga|pasajer|flujo", a)]; assert L, "el IMT cambió su lista de notas"
    L = [u for u in L if u.rsplit("/", 1)[1] not in {x.rsplit("/", 1)[1] for x in v.url}]
    def una(u):
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", baja(u).text, flags=re.S)))
        m = re.search(r"litro de turbosina,? durante (\w+) de (20\d\d),? fue de ([\d.]+) pesos", t); return m and dict(anio=int(m[2]), mes=MESN.index(m[1].lower())+1, precio=float(m[3].rstrip(".")), url=u)
    with ThreadPoolExecutor(4) as e: n = [x for x in e.map(una, L) if x]
    d = pd.concat([v, pd.DataFrame(n, columns=v.columns)]) if n else v
    assert not d.duplicated(["anio", "mes"]).any() and d.precio.between(3, 60).all(), "dos notas del IMT dan el mismo mes o hay un precio imposible"
    guarda(f, d.sort_values(["anio", "mes"]).to_csv(index=False).encode())
MESN = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
LIMITE = 480   # segundos: un sitio lento no debe agotar el tiempo de la corrida automática
def corta(*_): aviso(f"operacion.py rebasó {LIMITE//60} minutos; se conserva lo anterior de lo que faltaba"); os._exit(0)
if __name__ == "__main__":
    signal.signal(signal.SIGALRM, corta); signal.alarm(LIMITE)
    for f in (baja_puntualidad, baja_slots, baja_aerolineas, baja_sec, baja_turbosina):
        try: f(); print(f.__name__, "ok")
        except Exception as e: aviso(f.__name__, "no respondió; se conserva lo anterior:", type(e).__name__, str(e)[:120])
