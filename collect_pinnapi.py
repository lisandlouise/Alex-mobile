#!/usr/bin/env python3
"""Raccolta quote Pinnacle NBA da pinnapi (piano gratuito, 100 richieste al giorno).

Una richiesta = tutto il tabellone basket; si tengono solo le partite NBA. Ogni rilevazione e'
salvata con l'orario SOLO se le quote della partita sono cambiate dall'ultima volta; l'ultimo
orario in cui la partita e' stata vista e' in stato.json (serve a sapere fino a quando il prezzo valeva).

File: data/pinnapi/AAAA-MM-GG.jsonl (una riga per cambio), data/pinnapi/stato.json,
      data/pinnapi/contatore.json (richieste del giorno, blocco a 40), data/pinnapi/campione_grezzo.json.
Chiave: PINNAPI_KEY. Solo libreria standard. Esce sempre con 0.
"""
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

DIR = pathlib.Path(os.environ.get("PINNAPI_DIR", "data/pinnapi"))
KEY = os.environ.get("PINNAPI_KEY", "").strip()
BASE = "https://pinnapi.com"
DAILY_CAP = 40   # 100 al giorno in tutto: 40 NBA, il resto al tennis (22/12/2026)
ORE_ATTIVE = 2          # richieste ogni 15 minuti (cadenza del coordinatore) solo se una partita inizia entro 2 ore
MIN_RADA = 120          # altrimenti al massimo una richiesta ogni 2 ore
RISPARMIO_DA = 28       # dopo 28 richieste in un giorno: ogni 15 minuti solo nell'ultima ora (0,8 ore) prima di una partita, altrimenti ogni 30
NOW = lambda: datetime.datetime.now(datetime.timezone.utc)


def log(m):
    print(m, flush=True)


def get_fixtures():
    url = BASE + "/kit/v1/prematch/fixtures?" + urllib.parse.urlencode({"sport_id": 3})
    req = urllib.request.Request(url, headers={"x-portal-apikey": KEY, "Accept": "application/json",
                                               "User-Agent": "Mozilla/5.0 (Linux; Android 14) Chrome/126.0"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, json.loads(r.read(60_000_000).decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt == 0:
                time.sleep(min(30, int(e.headers.get("Retry-After", "10") or 10)))
                continue
            return e.code, None
        except Exception as e:
            log("errore di rete: %s: %s" % (type(e).__name__, e))
            return None, None
    return None, None


def num(x):
    try:
        return float(x)
    except Exception:
        return None


def normalize(ev):
    """Evento -> {ml, sp, tot} per periodo, ordinato per linea, solo numeri."""
    out = {}
    for pk, p in sorted((ev.get("periods") or {}).items()):
        ml = p.get("money_line") or {}
        sp = [[num(v.get("hdp")), num(v.get("home")), num(v.get("away")), num(v.get("max"))]
              for v in (p.get("spreads") or {}).values() if isinstance(v, dict)]
        tt = [[num(v.get("points")), num(v.get("over")), num(v.get("under")), num(v.get("max"))]
              for v in (p.get("totals") or {}).values() if isinstance(v, dict)]
        out[pk] = {"d": p.get("description"), "ml": [num(ml.get("home")), num(ml.get("away"))],
                   "sp": sorted(sp, key=lambda r: (r[0] is None, r[0])), "tot": sorted(tt, key=lambda r: (r[0] is None, r[0]))}
    return out


def is_nba(ev):
    n = str(ev.get("league_name") or "").lower()
    return bool(re.search(r"\bnba\b", n)) and not re.search(r"wnba|g league|summer|cup", n)


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def partita_vicina(ore=None):
    """True se nello stato c'e' una partita che inizia nelle prossime ORE_ATTIVE ore (o e' iniziata da meno di 10 minuti)."""
    try:
        state = json.loads((DIR / "stato.json").read_text(encoding="utf-8"))
    except Exception:
        return True       # senza stato non si sa: meglio una richiesta
    adesso = time.time()
    for v in state.values():
        try:
            ini = datetime.datetime.fromisoformat(str(v.get("inizio")).replace("Z", "+00:00")).timestamp()
        except Exception:
            continue
        if -600 <= ini - adesso <= (ore if ore is not None else ORE_ATTIVE) * 3600:
            return True
    return False


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    if not KEY:
        log("PINNAPI_KEY non impostata")
        return
    today = NOW().strftime("%Y-%m-%d")
    cnt = load(DIR / "contatore.json", {})
    if cnt.get("data") != today:
        cnt = {"data": today, "richieste": 0}
    if cnt["richieste"] >= DAILY_CAP:
        log("Blocco: %d richieste oggi" % cnt["richieste"])
        return
    minuti_da_ultima = (time.time() - cnt.get("ultima", 0)) / 60
    if cnt["richieste"] >= RISPARMIO_DA and minuti_da_ultima < 25 and not partita_vicina(0.8):
        log("Risparmio (%d richieste oggi): nessuna partita entro 50 minuti, salto" % cnt["richieste"])
        return
    if not partita_vicina() and time.time() - cnt.get("ultima", 0) < MIN_RADA * 60:
        log("Nessuna partita NBA entro %d ore e ultima richiesta %d minuti fa: salto (%d richieste oggi)" % (
            ORE_ATTIVE, (time.time() - cnt.get("ultima", 0)) / 60, cnt["richieste"]))
        return
    cnt["richieste"] += 1
    cnt["ultima"] = int(time.time())
    (DIR / "contatore.json").write_text(json.dumps(cnt), encoding="utf-8")
    st, obj = get_fixtures()
    if st != 200 or not isinstance(obj, dict):
        log("Richiesta non riuscita: HTTP %s" % st)
        return
    events = [e for e in obj.get("events") or [] if is_nba(e)]
    t = NOW().strftime("%Y-%m-%dT%H:%M:%SZ")
    state = load(DIR / "stato.json", {})
    rows, seen = [], 0
    for e in events:
        eid = str(e.get("event_id"))
        norm = normalize(e)
        if not norm:
            continue
        seen += 1
        prev = state.get(eid, {})
        sig = json.dumps(norm, sort_keys=True, separators=(",", ":"))
        if prev.get("sig") != sig:
            rows.append({"t": t, "feed": obj.get("last"), "id": eid, "casa": e.get("home"), "ospite": e.get("away"),
                         "inizio": e.get("starts"), "lega": e.get("league_name"), "p": norm})
        state[eid] = {"sig": sig, "visto": t, "casa": e.get("home"), "ospite": e.get("away"), "inizio": e.get("starts"),
                      "primo": prev.get("primo") or t}
    # partite sparite dal tabellone: restano nello stato per sapere l'ultimo orario in cui c'erano
    cutoff = (NOW() - datetime.timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    state = {k: v for k, v in state.items() if v.get("visto", "") >= cutoff}
    if rows:
        with open(DIR / (today + ".jsonl"), "a", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    (DIR / "stato.json").write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    sample = DIR / "campione_grezzo.json"
    if events and not sample.exists():
        sample.write_text(json.dumps(events[:1], ensure_ascii=False)[:60000], encoding="utf-8")
    log("%s: partite NBA %d, cambiate %d, richieste oggi %d/%d" % (t, seen, len(rows), cnt["richieste"], DAILY_CAP))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("ERRORE:\n" + traceback.format_exc())
