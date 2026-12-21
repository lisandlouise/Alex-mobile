#!/usr/bin/env python3
"""Registro "evento_pinnacle" (soldi finti). Richiesta: claude/ritardi-dicembre-dati-fitti.md (21/12/2026).

Evento = la probabilita' senza margine di Pinnacle sul testa a testa (partita intera) si sposta di almeno 3 punti percentuali
in al massimo 30 minuti, prima dell'inizio della partita. Per ogni evento si registrano orario, partita, lato, Pinnacle prima/dopo,
la quota di ogni book nella fotografia Diretta piu' vicina all'evento e nelle due successive; a partita finita la chiusura
Pinnacle senza margine e il risultato.

Non cambia la raccolta: legge soltanto data/pinnapi, data/diretta_nba/live, data/diretta_nba/2026-27.json.
Scrive:  data/registro/eventi_pinnacle.csv        (una riga per evento)
         data/registro/eventi_pinnacle_quote.csv  (una riga per evento x fotografia x book)
Si puo' lanciare quante volte si vuole: ricalcola dai dati grezzi e aggiunge solo quello che manca (idempotente).
Alla prima esecuzione ricostruisce gli eventi dei giorni passati (colonna 'origine' = ricostruito). Solo libreria standard.
"""
import csv, datetime, glob, json, os, pathlib, re, sys, time

SOGLIA = 0.03                 # 3 punti percentuali
FINESTRA = 30 * 60            # 30 minuti
TOLLERANZA = 150              # fotografie Pinnacle non esattamente a 30 minuti
MAX_DISTANZA_SNAP0 = 20 * 60  # la fotografia Diretta "piu' vicina" deve stare entro 20 minuti dall'evento
MAX_ETA_CHIUSURA = 45 * 60
GIORNI = int(os.environ.get("GIORNI", "12"))
OUT = pathlib.Path(os.environ.get("OUT_DIR", "data/registro"))
F_EV = OUT / "eventi_pinnacle.csv"
F_Q = OUT / "eventi_pinnacle_quote.csv"
COLONNE_EV = ["id_evento", "orario_evento_utc", "rilevato_utc", "origine", "pinnacle_id", "partita", "casa", "ospite", "inizio_utc", "lato",
              "p_prima", "p_dopo", "delta", "minuti_finestra", "g_diretta",
              "snap0_utc", "snap1_utc", "snap2_utc", "snap0_min_da_evento", "snap1_min_da_evento", "snap2_min_da_evento",
              "p_chiusura_lato", "chiusura_utc", "chiusura_minuti_prima_inizio", "punteggio", "esito_lato"]
COLONNE_Q = ["id_evento", "k", "snap_utc", "min_da_evento", "book_id", "book", "quota_lato", "quota_altro"]


def iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ts_iso(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def parola(n):
    return re.sub(r"[^a-z0-9]", "", str(n).lower().split()[-1]) if n else ""


def novig(a, b):
    if not a or not b or a <= 1 or b <= 1:
        return None
    pa, pb = 1 / a, 1 / b
    return pa / (pa + pb)


def ultimi_file(cartella, giorni):
    oggi = datetime.datetime.now(datetime.timezone.utc).date()
    out = []
    for f in sorted(glob.glob(os.path.join(cartella, "20*.jsonl"))):
        try:
            d = datetime.date.fromisoformat(os.path.basename(f)[:10])
        except ValueError:
            continue
        if (oggi - d).days <= giorni:
            out.append(f)
    return out


def leggi_righe(files):
    for f in files:
        with open(f, encoding="utf-8") as fh:
            for l in fh:
                try:
                    yield json.loads(l)
                except Exception:
                    continue


def carica_pinnacle():
    """pinnacle_id -> dict(casa, ospite, inizio, serie[(t, ml_casa, ml_ospite, p_casa)])"""
    g = {}
    for r in leggi_righe(ultimi_file("data/pinnapi", GIORNI)):
        try:
            ml = r["p"]["num_0"]["ml"]
            t, ini = ts_iso(r["t"]), ts_iso(r["inizio"])
        except Exception:
            continue
        if r.get("lega") != "NBA":
            continue
        p = novig(ml[0], ml[1])
        if p is None:
            continue
        x = g.setdefault(str(r["id"]), dict(casa=r["casa"], ospite=r["ospite"], inizio=ini, serie=[]))
        x["serie"].append((t, ml[0], ml[1], p))
    for x in g.values():
        x["serie"].sort()
    return g


def carica_live():
    live = {}
    for r in leggi_righe(ultimi_file("data/diretta_nba/live", GIORNI)):
        if r.get("g") and r.get("t") and r.get("b"):
            live.setdefault(r["g"], []).append(r)
    for v in live.values():
        v.sort(key=lambda r: r["t"])
    return live


def carica_archivio():
    p = pathlib.Path("data/diretta_nba/2026-27.json")
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("games", {})
    except Exception:
        return {}


def abbina(pin, archivio):
    """pinnacle_id -> id partita Diretta (stesse squadre, inizio entro 4 ore)."""
    out = {}
    per = {}
    for gid, g in archivio.items():
        if g.get("ts"):
            per.setdefault((parola(g.get("hn")), parola(g.get("an"))), []).append((g["ts"], gid))
    for pid, x in pin.items():
        for ts, gid in per.get((parola(x["casa"]), parola(x["ospite"])), []):
            if abs(ts - x["inizio"]) < 4 * 3600:
                out[pid] = gid
                break
    return out


def trova_eventi(pin):
    """Eventi deterministici dalla serie Pinnacle di ogni partita."""
    ev = []
    for pid, x in pin.items():
        serie = [s for s in x["serie"] if s[0] < x["inizio"]]
        ultimo_p = None
        for i, (t, mh, ma, p) in enumerate(serie):
            finestra = [s for s in serie[:i] if t - s[0] <= FINESTRA + TOLLERANZA]
            if not finestra:
                continue
            j = max(finestra, key=lambda s: abs(p - s[3]))
            d = p - j[3]
            if abs(d) < SOGLIA:
                continue
            if ultimo_p is not None and abs(p - ultimo_p) < SOGLIA:
                continue          # nuovo evento solo se si e' mosso ancora di 3 punti dall'ultimo evento
            lato = "casa" if d > 0 else "ospite"
            pb, pa = (j[3], p) if lato == "casa" else (1 - j[3], 1 - p)
            ev.append(dict(pinnacle_id=pid, t=t, lato=lato, p_prima=pb, p_dopo=pa, delta=abs(d), finestra=(t - j[0]) / 60.0,
                           casa=x["casa"], ospite=x["ospite"], inizio=x["inizio"]))
            ultimo_p = p
    return ev


def leggi_csv(path, chiave):
    if not path.exists():
        return {}
    with open(path, encoding="utf-8", newline="") as f:
        return {chiave(r): r for r in csv.DictReader(f)}


def scrivi_csv(path, colonne, righe):
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=colonne, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in righe:
            w.writerow(r)
    os.replace(tmp, path)


def nomi_book():
    try:
        return json.load(open("data/diretta_nba/bookmakers.json", encoding="utf-8"))
    except Exception:
        return {}


def main():
    ora = time.time()
    pin = carica_pinnacle()
    live = carica_live()
    archivio = carica_archivio()
    mappa = abbina(pin, archivio)
    nomi = nomi_book()

    eventi = leggi_csv(F_EV, lambda r: r["id_evento"])
    quote = leggi_csv(F_Q, lambda r: (r["id_evento"], r["k"], r["book_id"]))
    nuovi = 0
    for e in trova_eventi(pin):
        ide = "%s_%d" % (e["pinnacle_id"], int(e["t"]))
        if ide in eventi:
            continue
        gid = mappa.get(e["pinnacle_id"], "")
        eventi[ide] = dict(id_evento=ide, orario_evento_utc=iso(e["t"]), rilevato_utc=iso(ora),
                           origine="tempo_reale" if ora - e["t"] <= 20 * 60 else "ricostruito",
                           pinnacle_id=e["pinnacle_id"], partita="%s - %s" % (e["casa"], e["ospite"]), casa=e["casa"], ospite=e["ospite"],
                           inizio_utc=iso(e["inizio"]), lato=e["lato"], p_prima=round(e["p_prima"], 4), p_dopo=round(e["p_dopo"], 4),
                           delta=round(e["delta"], 4), minuti_finestra=round(e["finestra"], 1), g_diretta=gid)
        nuovi += 1

    # fotografie Diretta: la piu' vicina all'evento e le due successive (si completano man mano che arrivano)
    for ide, r in eventi.items():
        gid = r.get("g_diretta") or mappa.get(r["pinnacle_id"], "")
        if gid and not r.get("g_diretta"):
            r["g_diretta"] = gid
        rows = live.get(gid) or []
        if not rows:
            continue
        te, inizio = ts_iso(r["orario_evento_utc"]), ts_iso(r["inizio_utc"])
        pre = [x for x in rows if x["t"] < inizio]
        if not pre:
            continue
        if r.get("snap0_utc"):
            t0 = ts_iso(r["snap0_utc"])
            i0 = next((i for i, x in enumerate(pre) if x["t"] == t0), None)
        else:
            i0 = min(range(len(pre)), key=lambda i: abs(pre[i]["t"] - te))
            if abs(pre[i0]["t"] - te) > MAX_DISTANZA_SNAP0:
                i0 = None
        if i0 is None:
            continue
        for k in range(3):
            if i0 + k >= len(pre):
                break
            x = pre[i0 + k]
            r["snap%d_utc" % k] = iso(x["t"])
            r["snap%d_min_da_evento" % k] = round((x["t"] - te) / 60.0, 1)
            for bid, v in x["b"].items():
                if not v or v[0] is None or v[1] is None:
                    continue
                qa, qb = (v[0], v[1]) if r["lato"] == "casa" else (v[1], v[0])
                kk = (ide, str(k), str(bid))
                if kk not in quote:
                    quote[kk] = dict(id_evento=ide, k=k, snap_utc=iso(x["t"]), min_da_evento=round((x["t"] - te) / 60.0, 1), book_id=bid,
                                     book=nomi.get(str(bid), str(bid)), quota_lato=qa, quota_altro=qb)

    # chiusura Pinnacle e risultato
    for ide, r in eventi.items():
        if r.get("esito_lato"):
            continue
        inizio = ts_iso(r["inizio_utc"])
        if ora < inizio:
            continue
        x = pin.get(r["pinnacle_id"])
        if x and not r.get("p_chiusura_lato"):
            prima = [s for s in x["serie"] if s[0] <= inizio]
            if prima and inizio - prima[-1][0] <= MAX_ETA_CHIUSURA:
                s = prima[-1]
                r["p_chiusura_lato"] = round(s[3] if r["lato"] == "casa" else 1 - s[3], 4)
                r["chiusura_utc"] = iso(s[0])
                r["chiusura_minuti_prima_inizio"] = round((inizio - s[0]) / 60.0, 1)
        g = archivio.get(r.get("g_diretta") or "")
        if g and g.get("st") == 3 and g.get("hs") is not None and g.get("as") is not None and g["hs"] != g["as"]:
            r["punteggio"] = "%d-%d" % (g["hs"], g["as"])
            casa_vince = g["hs"] > g["as"]
            r["esito_lato"] = "vinto" if (casa_vince == (r["lato"] == "casa")) else "perso"

    righe = sorted(eventi.values(), key=lambda r: r["orario_evento_utc"])
    scrivi_csv(F_EV, COLONNE_EV, righe)
    scrivi_csv(F_Q, COLONNE_Q, sorted(quote.values(), key=lambda r: (r["id_evento"], int(r["k"]), str(r["book_id"]))))
    chiusi = sum(1 for r in righe if r.get("esito_lato"))
    con_quote = sum(1 for r in righe if r.get("snap0_utc"))
    print("eventi_pinnacle: %d eventi (%d nuovi), %d con quote Diretta, %d chiusi con risultato, %d righe quote" % (
        len(righe), nuovi, con_quote, chiusi, len(quote)))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
