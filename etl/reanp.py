"""Reporte Extraordinario AFAC (PDF): ASK, factor de ocupación, flota y rutas por aerolínea.
Las cifras son etiquetas de gráfica sin año; se asignan a 2025/2026 con la variación % impresa y se validan."""
import re, subprocess, html
import pandas as pd
from comun import RAW, PROC, MESES
PLOTS = ["vuelos","pasajeros_miles","ask_millones","plf","flota","rutas","aeropuertos"]
def palabras(f, p):
    t = subprocess.run(["pdftotext","-f",str(p),"-l",str(p),"-bbox",str(f),"-"], capture_output=True, text=True).stdout
    return [((float(a)+float(c))/2, float(b), html.unescape(w)) for a,b,c,w in re.findall(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="[\d.]+">([^<]*)<', t)]
def pagina(f, p, aer, tipo):
    W, out, malos = palabras(f, p), [], []
    ejes = sorted([(round(y/20), x, y, w) for x, y, w in W if w in MESES])
    filas = sorted({e[0] for e in ejes})
    for fi in filas:
        e = [q for q in ejes if q[0] == fi]
        for k in range(len(e)//12):
            sub = e[12*k:12*k+12]; i = k if fi == filas[0] else 4+k; med = PLOTS[i]
            x0, x1, y1 = sub[0][1]-14, sub[11][1]+14, sub[0][2]; y0 = 122 if i < 4 else 335
            cols = {m: [] for m in range(12)}; pct = {m: [] for m in range(12)}
            for x, y, w in W:
                if not (x0 <= x <= x1 and y0 <= y < y1-1): continue
                toks = re.findall(r"[▲▼][\d.]+%", w) or [w]; n = len(toks)
                for j, t in enumerate(toks):
                    xx = x + (j-(n-1)/2)*18; m = min(range(12), key=lambda q: abs(sub[q][1]-xx))
                    if re.fullmatch(r"[▲▼][\d.]+%", t): pct[m].append(float(t[1:-1])*(1 if t[0]=="▲" else -1))
                    elif re.fullmatch(r"[\d,]+(\.\d+)?%?", t): cols[m].append(float(t.strip("%").replace(",","")))
            dif = (lambda a,b: a-b) if med == "plf" else (lambda a,b: 100*(a/b-1))
            tol = .35 if med == "plf" else .12
            for m in range(12):   # etiqueta corrida: conserva el par que reproduce la variación y pasa la sobrante al mes vecino
                if len(cols[m]) == 3 and len(pct[m]) == 1:
                    ok = [k for k in range(3) for a, b in [[x for j, x in enumerate(cols[m]) if j != k]] if min(abs(dif(a,b)-pct[m][0]), abs(dif(b,a)-pct[m][0])) <= tol]
                    vec = [n for n in (m-1, m+1) if 0 <= n < 12 and len(cols[n]) == 1 and pct[n]]
                    if len(ok) == 1 and len(vec) == 1: cols[vec[0]].append(cols[m].pop(ok[0]))
            for m in range(12):
                v, q = cols[m], pct[m]
                if len(v) == 1 and not q: out.append((aer,tipo,med,2025,m+1,v[0])); continue
                if len(v) != 2 or len(q) != 1: malos.append((aer,tipo,med,m+1,v,q)); continue
                a, b = min((v, v[::-1]), key=lambda s: abs(dif(*s)-q[0]))
                if abs(dif(a,b)-q[0]) > tol: malos.append((aer,tipo,med,m+1,v,q)); continue
                out += [(aer,tipo,med,2026,m+1,a),(aer,tipo,med,2025,m+1,b)]
    return out, malos
def main():
    f = sorted((RAW/"afac").glob("reanp-*.pdf"))[-1]; O, M = [], []
    for p, a, t in [(3,"Aeroméxico","nac"),(4,"Aeroméxico Connect","nac"),(8,"Mexicana","nac"),(10,"Viva","nac"),(11,"Volaris","nac"),(12,"Total","nac"),(14,"Aeroméxico","int"),(17,"Viva","int"),(18,"Volaris","int"),(19,"Total","int")]:
        o, m = pagina(f, p, a, t); O += o; M += m
    pd.DataFrame(O, columns="aerolinea tipo medida anio mes valor".split()).to_csv(PROC/"reanp.csv", index=False)
    print("ok", len(O), "sin asignar", len(M)); [print(" ", m) for m in M if m[0] in ("Viva","Volaris")]

if __name__ == "__main__": main()
