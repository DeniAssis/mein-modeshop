#!/usr/bin/env python3
"""
Erzeugt SYNTHETISCHE Daten für einen fiktiven Mode-Webshop (01.01.2025 bis 30.11.2026).
Alle Daten sind erfunden. Aufruf:  python3 modeshop_daten_generieren.py [ausgabeordner]
Benötigt: numpy, pandas
"""
import os
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd

SEED = 42
OUT = sys.argv[1] if len(sys.argv) > 1 else "modeshop_csv"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(SEED)

START, END = date(2025, 1, 1), date(2026, 11, 30)
dates = pd.date_range(START, END, freq="D")
n = len(dates)

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]

# ---------------------------------------------------------------- Wetter
doy = dates.dayofyear.values
noise = pd.Series(rng.normal(0, 3.6, n)).rolling(3, min_periods=1).mean().values
temp = np.round(9.5 + 10.5 * np.sin(2 * np.pi * (doy - 110) / 365) + noise, 1)
precip = np.round(rng.gamma(0.7, 3.2, n) * (rng.random(n) < 0.45), 1)
wetter = pd.DataFrame({"Datum": dates.date, "Temp_Mittel_C": temp, "Niederschlag_mm": precip})
temp_by_date = dict(zip(dates.date, temp))


# ---------------------------------------------------------------- Kalender
def last_friday_november(year):
    d = date(year, 11, 30)
    while d.weekday() != 4:
        d -= timedelta(days=1)
    return d


BF = {last_friday_november(2025), last_friday_november(2026)}


def aktion(d):
    for b in BF:
        if b - timedelta(days=3) <= d <= b + timedelta(days=3):
            return "Black-Friday-Woche"
    if d.month == 12 and d.day <= 20:
        return "Weihnachtsgeschäft"
    if d.month == 1 and d.day >= 2:
        return "Winter-Sale"
    if d.month == 7:
        return "Sommer-Sale"
    return "Keine"


def jahreszeit(m):
    return ("Winter" if m in (12, 1, 2) else "Frühling" if m in (3, 4, 5)
            else "Sommer" if m in (6, 7, 8) else "Herbst")


dim_datum = pd.DataFrame({
    "Datum": dates.date,
    "Jahr": dates.year,
    "Quartal": dates.quarter,
    "Monat_Nr": dates.month,
    "Monat": [MONATE[m - 1] for m in dates.month],
    "Kalenderwoche": dates.isocalendar().week.values,
    "Wochentag_Nr": dates.weekday + 1,
    "Wochentag": [WOCHENTAGE[w] for w in dates.weekday],
    "Ist_Wochenende": (dates.weekday >= 5).astype(int),
    "Jahreszeit": [jahreszeit(m) for m in dates.month],
    "Aktion": [aktion(d) for d in dates.date],
})

# ---------------------------------------------------------------- Kanäle
dim_kanal = pd.DataFrame({
    "KanalID": [1, 2, 3, 4, 5, 6],
    "Kanal": ["Organische Suche", "Direkt", "Newsletter", "Google Ads", "Meta Ads", "Criteo Retargeting"],
    "Kanaltyp": ["Organisch", "Organisch", "CRM", "Bezahlt", "Bezahlt", "Bezahlt"],
    "Datenquelle": ["Google Analytics 4", "Google Analytics 4", "CRM (Dynamics 365)",
                    "Google Ads", "Meta Ads", "Criteo"],
})
share = np.array([0.30, 0.18, 0.12, 0.15, 0.15, 0.10])
conv = np.array([0.024, 0.035, 0.042, 0.028, 0.014, 0.018])
cps = np.array([0.0, 0.0, 0.02, 0.55, 0.45, 0.50])  # Kosten pro Session

