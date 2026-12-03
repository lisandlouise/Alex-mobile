#!/usr/bin/env python3
"""OddsPapi: storico quote NBA (/historical-odds), parser per bookmaker e recupero partite.

Modi:
  probe    1 partita: tabella bookmaker x mercato x prima/dopo l'inizio -> data/oddspapi/probe.md
  cloni    10-20 partite recenti con pinnacle,goldbet.it,lottomatica.it -> storico_cloni/ + indice_cloni.csv
  recover  tutte le partite NBA concluse dal --from (default 2026-11-01) che OddsPapi ancora serve:
           una chiamata per partita, solo righe PRIMA dell'inizio
           -> data/oddspapi/storico/<data>_<fixtureId>.json.gz + indice.csv
Contatore chiamate del mese in data/oddspapi/contatore.json, blocco a 240.
Chiave: variabile ODDSPAPI_KEY. Solo libreria standard. Esce sempre con 0.
"""
import argparse
import csv
import datetime
import gzip
import json
import os
import pathlib
import re
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

OUT = pathlib.Path("data/oddspapi")
STO = OUT / "storico"
OP = "https://api.oddspapi.io/v4"
KEY = os.environ.get("ODDSPAPI_KEY", "").strip()
UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/126.0 Mobile Safari/537.36"
TOURNAMENT, SPORT = 132, 11
SLUGS = ["pinnacle", "bet365.it", "goldbet.it"]   # recupero: Goldbet al posto di Sisal
SLUGS_CLONI = ["pinnacle", "goldbet.it", "lottomatica.it"]   # prova sui cloni
HARD_CAP = 240
SEED_USED = int(os.environ.get("SEED_USED", "60"))   # richieste gia' usate prima del contatore (stima)
R, LAST = [], [0.0]


def log(m=""):
    print(m, flush=True)
    R.append(str(m))


def short(x, n=160):
    return re.sub(r"\s+", " ", str(x))[:n]


# ------------------------------------------------------------ contatore
def counter_load():
    month = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m")
    p = OUT / "contatore.json"
    try:
        c = json.loads(p.read_text(encoding="utf-8"))
        if c.get("mese") == month:
            return c
    except Exception:
        pass
    return {"mese": month, "chiamate": SEED_USED if not p.exists() else 0,
            "nota": "valore iniziale stimato" if not p.exists() else ""}


def counter_save(c):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "contatore.json").write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")


COUNTER = {}


