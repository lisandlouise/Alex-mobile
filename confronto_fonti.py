#!/usr/bin/env python3
"""Confronto Diretta vs OddsPapi (bet365.it, moneyline). ZERO chiamate API: usa solo file gia' nel repo.
Legge data/oddspapi/storico/*.json.gz e data/diretta_nba/2026-27.json (e 2025-26 se serve).
Scrive data/verifica_fonti/confronto_diretta_oddspapi.md. Esce sempre con 0."""
import bisect, csv, datetime, glob, gzip, json, pathlib, statistics, traceback

OUT = pathlib.Path("data/verifica_fonti/confronto_diretta_oddspapi.md")
BOOK = "bet365.it"
R = []


def log(m=""):
    print(m, flush=True); R.append(m)


def ts(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def diretta():
    games = {}
    for p in sorted(glob.glob("data/diretta_nba/20*.json")):
        try:
            for g in json.loads(pathlib.Path(p).read_text(encoding="utf-8")).get("games", {}).values():
                games[g["id"]] = g
        except Exception as e:
            log("- file illeggibile %s: %s" % (p, e))
    return games


def ml_series(doc):
    """bet365.it moneyline: {esito: [(t, prezzo)]} ordinato per esito (id piu' basso = casa, da verificare)."""
    q = (doc.get("quote") or {}).get(BOOK) or {}
    for mid, ent in q.items():
        if ent.get("m") == "ML":
            ocs = {}
            for oc, rows in sorted(ent["e"].items(), key=lambda kv: str(kv[0])):
                ocs[oc] = sorted([(ts(r[0]), r[1]) for r in rows if ts(r[0]) is not None and r[1]])
            if len(ocs) == 2:
                return list(ocs.values())
    return None


def value_at(series, t):
    i = bisect.bisect_right([x[0] for x in series], t) - 1
    return (series[i][1], series[i][0]) if i >= 0 else (None, None)


def stat(v):
    v = sorted(v)
    if not v:
        return "n/d"
    return "n=%d, mediana %.1f, 75%% %.1f, 90%% %.1f, max %.1f" % (
        len(v), statistics.median(v), v[int(.75 * (len(v) - 1))], v[int(.9 * (len(v) - 1))], v[-1])


def main():
    log("# Diretta vs OddsPapi (%s, moneyline) - %s UTC" % (BOOK, datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")))
    dg = diretta()
    idx = {}
    try:
        for r in csv.DictReader(open("data/oddspapi/indice.csv", encoding="utf-8")):
            idx[r["fixtureId"]] = r
    except Exception as e:
        log("indice.csv non leggibile: %s" % e)
    files = sorted(glob.glob("data/oddspapi/storico/*.json.gz"))
    log("- file storico OddsPapi: %d; partite Diretta in archivio: %d" % (len(files), len(dg)))
    n_link = n_ml = 0
    d_open, d_close, n_upd, span = [], [], [], []
    lag_min, snap_tot, snap_diff, snap_all_games = [], 0, 0, 0
    first_seen = []
    pos, signed, worst = {}, [], []
    for f in files:
        try:
            doc = json.load(gzip.open(f, "rt", encoding="utf-8"))
        except Exception:
            continue
        r = idx.get(str(doc.get("fixtureId")), {})
        g = dg.get(r.get("diretta_id") or "")
        ser = ml_series(doc)
        if not ser:
            continue
        n_ml += 1
        n_upd.append(max(len(ser[0]), len(ser[1])))
        t0 = ts(doc.get("inizio_utc"))
        if t0:
            span.append((t0 - min(ser[0][0][0], ser[1][0][0])) / 3600.0)
        if not g:
            continue
        n_link += 1
        ml = ((g.get("odds") or {}).get("ml")) or {}
        if "h" not in ml or "a" not in ml:
            continue
        ho, hc, ao, ac = ml["h"].get("o"), ml["h"].get("v"), ml["a"].get("o"), ml["a"].get("v")
        # orientamento: quale serie e' la casa? scelgo quella piu' vicina alla chiusura Diretta
        last = [s[-1][1] for s in ser]
        cost1 = abs(last[0] - hc) + abs(last[1] - ac) if hc and ac else 9
        cost2 = abs(last[1] - hc) + abs(last[0] - ac) if hc and ac else 9
        home, away = (ser[0], ser[1]) if cost1 <= cost2 else (ser[1], ser[0])
        if hc:
            d_close.append(abs(home[-1][1] - hc))
            signed.append(hc - home[-1][1])
            # dove sta la chiusura Diretta nella serie OddsPapi (0 = ultimo prezzo, 1 = penultimo ...)
            k = min(range(len(home)), key=lambda i: abs(home[i][1] - hc))
            back = len(home) - 1 - k
            exact = abs(home[k][1] - hc) <= 0.011
            lab = "ultimo prezzo" if back == 0 and exact else ("1 passo prima" if back == 1 and exact else
                  ("2+ passi prima" if back >= 2 and exact else "nessun prezzo uguale"))
            pos[lab] = pos.get(lab, 0) + 1
            worst.append((abs(hc - home[-1][1]), doc.get("fixtureId"), doc.get("casa"), doc.get("ospite"),
                          hc, [x[1] for x in home[-4:]], (t0 - home[-1][0]) / 60.0 if t0 else None))
        if ho:
            d_open.append(abs(home[0][1] - ho))
        # fotografie Diretta (snaps: [t, ml_h, ml_a, ...])
        sn = [x for x in (g.get("snaps") or []) if x and x[1] is not None]
        if sn:
            snap_all_games += 1
        for x in sn:
            t, vh = x[0], x[1]
            v, tv = value_at(home, t)
            if v is None:
                continue
            snap_tot += 1
            if abs(v - vh) > 0.011:
                snap_diff += 1
                # da quanto tempo OddsPapi ha il valore attuale, e quando Diretta lo ha raggiunto
                nxt = [y for y in sn if y[0] > t and abs(y[1] - v) <= 0.011]
                if nxt:
                    lag_min.append((nxt[0][0] - tv) / 60.0)
        first_seen.append(g["id"])
    log("- partite con ML bet365.it in OddsPapi: %d; collegate a Diretta: %d" % (n_ml, n_link))
    log("")
    log("## 1. Quanto spesso si muove bet365.it (OddsPapi)")
    log("- aggiornamenti pre-partita per partita (serie piu' lunga): " + stat(n_upd))
    log("- ore tra primo aggiornamento e inizio: " + stat(span))
    log("")
    log("## 2. Apertura e chiusura Diretta contro OddsPapi (quota casa, differenza assoluta)")
    log("- chiusura Diretta vs ultimo prezzo prima dell'inizio: " + stat(d_close) +
        "; entro 0.02: %d/%d" % (sum(1 for x in d_close if x <= 0.02), len(d_close)))
    log("- apertura Diretta vs primo prezzo OddsPapi: " + stat(d_open) +
        "; entro 0.02: %d/%d" % (sum(1 for x in d_open if x <= 0.02), len(d_open)))
    log("  (la finestra OddsPapi parte dal primo dato disponibile: l'apertura puo' differire perche' OddsPapi non risale a tutta la storia)")
    log("")
    log("## 2b. Dove sta la chiusura Diretta nella serie bet365.it")
    for k, v in sorted(pos.items(), key=lambda kv: -kv[1]):
        log("- %s: %d" % (k, v))
    if signed:
        pos_n = sum(1 for x in signed if x > 0.011); neg_n = sum(1 for x in signed if x < -0.011)
        log("- Diretta piu' alta dell'ultimo prezzo reale: %d; piu' bassa: %d; uguale (+-0.01): %d" % (pos_n, neg_n, len(signed) - pos_n - neg_n))
        log("- differenza con segno media %.3f" % (sum(signed) / len(signed)))
    log("- minuti tra l'ultimo aggiornamento OddsPapi e l'inizio: " + stat([w[6] for w in worst if w[6] is not None]))
    log("")
    log("### 15 differenze peggiori (chiusura Diretta | ultimi 4 prezzi bet365.it | minuti dall'ultimo agg. all'inizio)")
    for w in sorted(worst, reverse=True)[:15]:
        log("- %s %s-%s: Diretta %.2f | %s | %s" % (w[1], w[2], w[3], w[4], w[5], "n/d" if w[6] is None else "%.0f" % w[6]))
    log("")
    log("## 3. Ritardo delle fotografie Diretta")
    log("- partite collegate con fotografie Diretta: %d; confronti: %d" % (snap_all_games, snap_tot))
    if snap_tot:
        log("- fotografie con quota diversa da OddsPapi in quell'istante: %d (%.0f%%)" % (snap_diff, 100.0 * snap_diff / snap_tot))
        log("- minuti tra il cambio su OddsPapi e la prima fotografia Diretta che lo mostra: " + stat(lag_min))
    else:
        log("- nessun confronto possibile: le fotografie Diretta non coprono le partite recuperate (partite recenti senza fotografie)")
    log("")
    log("## 4. Solo Diretta: ultima fotografia prima dell'inizio contro il valore finale salvato (nessun dato OddsPapi)")
    rows4 = []
    for g in dg.values():
        ml = ((g.get("odds") or {}).get("ml")) or {}
        hc = (ml.get("h") or {}).get("v")
        sn = [x for x in (g.get("snaps") or []) if x and x[1] is not None and g.get("ts") and x[0] <= g["ts"]]
        if hc and sn:
            last = sn[-1]
            rows4.append((hc - last[1], g["id"], g.get("hn"), g.get("an"), last[1], hc, (g["ts"] - last[0]) / 60.0))
    log("- partite con fotografie prima dell'inizio e valore finale: %d" % len(rows4))
    if rows4:
        eq = sum(1 for x in rows4 if abs(x[0]) <= 0.011)
        log("- valore finale uguale all'ultima fotografia (+-0.01): %d; piu' alto: %d; piu' basso: %d" % (
            eq, sum(1 for x in rows4 if x[0] > 0.011), sum(1 for x in rows4 if x[0] < -0.011)))
        log("- minuti tra ultima fotografia e inizio: " + stat([x[6] for x in rows4]))
        log("- differenza assoluta: " + stat([abs(x[0]) for x in rows4]))
        log("### 10 differenze peggiori (id | squadre | ultima fotografia | valore finale | minuti prima dell'inizio)")
        for x in sorted(rows4, key=lambda y: -abs(y[0]))[:10]:
            log("- %s %s-%s: %.2f -> %.2f | %.0f" % (x[1], x[2], x[3], x[4], x[5], x[6]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(R) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(R) + "\nERRORE:\n" + traceback.format_exc(), encoding="utf-8")