# ---------------------------------------------------------------- Traffic / Funnel
wd_factor = {0: 1.05, 1: 1.00, 2: 0.95, 3: 0.95, 4: 0.95, 5: 1.00, 6: 1.15}
rows = []
for i, d in enumerate(dates.date):
    a = aktion(d)
    f = wd_factor[d.weekday()] * (1 + 0.12 * i / 365)
    cf = 1.0
    if d in BF:
        f *= 2.6
        cf = 1.3
    elif a == "Black-Friday-Woche":
        f *= 1.7
        cf = 1.25
    elif a == "Weihnachtsgeschäft":
        f *= 1.35
        cf = 1.1
    elif d.month == 12 and d.day > 20:
        f *= 0.7
    elif a in ("Winter-Sale", "Sommer-Sale"):
        f *= 1.2
        cf = 1.15
    for k in range(6):
        ch_f = 1.0
        if k == 2:  # Newsletter-Versand dienstags und donnerstags
            ch_f = 2.0 if d.weekday() in (1, 3) else 0.5
        lam = 1900 * share[k] * f * ch_f * rng.lognormal(0, 0.08)
        sessions = int(rng.poisson(lam))
        orders = int(rng.binomial(sessions, min(conv[k] * cf, 0.2)))
        checkouts = int(round(orders / rng.uniform(0.62, 0.72)))
        carts = int(round(checkouts / rng.uniform(0.50, 0.60)))
        views = int(round(sessions * rng.uniform(0.58, 0.66)))
        cost = round(sessions * cps[k] * rng.normal(1, 0.08), 2)
        rows.append((d, k + 1, sessions, views, carts, checkouts, orders, cost))
traffic = pd.DataFrame(rows, columns=["Datum", "KanalID", "Sessions", "Produktansichten",
                                      "Warenkoerbe", "Checkouts", "Bestellungen", "Werbekosten_EUR"])

# ---------------------------------------------------------------- Produkte
COLORS = ["Schwarz", "Marine", "Beige", "Rot", "Grau", "Olivgrün", "Creme", "Bordeaux"]
PRICE = {"Socken": (12, 25), "Strumpfhosen": (18, 35), "Strickwaren": (69, 189),
         "Leichte Oberteile": (39, 99), "Accessoires": (29, 79), "Basics": (19, 59)}
RETURN_RATE = {"Socken": 0.04, "Strumpfhosen": 0.08, "Strickwaren": 0.26,
               "Leichte Oberteile": 0.33, "Accessoires": 0.09, "Basics": 0.12}
COLL = {
    "HW24": ("Herbst/Winter", date(2024, 8, 15), date(2025, 1, 2), date(2025, 3, 31)),
    "FS25": ("Frühjahr/Sommer", date(2025, 2, 1), date(2025, 7, 1), date(2025, 9, 30)),
    "HW25": ("Herbst/Winter", date(2025, 8, 15), date(2026, 1, 5), date(2026, 3, 31)),
    "FS26": ("Frühjahr/Sommer", date(2026, 2, 1), date(2026, 7, 1), date(2026, 9, 30)),
    "HW26": ("Herbst/Winter", date(2026, 8, 15), date(2027, 1, 5), date(2027, 3, 31)),
    "Basics": ("Ganzjahr", date(2024, 1, 1), None, date(2027, 12, 31)),
}
LAYOUT = {
    "Herbst/Winter": [("Socken", 10, ["Wollsocke", "Kuschelsocke", "Thermosocke", "Merinosocke"]),
                      ("Strumpfhosen", 10, ["Thermostrumpfhose", "Wollstrumpfhose", "Strickstrumpfhose"]),
                      ("Strickwaren", 12, ["Pullover", "Cardigan", "Strickjacke", "Rollkragenpullover"]),
                      ("Accessoires", 8, ["Schal", "Handschuhe", "Mütze"])],
    "Frühjahr/Sommer": [("Socken", 10, ["Sneakersocke", "Leinensocke", "Sportsocke", "Baumwollsocke"]),
                        ("Leichte Oberteile", 14, ["Leinenshirt", "Bluse", "Top", "Poloshirt"]),
                        ("Strumpfhosen", 6, ["Feinstrumpfhose", "Netzstrumpfhose"]),
                        ("Accessoires", 10, ["Sonnenhut", "Tuch", "Gürtel"])],
    "Ganzjahr": [("Basics", 30, ["Basic-Socke", "Basic-Strumpfhose", "Basic-Shirt"])],
}
prod_rows = []
pid = 0
for kname, (saison, launch, sale, end) in COLL.items():
    for cat, cnt, names in LAYOUT[saison]:
        lo, hi = PRICE[cat]
        for _ in range(cnt):
            pid += 1
            price = max(lo, round(rng.uniform(lo, hi) / 5) * 5) - 0.05
            prod_rows.append({
                "ProduktID": f"P{pid:04d}",
                "Artikelname": f"{rng.choice(names)} {rng.choice(COLORS)}",
                "Kategorie": cat,
                "Zielgruppe": rng.choice(["Damen", "Herren", "Unisex"], p=[0.55, 0.30, 0.15]),
                "Kollektion": kname,
                "Saison": saison,
                "Listenpreis": round(price, 2),
                "Einkaufspreis": round(price * rng.uniform(0.28, 0.42), 2),
                "Launch_Datum": launch,
                "Sale_Start": sale,
                "Auslauf_Datum": end,
                "_pop": rng.lognormal(0, 0.6),
                "_sale_rab": int(rng.choice([30, 40, 50])),
            })