def http(url, timeout=300, maxbytes=400_000_000):
    h = {"User-Agent": UA, "Accept": "application/json", "Accept-Encoding": "gzip"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
            data = r.read(maxbytes)
            if r.headers.get("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
            return r.status, data.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read(20000).decode("utf-8", "replace")
        except Exception:
            return e.code, ""
    except Exception as e:
        return None, "%s: %s" % (type(e).__name__, e)


def op(path, **params):
    """Chiamata con contatore (incrementato PRIMA, salvato subito) e pausa di 5,5 s."""
    if COUNTER["chiamate"] >= HARD_CAP:
        return "CAP", None, "blocco a %d chiamate del mese" % HARD_CAP
    wait = 5.5 - (time.time() - LAST[0])
    if wait > 0:
        time.sleep(wait)
    COUNTER["chiamate"] += 1
    counter_save(COUNTER)
    params["apiKey"] = KEY
    st, text = http("%s%s?%s" % (OP, path, urllib.parse.urlencode(params)))
    LAST[0] = time.time()
    if st == 429:
        m = re.search(r"retryMs\D+(\d+)", text or "")
        time.sleep(min(30, int(m.group(1)) / 1000.0 if m else 6))
        COUNTER["chiamate"] += 1
        counter_save(COUNTER)
        st, text = http("%s%s?%s" % (OP, path, urllib.parse.urlencode(params)))
        LAST[0] = time.time()
    try:
        return st, json.loads(text), text
    except Exception:
        return st, None, text


def items(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for k in ("data", "fixtures", "bookmakers", "tournaments", "items", "results"):
            if isinstance(obj.get(k), list):
                return obj[k]
    return []


# ------------------------------------------------------------ mercati
def valid_slugs(slugs):
    """Toglie gli slug assenti dal catalogo OddsPapi (1 chiamata, poi in cache); se il catalogo non c'e', li tiene."""
    p = OUT / "slug_catalogo.json"
    known = None
    try:
        known = set(json.loads(p.read_text(encoding="utf-8")))
    except Exception:
        st, obj, text = op("/bookmakers")
        bms = items(obj) if obj is not None else []
        if bms:
            known = {str(b.get("slug") or b.get("_key") or "") for b in bms if isinstance(b, dict)}
            OUT.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(sorted(known)), encoding="utf-8")
    if not known:
        return list(slugs)
    ok = [x for x in slugs if x in known]
    if len(ok) != len(slugs):
        log("ATTENZIONE: slug assenti dal catalogo, tolti: %s" % ", ".join(x for x in slugs if x not in known))
    return ok


def load_markets():
    p = OUT / "mercati_nba.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    st, obj, text = op("/markets", sportId=SPORT)
    defs = [m for m in items(obj) if isinstance(m, dict) and m.get("sportId") == SPORT]
    log("- /markets: HTTP %s, %d definizioni basket" % (st, len(defs)))
    mk = {}
    for m in defs:
        mk[str(m.get("marketId"))] = {
            "n": m.get("marketName"), "p": m.get("period"), "t": m.get("marketType"), "h": m.get("handicap"),
            "o": [[o.get("outcomeId"), o.get("outcomeName")] for o in (m.get("outcomes") or [])]}
    if mk:
        OUT.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(mk, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return mk


def family(m):
    """Famiglia di un mercato: ML / OU / AH della partita intera (con supplementari) e del 1o tempo."""
    if not m:
        return None
    nm, per = str(m.get("n") or "").lower(), str(m.get("p") or "").lower()
    kind = "ML" if (nm.startswith("winner") or "moneyline" in nm or nm.startswith("1x2")) else \
        "OU" if ("over under" in nm or "over/under" in nm or "total" in nm) and "team" not in nm and "odd" not in nm else \
        "AH" if "handicap" in nm or "spread" in nm else None
    if not kind or "player" in nm or "quarter" in nm or "2nd half" in nm or "second half" in nm:
        return None
    if "1st half" in nm or "first half" in nm or "half" in per and "2" not in per:
        return "H1_" + kind
    if "incl. overtime" in nm or per in ("result", "fulltime"):
        return kind
    return None


# ------------------------------------------------------------ parser
def parse_history(obj):
    """{bookmaker: {mercato: {esito: [righe]}}} dal JSON annidato (bookmaker/markets/mid/outcomes/oid/players/pid)."""
    out = {}

    def walk(node, path):
        if isinstance(node, list):
            if node and isinstance(node[0], dict) and "price" in node[0]:
                try:
                    if "markets" in path and "outcomes" in path:
                        im, io = path.index("markets"), path.index("outcomes")
                        book, mid, oc = path[im - 1], path[im + 1], path[io + 1]
                        pl = path[path.index("players") + 1] if "players" in path else "0"
                    else:   # senza etichette: .../bookmaker/mercato/esito/giocatore
                        book, mid, oc, pl = path[-4], path[-3], path[-2], path[-1]
                except Exception:
                    return
                if pl != "0":
                    return   # niente props giocatori
                out.setdefault(book, {}).setdefault(mid, {})[oc] = sorted(node, key=lambda r: str(r.get("createdAt")))
            return
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, path + [str(k)])
    walk(obj, [])
    return out


def ts(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def start_of(f):
    for k, v in f.items():
        if isinstance(v, str) and re.match(r"\d{4}-\d{2}-\d{2}T", v) and ("start" in k.lower() or "date" in k.lower()):
            t = ts(v)
            if t:
                return t
        if isinstance(v, (int, float)) and "start" in k.lower() and v > 1e9:
            return float(v) / (1000 if v > 1e11 else 1)
    return None


def fixtures(days_back):
    end = datetime.date.today()
    start = end - datetime.timedelta(days=days_back)
    st, obj, text = op("/fixtures", sportId=SPORT, tournamentId=TOURNAMENT, **{"from": start.isoformat(), "to": end.isoformat()})
    fx = items(obj)
    log("- /fixtures %s..%s: HTTP %s, %d partite" % (start, end, st, len(fx)))
    if not fx:
        log("  " + short(text, 200))
    return [f for f in fx if start_of(f)]


# ------------------------------------------------------------ probe
def probe():
    log("# OddsPapi probe - %s UTC" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"))
    mk = load_markets()
    fx = fixtures(5)
    done = sorted([f for f in fx if start_of(f) < time.time() - 5 * 3600], key=start_of)
    if not done:
        log("nessuna partita conclusa trovata")
        return
    f = done[-1]
    fid, t0 = f.get("fixtureId") or f.get("id"), start_of(f)
    log("- partita %s - %s, inizio %s UTC, id %s" % (f.get("participant1Name"), f.get("participant2Name"),
        datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"), fid))
    st, obj, text = op("/historical-odds", fixtureId=fid, bookmakers=",".join(SLUGS))
    log("- /historical-odds [%s] senza filtro 'active': HTTP %s" % (",".join(SLUGS), st))
    if st != 200 or obj is None:
        log("  " + short(text, 250))
        return
    log("- chiavi di primo livello: %s" % short(list(obj.keys()) if isinstance(obj, dict) else type(obj)))
    parsed = parse_history(obj)
    log("- bookmaker trovati dal parser: %s" % ", ".join(sorted(parsed)))
    agg, unk = {}, {}
    for book, mks in parsed.items():
        for mid, ocs in mks.items():
            fam = family(mk.get(mid))
            if not fam:
                nm = (mk.get(mid) or {}).get("n") or "?"
                unk[nm] = unk.get(nm, 0) + sum(len(r) for r in ocs.values())
                continue
            a = agg.setdefault((book, fam), {"mid": set(), "pre": [], "post": [], "pre_act": 0, "inact": 0})
            a["mid"].add(mid)
            for rows in ocs.values():
                for r in rows:
                    t = ts(r.get("createdAt"))
                    if t is None:
                        continue
                    (a["pre"] if t <= t0 else a["post"]).append(t)
                    if r.get("active") is False:
                        a["inact"] += 1
                    elif t <= t0:
                        a["pre_act"] += 1
    fmt = lambda t: "%.1f" % ((t - t0) / 3600.0)
    log("")
    log("bookmaker | mercato | linee | PRIMA: righe (attive), primo, ultimo [ore da inizio] | DOPO: righe, primo, ultimo | righe sospese")
    for (book, fam), a in sorted(agg.items()):
        pre, post = sorted(a["pre"]), sorted(a["post"])
        log("%s | %s | %d | %d (%d), %s, %s | %d, %s, %s | %d" % (
            book, fam, len(a["mid"]), len(pre), a["pre_act"], fmt(pre[0]) if pre else "-", fmt(pre[-1]) if pre else "-",
            len(post), fmt(post[0]) if post else "-", fmt(post[-1]) if post else "-", a["inact"]))
    log("- mercati non classificati (righe): %s" % short(sorted(unk.items(), key=lambda kv: -kv[1])[:10], 400))
    # dettaglio testa a testa
    for book, mks in parsed.items():
        for mid, ocs in mks.items():
            if family(mk.get(mid)) == "ML":
                log("- testa a testa %s mercato %s (%s): %s" % (book, mid, (mk.get(mid) or {}).get("n"), short(
                    {oc: {"righe": len(r), "prima": sum(1 for x in r if (ts(x.get('createdAt')) or 0) <= t0),
                          "primo": r[0].get("createdAt"), "ultimo": r[-1].get("createdAt"),
                          "distinti": len({x.get('price') for x in r})} for oc, r in ocs.items()}, 420)))
    sample = {b: {m: {o: [[r.get("createdAt"), r.get("price"), r.get("limit"), r.get("active")] for r in rows]
                      for o, rows in ocs.items()} for m, ocs in mks.items() if family(mk.get(m)) == "ML"}
              for b, mks in parsed.items()}
    (OUT / "probe_testa_a_testa.json").write_text(json.dumps(sample, separators=(",", ":"))[:200000], encoding="utf-8")
    log("- serie complete del testa a testa in data/oddspapi/probe_testa_a_testa.json")


# ------------------------------------------------------------ recover
def diretta_games():
    p = pathlib.Path("data/diretta_nba/2026-27.json")
    try:
        return list(json.loads(p.read_text(encoding="utf-8")).get("games", {}).values())
    except Exception:
        return []


def last_word(s):
    w = re.sub(r"[^a-z0-9 ]", "", str(s or "").lower()).split()
    return w[-1] if w else ""


def link_diretta(f, t0, games):
    a, b = last_word(f.get("participant1Name")), last_word(f.get("participant2Name"))
    for g in games:
        n1, n2 = str(g.get("hn") or "").lower(), str(g.get("an") or "").lower()
        if a and b and abs((g.get("ts") or 0) - t0) < 86400 and ((a in n1 and b in n2) or (a in n2 and b in n1)):
            return g["id"]
    return ""


def recover(args):
    cloni = args.mode == "cloni"
    slugs = valid_slugs(SLUGS_CLONI if cloni else SLUGS)
    sto = OUT / ("storico_cloni" if cloni else "storico")
    log("# OddsPapi %s - %s UTC" % ("prova cloni" if cloni else "recupero", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")))
    log("- bookmaker richiesti: %s" % ",".join(slugs))
    mk = load_markets()
    first = datetime.date.fromisoformat(args.from_date)
    days = (datetime.date.today() - first).days
    fx = fixtures(min(days, 31))
    sto.mkdir(parents=True, exist_ok=True)
    idx_p = OUT / ("indice_cloni.csv" if cloni else "indice.csv")
    rows_idx, done = [], set()
    if idx_p.exists():
        rows_idx = list(csv.DictReader(open(idx_p, encoding="utf-8")))
        for r in rows_idx:
            r["bookmaker"] = r.get("bookmaker") or "pinnacle,bet365.it,sisal.it"   # primo giro, prima del cambio
        done = {r["fixtureId"] for r in rows_idx if r.get("esito") in ("ok", "404")}
    games = diretta_games()
    cand = [f for f in fx if start_of(f) < time.time() - 4 * 3600
            and datetime.datetime.fromtimestamp(start_of(f), datetime.timezone.utc).date() >= first
            and str(f.get("fixtureId") or f.get("id")) not in done]
    # recupero: le piu' vecchie per prime (escono prima dalla finestra); cloni: le piu' recenti
    todo = sorted(cand, key=start_of, reverse=cloni)
    log("- da scaricare: %d partite (%s); chiamate del mese %d/%d" % (
        len(todo), "le piu' recenti per prime" if cloni else "le piu' vecchie per prime: escono prima dalla finestra",
        COUNTER["chiamate"], HARD_CAP))
    n = 0
    for f in todo:
        if n >= args.max_calls:
            break
        fid, t0 = str(f.get("fixtureId") or f.get("id")), start_of(f)
        date = datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).strftime("%Y-%m-%d")
        st, obj, text = op("/historical-odds", fixtureId=fid, bookmakers=",".join(slugs))
        if st == "CAP":
            log("STOP: " + text)
            break
        n += 1
        rec = {"fixtureId": fid, "data": date, "inizio_utc": datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).isoformat(),
               "casa": f.get("participant1Name"), "ospite": f.get("participant2Name"),
               "diretta_id": link_diretta(f, t0, games), "esito": "", "righe_prima": 0, "bookmaker": ",".join(slugs)}
        if st == 200 and obj is not None:
            parsed, store, tot = parse_history(obj), {}, 0
            for book, mks in parsed.items():
                for mid, ocs in mks.items():
                    m = mk.get(mid)
                    fam = family(m)
                    if not fam:
                        continue
                    ent = {"m": fam, "linea": (m or {}).get("h"), "e": {}}
                    for oc, rows in ocs.items():
                        pre = [[r.get("createdAt"), r.get("price"), r.get("limit")] for r in rows
                               if (ts(r.get("createdAt")) or 9e18) <= t0 and r.get("active") is not False]
                        if pre:
                            ent["e"][oc] = pre
                            tot += len(pre)
                    if ent["e"]:
                        store.setdefault(book, {})[mid] = ent
            with gzip.open(sto / ("%s_%s.json.gz" % (date, fid)), "wt", encoding="utf-8") as fh:
                json.dump({"fixtureId": fid, "casa": rec["casa"], "ospite": rec["ospite"], "inizio_utc": rec["inizio_utc"],
                           "campi": "bookmaker -> codice mercato -> {m famiglia, linea, e: esito -> [orario, quota, limite]}",
                           "quote": store}, fh, separators=(",", ":"))
            rec["esito"], rec["righe_prima"] = "ok", tot
        elif st == 404:
            rec["esito"] = "404"
        else:
            rec["esito"] = "errore %s" % st
            log("  errore su %s: %s" % (fid, short(text, 150)))
        rows_idx = [r for r in rows_idx if r["fixtureId"] != fid] + [rec]
        if n % 10 == 0:
            write_index(idx_p, rows_idx)
    write_index(idx_p, rows_idx)
    log("- scaricate in questo giro: %d; indice: %d partite; chiamate del mese %d/%d" % (
        n, len(rows_idx), COUNTER["chiamate"], HARD_CAP))
    log("- esiti: " + short({e: sum(1 for r in rows_idx if r['esito'] == e) for e in {r['esito'] for r in rows_idx}}))


POST_IDS = ["id1100013273719612", "id1100013273719616", "id1100013273719650"]   # Bulls-Spurs, Bucks-Lakers, Jazz-Spurs


def post(args):
    """3 partite con grande scarto: storia completa bet365.it (anche DOPO l'inizio) contro la chiusura di Diretta."""
    log("# OddsPapi: storia completa vs chiusura Diretta - %s UTC" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"))
    mk = load_markets()
    games = {g["id"]: g for g in diretta_games()}
    idx = {}
    try:
        idx = {r["fixtureId"]: r for r in csv.DictReader(open(OUT / "indice.csv", encoding="utf-8"))}
    except Exception as e:
        log("indice.csv non leggibile: %s" % e)
    n = 0
    for fid in POST_IDS:
        if n >= min(args.max_calls, 3):
            break
        r = idx.get(fid, {})
        g = games.get(r.get("diretta_id") or "", {})
        ml = ((g.get("odds") or {}).get("ml")) or {}
        t0 = ts(r.get("inizio_utc"))
        st, obj, text = op("/historical-odds", fixtureId=fid, bookmakers="bet365.it")
        if st == "CAP":
            log("STOP: " + text)
            break
        n += 1
        log("")
        log("## %s - %s vs %s (inizio %s UTC)" % (fid, r.get("casa"), r.get("ospite"), r.get("inizio_utc")))
        log("- Diretta: apertura casa %s / ospite %s; chiusura casa %s / ospite %s; fotografie %d" % (
            (ml.get("h") or {}).get("o"), (ml.get("a") or {}).get("o"), (ml.get("h") or {}).get("v"), (ml.get("a") or {}).get("v"),
            len(g.get("snaps") or [])))
        if st != 200 or obj is None:
            log("- risposta %s: %s" % (st, short(text, 150)))
            continue
        for book, mks in parse_history(obj).items():
            for mid, ocs in mks.items():
                if family(mk.get(mid)) != "ML":
                    continue
                for oc, rows in ocs.items():
                    log("- esito %s (%d righe; minuti rispetto all'inizio: prezzo, * = non attivo):" % (oc, len(rows)))
                    tail = rows[-14:]
                    log("  " + " | ".join("%+.0f: %s%s" % (((ts(x.get("createdAt")) or 0) - (t0 or 0)) / 60.0, x.get("price"),
                                                          "" if x.get("active") is not False else "*") for x in tail))
    log("")
    log("Come leggere: se il prezzo uguale alla chiusura Diretta compare con minuti POSITIVI, Diretta registra un valore dopo l'inizio (live).")


def write_index(p, rows):
    cols = ["fixtureId", "data", "inizio_utc", "casa", "ospite", "diretta_id", "esito", "righe_prima", "bookmaker"]
    OUT.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r.get("inizio_utc") or "", r["fixtureId"])):
            w.writerow(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["probe", "recover", "cloni", "post"], default="probe")
    ap.add_argument("--from-date", default="2026-11-01")
    ap.add_argument("--max-calls", type=int, default=120)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    COUNTER.update(counter_load())
    try:
        if not KEY:
            log("ODDSPAPI_KEY non impostata")
        elif args.mode == "probe":
            probe()
        elif args.mode == "post":
            post(args)
        else:
            recover(args)
    except Exception:
        log("ERRORE:\n" + traceback.format_exc())
    counter_save(COUNTER)
    log("Chiamate del mese: %d/%d" % (COUNTER["chiamate"], HARD_CAP))
    (OUT / {"probe": "probe.md", "recover": "recupero.md", "cloni": "cloni.md", "post": "post.md"}[args.mode]).write_text("\n".join(R)[:48000], encoding="utf-8")


if __name__ == "__main__":
    main()
