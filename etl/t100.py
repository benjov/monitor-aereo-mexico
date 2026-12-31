"""BTS T-100 internacional -> México–EE.UU. por aeropuerto-par y aerolínea."""
import pandas as pd
from comun import RAW, PROC
# Regionales que vuelan para una sola marca; las que vuelan para varias se asignan por el hub en EE.UU.
FIJAS = {"MQ":"AA","OH":"AA","PT":"AA","YV":"UA","C5":"UA","G7":"UA","9E":"DL","5D":"AM","QX":"AS"}
HUB = {"AA":{"DFW","PHX","MIA","CLT","PHL"},"UA":{"IAH","DEN","SFO","ORD","EWR","IAD"},"DL":{"ATL","DTW","SLC","MSP","JFK","LAX"},"AS":{"SEA","PDX","SAN"}}
def marca(c, us):
    if c in FIJAS: return FIJAS[c]
    if c in ("OO","YX"): return next((m for m, h in HUB.items() if us in h), "OTRAS-REG")
    return c
def main():
    L = []
    for f in sorted((RAW/"t100").glob("t100_*.csv")):
        d = pd.read_csv(f); d = d[((d.ORIGIN_COUNTRY=="MX")&(d.DEST_COUNTRY=="US"))|((d.ORIGIN_COUNTRY=="US")&(d.DEST_COUNTRY=="MX"))]
        L.append(d[d.CLASS=="F"])
    d = pd.concat(L); mx = d.ORIGIN_COUNTRY=="MX"
    d["mx"] = d.ORIGIN.where(mx, d.DEST); d["us"] = d.DEST.where(mx, d.ORIGIN); d["us_ciudad"] = d.DEST_CITY_NAME.where(mx, d.ORIGIN_CITY_NAME)
    d["marca"] = [marca(c,u) for c,u in zip(d.UNIQUE_CARRIER, d.us)]
    g = d.groupby(["YEAR","MONTH","mx","us","us_ciudad","marca"], as_index=False)[["DEPARTURES_PERFORMED","SEATS","PASSENGERS"]].sum()
    g.columns = ["anio","mes","mx","us","us_ciudad","marca","vuelos","asientos","pasajeros"]
    g[g.pasajeros>0].to_csv(PROC/"t100_mx_us.csv", index=False)
    print(len(g)); print(g.groupby("anio")[["asientos","pasajeros"]].sum(), g[g.anio==2026].mes.max()); print(g[g.anio==2026].groupby("marca").pasajeros.sum().sort_values(ascending=False).head(18)); print(d[d.UNIQUE_CARRIER.isin(["OO","YX"])].groupby(["UNIQUE_CARRIER","us"]).PASSENGERS.sum().sort_values(ascending=False).head(14))

if __name__ == "__main__": main()