prod = pd.DataFrame(prod_rows)
NP = len(prod)


def temp_factor(saison, t):
    if saison == "Herbst/Winter":
        return 0.25 + 2.4 / (1 + np.exp((t - 9) / 3.5))
    if saison == "Frühjahr/Sommer":
        return 0.25 + 2.4 / (1 + np.exp(-(t - 15) / 3.5))
    return 1.0


# ---------------------------------------------------------------- Bestellungen (aus Traffic abgeleitet)
orders = traffic.loc[traffic.index.repeat(traffic["Bestellungen"]), ["Datum", "KanalID"]]
orders = orders.sort_values(["Datum", "KanalID"], kind="stable").reset_index(drop=True)
N = len(orders)
orders["BestellID"] = [f"B{i + 1:06d}" for i in range(N)]
items = rng.choice([1, 2, 3, 4], size=N, p=[0.50, 0.28, 0.14, 0.08])
coupon_p = np.where(orders["KanalID"].values == 3, 0.30, 0.08)
orders["_coupon"] = np.where(rng.random(N) < coupon_p, 10, 0)

# Kunden
customers = []  # (KundeID, Land, Erstbestelldatum, Erstkanal)
cust_ids = []
kunde_of_order = []
typ_of_order = []
for i in range(N):
    p_back = 0.25 + 0.13 * i / N
    if cust_ids and rng.random() < p_back:
        kunde_of_order.append(cust_ids[rng.integers(len(cust_ids))])
        typ_of_order.append("Bestandskunde")
    else:
        kid = f"K{len(cust_ids) + 1:06d}"
        cust_ids.append(kid)
        customers.append((kid, rng.choice(["DE", "AT", "CH", "NL"], p=[0.80, 0.10, 0.06, 0.04]),
                          orders.at[i, "Datum"], int(orders.at[i, "KanalID"])))
        kunde_of_order.append(kid)
        typ_of_order.append("Neukunde")
orders["KundeID"] = kunde_of_order
orders["Kundentyp"] = typ_of_order
orders["Zahlungsart"] = rng.choice(["PayPal", "Kreditkarte", "Rechnung", "SEPA-Lastschrift"],
                                   size=N, p=[0.38, 0.22, 0.25, 0.15])
dim_kunde = pd.DataFrame(customers, columns=["KundeID", "Land", "Erstbestelldatum", "Erstkanal_ID"])

# ---------------------------------------------------------------- Positionen
line_order = np.repeat(np.arange(N), items)
lines = pd.DataFrame({"ord": line_order})
lines["Datum"] = orders["Datum"].values[line_order]
lines["prod_idx"] = -1
lines["rab"] = 0

pop = prod["_pop"].values
saison_arr = prod["Saison"].values
launch_arr = np.array(prod["Launch_Datum"].tolist(), dtype=object)
end_arr = np.array(prod["Auslauf_Datum"].tolist(), dtype=object)
sale_arr = np.array(prod["Sale_Start"].tolist(), dtype=object)
sale_rab = prod["_sale_rab"].values
cat_rate = np.array([RETURN_RATE[c] for c in prod["Kategorie"]])

