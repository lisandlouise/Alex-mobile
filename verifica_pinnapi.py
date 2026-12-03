#!/usr/bin/env python3
"""Verifica pinnapi (quote Pinnacle, piano gratuito): cosa restituisce per l'NBA.

Usa al massimo 4 richieste (il gratuito ne concede 100 al giorno).
Chiave: variabile PINNAPI_KEY (segreto del repository). Scrive in data/verifica_fonti/.
Solo libreria standard. Esce sempre con 0.
"""
import collections
import datetime
import json
import os
import pathlib
import re
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

OUT = pathlib.Path("data/verifica_fonti")
OUT.mkdir(parents=True, exist_ok=True)
KEY = os.environ.get("PINNAPI_KEY", "").strip()
BASE = "https://pinnapi.com"
R = []


def log(m=""):
    print(m, flush=True)
    R.append(str(m))


def short(x, n=200):
    return re.sub(r"\s+", " ", str(x))[:n]


def get(path, **params):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"x-portal-apikey": KEY, "Accept": "application/json",
                                               "User-Agent": "Mozilla/5.0 (Linux; Android 14) Chrome/126.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            text = r.read(50_000_000).decode("utf-8", "replace")
            hdr = {k: v for k, v in r.headers.items() if re.search(r"limit|remain|retry|rate|quota", k, re.I)}
            st = r.status
    except urllib.error.HTTPError as e:
        st, text, hdr = e.code, e.read(5000).decode("utf-8", "replace"), {}
    except Exception as e:
        return None, None, "%s: %s" % (type(e).__name__, e), {}
    try:
        return st, json.loads(text), text, hdr
    except Exception:
        return st, None, text, hdr


def main():
    log("# Verifica pinnapi - %s UTC" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"))
    if not KEY:
        log("PINNAPI_KEY non impostata")
        return
    st, obj, text, hdr = get("/kit/v1/prematch/fixtures", sport_id=3)
    log("- /kit/v1/prematch/fixtures?sport_id=3 (basket): HTTP %s, %d byte" % (st, len(text or "")))
    log("- intestazioni utili: %s" % (json.dumps(hdr) if hdr else "nessuna"))
    if not isinstance(obj, dict):
        log("- risposta: " + short(text, 300))
        return
    log("- chiavi principali: %s; last=%s last_call=%s" % (list(obj.keys()), obj.get("last"), obj.get("last_call")))
    events = obj.get("events") or []
    leagues = collections.Counter(e.get("league_name") for e in events)
    log("- partite di basket totali: %d, campionati: %d" % (len(events), len(leagues)))
    log("- campionati con 'NBA' nel nome: %s" % short({k: v for k, v in leagues.items() if k and "nba" in k.lower()}, 300))
    nba = [e for e in events if re.search(r"\bnba\b", str(e.get("league_name")).lower())
           and not re.search(r"wnba|g league|summer", str(e.get("league_name")).lower())]
    log("- partite NBA: %d" % len(nba))
    for e in sorted(nba, key=lambda e: str(e.get("starts")))[:12]:
        per = e.get("periods") or {}
        n0 = per.get("num_0") or {}
        sp, tt = n0.get("spreads") or {}, n0.get("totals") or {}
        ml = n0.get("money_line") or {}
        log("  %s | %s - %s | %s | periodi %s | ML %s/%s | spread %d linee | totali %d linee | tipo %s stato %s" % (
            e.get("event_id"), e.get("home"), e.get("away"), e.get("starts"), sorted(per.keys()),
            ml.get("home"), ml.get("away"), len(sp), len(tt), e.get("event_type"), e.get("status")))
    if nba:
        e = nba[0]
        per = e.get("periods") or {}
        log("- periodi del primo evento e loro descrizione: %s" % short({k: v.get("description") for k, v in per.items()}, 300))
        n0 = per.get("num_0") or {}
        for k in ("spreads", "totals"):
            lines = n0.get(k) or {}
            first = next(iter(lines.items()), None)
            log("- esempio %s (%d linee): %s" % (k, len(lines), short(first, 220)))
        log("- campi del periodo 0: %s; meta: %s" % (sorted(n0.keys()), short(n0.get("meta") or e.get("meta"), 200)))
        log("- campi dell'evento: %s" % sorted(e.keys()))
        (OUT / "pinnapi_campione_nba.json").write_text(json.dumps(nba[:2], ensure_ascii=False)[:150000], encoding="utf-8")
        eid = e.get("event_id")
        time.sleep(1)
        st2, obj2, text2, _ = get("/kit/v1/prematch/lines", event_id=eid)
        log("- /kit/v1/prematch/lines?event_id=%s: HTTP %s, %d byte; chiavi: %s" % (
            eid, st2, len(text2 or ""), short(list(obj2.keys()) if isinstance(obj2, dict) else type(obj2))))
        (OUT / "pinnapi_lines_campione.json").write_text((text2 or "")[:60000], encoding="utf-8")
    st3, obj3, text3, hdr3 = get("/health")
    log("- /health: HTTP %s %s" % (st3, short(text3, 120)))
    log("Richieste usate: 3")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("ERRORE:\n" + traceback.format_exc())
    (OUT / "pinnapi.md").write_text("\n".join(R)[:40000], encoding="utf-8")
