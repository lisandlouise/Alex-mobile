#!/usr/bin/env python3
"""Registro a soldi finti Eurolega "casa_sfavorita" (stagione 2026-27). Richiesta: claude/eurolega-primo-controllo.md, punto 2.

Per ogni partita Eurolega 2026-27 registra, all'apertura e all'ultima fotografia Diretta prima dell'inizio, la quota CASA di bet365 (419),
Sisal (159), GoldBet (188), Betflag (823), Lottomatica (335), e la probabilita' senza margine della casa come MEDIANA dei book italiani
(tutti i book con testa a testa nella fotografia). A partita finita: punteggio ed esito della casa.
Si registrano TUTTE le partite, con i due segni 'casa_sfavorita_apertura' e 'casa_sfavorita_ultima' (probabilita' di consenso < 50%):
la regola E1 si legge filtrando su quei segni. Le giocate finte sono a 1 unita' sul miglior prezzo fra i cinque book.

Legge data/diretta_eurolega/2026-27.json e data/diretta_eurolega/live/*.jsonl (li scrive scripts/collect_diretta_eurolega.py --mode aggiorna).
Scrive data/registro/eurolega_casa_sfavorita.csv. Si puo' rilanciare quando si vuole. Solo libreria standard.
"""
import csv, datetime, glob, json, os, pathlib, statistics, sys, time

STAGIONE = os.environ.get("STAGIONE", "2026-27")
DATA = pathlib.Path(os.environ.get("EURO_DIR", "data/diretta_eurolega"))
OUT = pathlib.Path(os.environ.get("OUT_DIR", "data/registro")) / "eurolega_casa_sfavorita.csv"
BOOKS = {"419": "bet365", "159": "Sisal", "188": "GoldBet", "823": "Betflag", "335": "Lottomatica"}
COLONNE = (["id", "inizio_utc", "casa", "ospite", "n_fotografie", "ultima_foto_utc", "minuti_ultima_prima_inizio", "n_book_apertura", "n_book_ultima",
            "p_casa_apertura", "p_casa_ultima", "casa_sfavorita_apertura", "casa_sfavorita_ultima"]
           + ["%s_%s" % (n, k) for n in BOOKS.values() for k in ("apertura", "ultima")]
           + ["miglior_apertura", "miglior_ultima", "punteggio", "esito_casa", "profitto_apertura", "profitto_ultima", "registrato_utc", "aggiornato_utc"])


def iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def novig(a, b):
    if not a or not b or a <= 1 or b <= 1:
        return None
    pa, pb = 1 / a, 1 / b
    return pa / (pa + pb)


def mediana(v):
    v = [x for x in v if x is not None]
    return statistics.median(v) if v else None


def fmt(x, d=4):
    return "" if x is None else round(x, d)


def leggi_csv():
    if not OUT.exists():
        return {}
    with open(OUT, encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def main():
    try:
        arc = json.loads((DATA / ("%s.json" % STAGIONE)).read_text(encoding="utf-8"))
    except Exception as e:
        print("archivio %s non leggibile: %s" % (STAGIONE, e))
        return
    giochi = arc.get("games", {})
    live = {}
    for f in sorted(glob.glob(str(DATA / "live" / "*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            try:
                r = json.loads(l)
            except Exception:
                continue
            live.setdefault(r["g"], []).append(r)
    esist = leggi_csv()
    adesso = time.time()
    n_new = 0
    for gid, g in giochi.items():
        if not g.get("ts") or g["ts"] < adesso - 3 * 86400 and gid not in esist:
            continue          # solo partite viste dall'inizio del registro in poi
        rows = sorted((r for r in live.get(gid, []) if r["t"] < g["ts"]), key=lambda r: r["t"])
        if not rows and gid not in esist:
            continue
        r = esist.get(gid) or {c: "" for c in COLONNE}
        if gid not in esist:
            n_new += 1
            r["registrato_utc"] = iso(adesso)
        r.update(id=gid, inizio_utc=iso(g["ts"]), casa=g.get("hn", ""), ospite=g.get("an", ""), aggiornato_utc=iso(adesso))
        if rows:
            ult = rows[-1]
            r["n_fotografie"] = len(rows)
            r["ultima_foto_utc"] = iso(ult["t"])
            r["minuti_ultima_prima_inizio"] = round((g["ts"] - ult["t"]) / 60.0, 1)
            bk = ((g.get("pre") or {}).get("bk")) or {}
            ap_h, ap_a, ul_h, ul_a = {}, {}, {}, {}
            for bid, cm in bk.items():
                ml = cm.get("ml")
                if ml and len(ml) == 4:
                    ap_h[bid], ap_a[bid] = ml[0], ml[2]
            for bid, v in ult["b"].items():
                if v and v[0] and v[1]:
                    ul_h[bid], ul_a[bid] = v[0], v[1]
            p_ap = [novig(ap_h[b], ap_a[b]) for b in ap_h]
            p_ul = [novig(ul_h[b], ul_a[b]) for b in ul_h]
            r["n_book_apertura"], r["n_book_ultima"] = len([p for p in p_ap if p]), len([p for p in p_ul if p])
            pa, pu = mediana(p_ap), mediana(p_ul)
            r["p_casa_apertura"], r["p_casa_ultima"] = fmt(pa), fmt(pu)
            r["casa_sfavorita_apertura"] = "" if pa is None else int(pa < 0.5)
            r["casa_sfavorita_ultima"] = "" if pu is None else int(pu < 0.5)
            for bid, n in BOOKS.items():
                r[n + "_apertura"], r[n + "_ultima"] = ap_h.get(bid, ""), ul_h.get(bid, "")
            qa = [ap_h[b] for b in BOOKS if b in ap_h]
            qu = [ul_h[b] for b in BOOKS if b in ul_h]
            r["miglior_apertura"], r["miglior_ultima"] = (max(qa) if qa else ""), (max(qu) if qu else "")
        if g.get("st") == 3 and g.get("hs") is not None and g.get("as") is not None and g["hs"] != g["as"] and not r.get("esito_casa"):
            r["punteggio"] = "%d-%d" % (g["hs"], g["as"])
            vinta = g["hs"] > g["as"]
            r["esito_casa"] = "vinta" if vinta else "persa"
            for k, col in (("apertura", "profitto_apertura"), ("ultima", "profitto_ultima")):
                q = r.get("miglior_" + k)
                r[col] = "" if q in ("", None) else round((float(q) - 1) if vinta else -1.0, 4)
        esist[gid] = r
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNE, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in sorted(esist.values(), key=lambda r: r["inizio_utc"]):
            w.writerow(r)
    os.replace(tmp, OUT)
    sf = sum(1 for r in esist.values() if str(r.get("casa_sfavorita_ultima")) == "1")
    ch = sum(1 for r in esist.values() if r.get("esito_casa"))
    print("eurolega_casa_sfavorita: %d partite (%d nuove), %d con casa sfavorita all'ultima fotografia, %d chiuse" % (len(esist), n_new, sf, ch))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
