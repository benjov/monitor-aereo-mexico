"""Rutas que Viva y Volaris anuncian en sus propios sitios. Sirve para contrastar las listas de Wikipedia.
1. `mapas()`: el mapa del sitio (sitemap.xml), que cada aerolínea publica para robots, trae una página por ruta que vende.
2. `paginas()`: abre la página de cada ruta y cuenta las ofertas del recuadro destacado. NO guarda precios. Ese recuadro puede estar vacío aunque haya vuelos: no sirve como evidencia.
Límite: también venden conexiones, así que aparecer aquí no prueba que el vuelo sea directo. Sus robots.txt permiten estas páginas; no se tocan reservaciones.
Uso: python sitios.py            solo mapas (lo corre actualizar.sh)
     python sitios.py --paginas  además revisa página por página (a mano; unos minutos)"""
import re, sys, json, time, datetime, unicodedata, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from comun import RAW, PROC, CONF, aviso
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140 Safari/537.36"}
MAPA = {"VB": "https://www.vivaaerobus.com/es-mx/sitemap.xml", "Y4": "https://www.volaris.com/es-mx/sitemap.xml"}
D = RAW/"sitios"
def baja(u):
    r = requests.get(u, headers=UA, timeout=45); r.raise_for_status(); r.encoding = "utf-8"; return r.text
D.mkdir(parents=True, exist_ok=True)
def mapas():
    ia = pd.read_csv(CONF/"ciudades_sitios.csv").set_index("nombre_en_url").iata; o = []
    for c, u in MAPA.items():
        L = re.findall(r"<loc>\s*([^<\s]*/vuelos-desde-[^<\s]+)", baja(u)); assert len(L) > 300, f"{c}: cambió el mapa del sitio"
        for x in L:
            p = unicodedata.normalize("NFKD", x.split("/vuelos-desde-")[1]).encode("ascii", "ignore").decode().split("-a-", 1)
            if len(p) == 2 and p[0] in ia and p[1] in ia and ia[p[0]] != ia[p[1]]: o.append((c, "-".join(sorted((ia[p[0]], ia[p[1]]))), ia[p[0]], x))
    d = pd.DataFrame(o, columns=["aerolinea", "par", "origen", "url"]).sort_values(["aerolinea", "par", "origen"]).drop_duplicates(["aerolinea", "par", "origen"])
    n = d.groupby("aerolinea").par.nunique(); assert (n > 150).all(), f"muy pocas rutas nacionales: {n.to_dict()}"
    d.to_csv(D/"rutas.csv", index=False); print("rutas nacionales anunciadas:", n.to_dict()); return d
def aerus():
    """Aerus publica su lista completa de rutas directas."""
    r = sorted({"-".join(sorted(k)) for k in re.findall(r"/ruta-([a-z]{3})-([a-z]{3})/", baja("https://flyaerus.com/rutas/"))}); assert len(r) >= 5, "Aerus cambió su lista"
    pd.DataFrame(dict(par=[x.upper() for x in r])).to_csv(D/"aerus.csv", index=False); print("rutas de Aerus:", len(r))
def una(x):
    """Cuenta las ofertas de la ruta exacta en los datos de la página, en cualquiera de los dos sentidos."""
    t = baja(x.url); a, b = x.origen, next(i for i in x.par.split("-") if i != x.origen); time.sleep(.5)
    f = re.findall(r'"originAirportCode":"([A-Z]{3})","destinationAirportCode":"([A-Z]{3})","formattedTravelClass"', t)
    return dict(aerolinea=x.aerolinea, par=x.par, url=x.url, ofertas=sum(set(k) == {a, b} for k in f), consulta=datetime.date.today().isoformat())
def paginas(d):
    act = {x["p"] for x in json.load(open(PROC/"indicadores.json"))["rutas"]}   # solo rutas con vuelos directos según AFAC
    q = d[d.par.isin(act)].drop_duplicates(["aerolinea", "par"])
    with ThreadPoolExecutor(3) as e: R = list(e.map(una, q.itertuples()))
    pd.DataFrame(R).to_csv(D/"paginas.csv", index=False); print("páginas revisadas:", len(R))
if __name__ == "__main__":
    try: aerus()
    except Exception as e: aviso("rutas de Aerus: se conserva lo anterior:", type(e).__name__, str(e)[:120])
    try: d = mapas()
    except Exception as e: aviso("mapas de sitio: se conserva lo anterior:", type(e).__name__, str(e)[:120]); sys.exit(0)
    if "--paginas" in sys.argv: paginas(d)
