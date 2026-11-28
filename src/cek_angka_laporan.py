import pandas as pd

rek = pd.read_csv("data/gold/tabel_rekonsiliasi.csv")
nas = pd.read_csv("data/gold/tabel_nasional_periode_x_seri.csv")

print("== per pasangan ==")
for (u, p), g in rek.groupby(["seri_utama", "pembanding"], sort=False):
    b = g[g["status"] == "berpasangan"]
    w = b[(b["periode"] >= 2015) & (b["periode"] <= 2021)]
    print(u, "vs", p)
    print("  baris:", len(g), "| berpasangan:", len(b), "| dalam jendela 2015-2021:", len(w))
    print("  hanya_utama:", g.loc[g["status"] == "hanya_utama", "periode"].tolist())
    print("  hanya_pembanding:", g.loc[g["status"] == "hanya_pembanding", "periode"].tolist())
    print("  selisih min/median/maks:", round(b["selisih"].min(), 3),
          round(b["selisih"].median(), 3), round(b["selisih"].max(), 3))
    for k, h in b.groupby("kategori"):
        print("   ", k, len(h), "baris, periode", int(h["periode"].min()), "-", int(h["periode"].max()),
              "| selisih", round(h["selisih"].min(), 3), "s/d", round(h["selisih"].max(), 3),
              "| rasio", h["rasio"].min(), "s/d", h["rasio"].max())

p = rek[rek["status"] == "berpasangan"]
print("\n== total ==")
print("baris:", len(rek), "| pasangan:", len(p), "| selisih_median:", round(p["selisih"].median(), 3))
print(p.groupby("kategori").size().to_string())
print(p.groupby("status_penjelasan").size().to_string())

print("\n== WDI vs WHO malaria (tabel nasional) ==")
n = nas[["periode", "MALARIA_EST_INCIDENCE", "SH.MLR.INCD.P3"]].dropna().copy()
n["sama_setelah_dibulatkan"] = (n["MALARIA_EST_INCIDENCE"] - n["SH.MLR.INCD.P3"]).abs() <= 0.005 + 1e-9
n["rasio_wdi_per_who"] = (n["SH.MLR.INCD.P3"] / n["MALARIA_EST_INCIDENCE"]).round(3)
print(n.to_string(index=False))