for d, idx in lines.groupby("Datum").groups.items():
    idx = np.array(list(idx))
    t = temp_by_date[d]
    avail = np.array([(launch_arr[j] <= d <= end_arr[j]) for j in range(NP)])
    in_sale = np.array([(sale_arr[j] is not None and d >= sale_arr[j]) for j in range(NP)])
    new_boost = np.array([1.3 if 0 <= (d - launch_arr[j]).days <= 30 and launch_arr[j] >= START else 1.0
                          for j in range(NP)])
    tf = np.array([temp_factor(saison_arr[j], t) for j in range(NP)])
    w = pop * avail * tf * np.where(in_sale, 1.6, 1.0) * new_boost
    w = w / w.sum()
    choice = rng.choice(NP, size=len(idx), p=w)
    bf_week = aktion(d) == "Black-Friday-Woche"
    rab_vec = np.where(in_sale, sale_rab, 20 if bf_week else 0)
    lines.loc[idx, "prod_idx"] = choice
    lines.loc[idx, "rab"] = rab_vec[choice]

lines["coupon"] = orders["_coupon"].values[lines["ord"].values]
lines["Rabatt_Prozent"] = np.maximum(lines["rab"], lines["coupon"]).astype(int)
g = lines.groupby(["ord", "prod_idx", "Rabatt_Prozent"]).size().reset_index(name="Menge")
g["ProduktID"] = prod["ProduktID"].values[g["prod_idx"]]
g["Listenpreis"] = prod["Listenpreis"].values[g["prod_idx"]]
p_ret = cat_rate[g["prod_idx"].values] * np.where(g["Rabatt_Prozent"].values >= 30, 0.8, 1.0)
g["Retourmenge"] = rng.binomial(g["Menge"].values, p_ret)
g = g.sort_values(["ord", "prod_idx"]).reset_index(drop=True)
g["BestellID"] = orders["BestellID"].values[g["ord"].values]
g["PositionID"] = [f"L{i + 1:06d}" for i in range(len(g))]

g["Warenwert"] = g["Menge"] * g["Listenpreis"] * (1 - g["Rabatt_Prozent"] / 100)
wert = g.groupby("ord")["Warenwert"].sum()
orders["Versandkosten_EUR"] = np.where(wert.reindex(range(N)).values >= 60, 0.0, 4.90)

fakt_bestellungen = orders[["BestellID", "Datum", "KundeID", "KanalID", "Kundentyp",
                            "Zahlungsart", "Versandkosten_EUR"]]
fakt_positionen = g[["PositionID", "BestellID", "ProduktID", "Menge", "Listenpreis",
                     "Rabatt_Prozent", "Retourmenge"]]

# Einkaufsmenge (nachträglich, so dass Sell-Through realistisch ist)
sold = g.groupby("prod_idx")["Menge"].sum().reindex(range(NP)).fillna(0).values
target = np.clip(rng.beta(6, 2.5, NP), 0.35, 0.97)
einkauf = np.where(sold > 0, np.ceil(sold / target), rng.integers(20, 80, NP)).astype(int)
prod["Einkaufsmenge"] = einkauf
dim_produkt = prod[["ProduktID", "Artikelname", "Kategorie", "Zielgruppe", "Kollektion", "Saison",
                    "Listenpreis", "Einkaufspreis", "Einkaufsmenge", "Launch_Datum",
                    "Sale_Start", "Auslauf_Datum"]]

# ---------------------------------------------------------------- Schreiben
tables = {
    "dim_datum": dim_datum, "dim_kanal": dim_kanal, "dim_kunde": dim_kunde,
    "dim_produkt": dim_produkt, "fakt_bestellungen": fakt_bestellungen,
    "fakt_bestellpositionen": fakt_positionen, "fakt_traffic": traffic, "fakt_wetter": wetter,
}
for name, df in tables.items():
    df.to_csv(os.path.join(OUT, f"{name}.csv"), index=False, encoding="utf-8")
    print(f"{name}.csv: {len(df):,} Zeilen")
