"""Presencia de aerolíneas por ruta doméstica: listas de destinos de Wikipedia (en).
TAMIZAJE: dice quién vuela, no cuánto. Se cruza después contra rutas activas en AFAC."""
import re, time, requests
import pandas as pd
from comun import RAW, PROC
def main():
    g = pd.read_csv(RAW/"geo/airports.csv"); g = g[(g.iso_country=="MX") & g.iata_code.notna() & g.wikipedia_link.notna() & g.type.isin(["large_airport","medium_airport","small_airport"])]
    s = requests.Session(); s.headers["User-Agent"] = "monitor-aereo-etl/1.0"
    def api(**k):
        for i in range(5):
            r = s.get("https://en.wikipedia.org/w/api.php", params=dict(action="query", redirects=1, format="json", formatversion=2, **k), timeout=40)
            if r.ok and r.headers.get("content-type","").startswith("application/json"): return r.json()["query"]
            time.sleep(min(20, int(r.headers.get("retry-after", 3*(i+1)))))
        raise SystemExit("Wikipedia no respondió; reintentar más tarde")
    from urllib.parse import unquote
    tit = {i: unquote(l.split("/wiki/")[-1]).replace("_"," ") for i, l in zip(g.iata_code, g.wikipedia_link)}
    P, tl = {}, sorted(set(tit.values()))
    for i in range(0, len(tl), 25):
        q = api(titles="|".join(tl[i:i+25]), prop="revisions", rvprop="content|ids", rvslots="main")
        m = {n["from"]: n["to"] for n in q.get("normalized", [])}; r = {n["from"]: n["to"] for n in q.get("redirects", [])}
        pg = {x["title"]: x for x in q["pages"] if x.get("revisions")}
        for ia, t in tit.items():
            x = m.get(t, t); x = r.get(x, x)
            if t in tl[i:i+25] and x in pg: P[ia] = (x, pg[x]["revisions"][0]["slots"]["main"]["content"], pg[x]["revisions"][0]["revid"])
    canon = {v[0]: k for k, v in P.items()}; canon.update({t: k for k, t in tit.items()})
    links = set(); filas = []
    for ia, (t, w, rev) in P.items():
        for m in re.finditer(r"\{\{\s*Airport[- ]dest[- ]?(?:ination)?[- ]?list", w, re.I):
            d, i = 0, m.start()
            while i < len(w):
                if w[i:i+2] == "{{": d += 1; i += 2; continue
                if w[i:i+2] == "}}":
                    d -= 1; i += 2
                    if not d: break
                    continue
                i += 1
            b = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", w[m.start():i], flags=re.S)
            b = b.rstrip()[:-2]   # sin el cierre }} de la plantilla: si no, se pierde la última aerolínea (Volaris)
            pasado = w[max(0, m.start()-400):m.start()].lower().rsplit("==", 2)[-2:]
            if any("cargo" in x for x in pasado): continue
            for fila in re.split(r"\n\s*\|\s*(?!\s*\|)", b)[1:]:
                p = re.split(r"\|(?![^\[]*\]\])(?![^{]*\}\})", fila, maxsplit=1)
                if len(p) < 2: continue
                al = re.findall(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", p[0]); al = al[0] if al else re.sub(r"[{}]","",p[0]).strip()
                activos = re.split(r"'''\s*(?:Begins|Future|Resumes)", p[1])[0]
                for l in re.findall(r"\[\[([^|\]#]+)", activos): filas.append((ia, al, l.strip().replace("_"," "), rev)); links.add(l.strip())
    falt = [l for l in links if l not in canon]
    for i in range(0, len(falt), 50):   # resuelve redirecciones
        q = api(titles="|".join(falt[i:i+50]))
        mapa = {n["from"]: n["to"] for n in q.get("normalized", [])}; red = {n["from"]: n["to"] for n in q.get("redirects", [])}
        for l in falt[i:i+50]:
            x = mapa.get(l, l); x = red.get(x, x)
            if x in canon: canon[l] = canon[x]
    d = pd.DataFrame(filas, columns=["origen","aerolinea","enlace","rev"]); d["destino"] = d.enlace.map(canon)
    d = d[d.destino.notna() & (d.destino != d.origen)].drop(columns="enlace").drop_duplicates()
    d.to_csv(PROC/"presencia.csv", index=False)
    d["par"] = [min(a,b)+"-"+max(a,b) for a, b in zip(d.origen, d.destino)]
    print("páginas", len(P), "filas", len(d)); print(d.groupby("aerolinea").par.nunique().sort_values(ascending=False).head(12))
if __name__ == "__main__": main()
