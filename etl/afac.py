"""AFAC -> CSV largos: aeropuertos (2006+), pares de ciudades y aerolíneas (2018+)."""
import re, zipfile, sys
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
import openpyxl, pandas as pd
from comun import RAW, PROC, norm, num
D = RAW/"afac"
anio = lambda p: int(re.search(r"20\d\d|(?<=dic-)\d\d", p.name).group()) % 2000 + 2000

def aeropuertos():
    """El Excel solo muestra una tabla dinámica; la base completa vive en su caché."""
    f = sorted(D.glob("producto-aeropuertos-2006*.xlsx"))[-1]
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(f) as z:
        de = ET.fromstring(z.read("xl/pivotCache/pivotCacheDefinition1.xml"))
        re_ = ET.fromstring(z.read("xl/pivotCache/pivotCacheRecords1.xml"))
    campos = [(c.get("name"), [i.get("v") for i in (c.find(ns+"sharedItems") if c.find(ns+"sharedItems") is not None else [])])
              for c in de.iter(ns+"cacheField")]
    filas = [[campos[j][1][int(c.get("v"))] if c.tag == ns+"x" else c.get("v") for j, c in enumerate(r)] for r in re_]
    d = pd.DataFrame(filas).iloc[:, :17]
    d.columns = ["medida","tipo","anio","grupo","aeropuerto"]+list(range(1, 13))
    d = d.melt(id_vars=["medida","tipo","anio","grupo","aeropuerto"], var_name="mes", value_name="valor")
    d["medida"] = d.medida.str.split("/").str[0].str.strip().str.lower()
    d["tipo"] = d.tipo.str[:3].map({"NAC":"nac","INT":"int"})
    d["grupo"] = d.grupo.str.split("/").str[0].str.strip()
    d["aeropuerto"] = d.aeropuerto.map(norm); d["valor"] = d.valor.map(num); d["anio"] = d.anio.astype(int)
    d.to_csv(PROC/"aeropuertos.csv", index=False); return len(d)

def rutas(f):
    y, out = anio(f), []
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    for hoja, tipo, serv in [("REG NAC","nac","reg"),("REG INT","int","reg")]:
        cab = None
        for r in wb[hoja].iter_rows(values_only=True):
            if cab is None:
                if r and any(str(c).startswith("ORIGEN") for c in r if c):
                    t = [str(c or "") for c in r]
                    o = next(i for i, c in enumerate(t) if c.startswith("ORIGEN")); de = next(i for i, c in enumerate(t) if c.startswith("DESTINO"))
                    ene = [i for i, c in enumerate(t) if c.startswith("Ene")]
                    po = next((i for i, c in enumerate(t) if "PAÍS ORIGEN" in c.upper()), None)
                    pd_ = next((i for i, c in enumerate(t) if "PAÍS DESTINO" in c.upper()), None); cab = True
                continue
            if not r[o] or not r[de] or "TOTAL" in norm(r[o]) : continue
            for m in range(12):
                v, p, c = (num(r[i+m]) for i in ene[:3])
                if v or p or c: out.append((y, m+1, tipo, norm(r[o]), norm(r[de]), norm(r[po]) if po is not None else "", norm(r[pd_]) if pd_ is not None else "", v, p, c))
    return out

def aerolineas(f):
    y, out = anio(f), []
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    for hoja, med in [("PAXREG","pasajeros"),("VLOSREG","vuelos"),("CARGREG","carga")]:
        origen, tipo = "mex", "nac"
        for r in wb[hoja].iter_rows(values_only=True):
            a = norm(r[0] or "")
            if a.startswith("EMPRESAS"): origen = "mex" if "NACIONALES" in a else "ext"
            elif a.startswith("EN SERVICIO"): tipo = "int" if "INTERNACIONAL" in a else "nac"
            elif a and origen and tipo and not a.startswith(("TOTAL","T O T","E M P","FUENTE","*","INCLUYE","NOTA")):
                for m in range(12):
                    v = num(r[m+1])
                    if v: out.append((y, m+1, med, origen, tipo, str(r[0]).strip(), v))
    return out

def main():
    PROC.mkdir(exist_ok=True)
    with ProcessPoolExecutor(6) as ex:
        fa = ex.submit(aeropuertos)
        R = list(ex.map(rutas, sorted(D.glob("sase-*.xlsx")))); A = list(ex.map(aerolineas, sorted(D.glob("resumen-*.xlsx"))))
    r = pd.DataFrame([x for l in R for x in l], columns="anio mes tipo origen destino pais_o pais_d vuelos pasajeros carga".split())
    a = pd.DataFrame([x for l in A for x in l], columns="anio mes medida origen tipo aerolinea valor".split())
    r.to_csv(PROC/"rutas.csv", index=False); a.to_csv(PROC/"aerolineas.csv", index=False)
    print("aeropuertos", fa.result(), "rutas", len(r), "aerolineas", len(a))
    print(r.groupby(["anio","tipo"]).pasajeros.sum().unstack()); print(a[a.medida=="pasajeros"].groupby(["anio","origen","tipo"]).valor.sum().unstack([1,2]))

if __name__ == "__main__": main()
