"""Baja el último corte de AFAC y el año en curso de T-100. Archiva en previos/ el corte anterior del mismo año."""
import re, sys, html, io, zipfile, datetime, requests
from comun import RAW
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140 Safari/537.36"}
B = "https://www.gob.mx/afac/acciones-y-programas/"
def afac():
    D = RAW/"afac"; (D/"previos").mkdir(exist_ok=True)
    pag = "".join(requests.get(B+p, headers=UA, timeout=40).text for p in ("estadisticas-280404","reporte-extraordinario-aerolineas-nacionales-de-pasajeros-280534"))
    L = [u for u in dict.fromkeys(re.findall(r'https://www\.gob\.mx/cms/uploads/attachment/file/\d+/[^"]+', pag)) if re.search(r"/(sase-|resumen-|producto-aeropuertos-2006|reanp-)", u)]
    if len(L) != 4: sys.exit(f"AFAC cambió la página: esperaba 4 archivos y encontré {len(L)}: {L}")
    for u in L:
        n = u.rsplit("/", 1)[1]
        if (D/n).exists(): print("ya estaba", n); continue
        c = requests.get(u, headers=UA, timeout=120).content
        if c[:2] != b"PK" and c[:4] != b"%PDF": sys.exit(f"{n}: no es Excel ni PDF")
        pre, y = n.split("-")[0], re.search(r"20\d\d(?=-\d{8}|-\w+-\d{8})", n)
        for v in D.glob(pre+"-*"):
            if pre in ("producto","reanp") or (y and y.group() in v.name.rsplit("-", 1)[0]): v.rename(D/"previos"/v.name)
        (D/n).write_bytes(c); print("nuevo", n)
def t100(y):
    U = "https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FJE&QO_fu146_anzr=Nv4%20Pn44vr45"
    s = requests.Session(); s.headers.update(UA); t = s.get(U, timeout=50).text; d = {}
    for g in re.findall(r'<input[^>]*type="hidden"[^>]*>', t):
        n, v = re.search(r'name="(__[^"]*)"', g), re.search(r'value="([^"]*)"', g)
        if n: d[n.group(1)] = html.unescape(v.group(1)) if v else ""
    d |= {k: "on" for k in "DEPARTURES_SCHEDULED DEPARTURES_PERFORMED SEATS PASSENGERS FREIGHT DISTANCE UNIQUE_CARRIER UNIQUE_CARRIER_NAME ORIGIN ORIGIN_CITY_NAME ORIGIN_COUNTRY DEST DEST_CITY_NAME DEST_COUNTRY YEAR MONTH CLASS".split()}
    c = s.post(U, data=d | dict(cboGeography="All", cboYear=str(y), cboPeriod="All", btnDownload="Download"), timeout=120).content
    if c[:2] != b"PK": print("T-100", y, "sin archivo; se conserva el anterior"); return
    z = zipfile.ZipFile(io.BytesIO(c)); (RAW/f"t100/t100_{y}.csv").write_bytes(z.read(next(n for n in z.namelist() if n.endswith(".csv")))); print("T-100", y, "ok")
if __name__ == "__main__":
    afac(); h = datetime.date.today().year
    for y in (h-1, h): t100(y)   # una por una: el servidor falla con peticiones simultáneas
