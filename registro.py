#!/usr/bin/env python3
"""Registro delle giocate FINTE (nessun denaro). Regola "casa_b2b": casa al secondo giorno consecutivo
(ha giocato ieri, data USA), ospite NON al secondo giorno consecutivo -> testa a testa OSPITE.

Ogni esecuzione e' idempotente (si puo' lanciare ogni 30 minuti):
  1) dopo le 08:00 italiane: cerca le partite NBA di oggi (data USA = data italiana) che soddisfano la regola e,
     se non ancora registrate e non ancora iniziate, aggiunge una riga a data/registro/finte.csv con
     la quota bet365.it dell'ospite (ultima rilevazione Diretta) e Pinnacle senza margine nello stesso momento (se c'e');
  2) completa le righe aperte quando la partita e' finita: ultima quota bet365 prima dell'inizio, chiusura Pinnacle
     senza margine (ultima riga pinnapi prima dell'inizio), risultato, esito di 1 unita', CLV.
  --prova : non scrive finte.csv; scrive solo data/registro/prova.md (cosa registrerebbe adesso, a qualsiasi ora).
Solo libreria standard. Esce sempre con 0.
"""
import csv, datetime, glob, json, os, pathlib, re, sys, time, traceback, urllib.error, urllib.request
from zoneinfo import ZoneInfo

DIR = pathlib.Path(os.environ.get("REGISTRO_DIR", "data/registro"))
CSV = DIR / "finte.csv"
ROME = ZoneInfo("Europe/Rome")
ESPN = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?limit=100&dates="
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
B365 = "419"
REGOLA = "casa_b2b"
COLS = ["id", "data", "inizio_utc", "casa", "ospite", "partita", "regola", "lato", "ora_registrazione_utc",
        "quota_b365_ospite", "ora_quota_b365_utc", "pin_quota_ospite", "pin_prob_ospite_senza_margine", "ora_pin_utc",
        "diretta_id", "stato",
        "quota_b365_ultima", "ora_quota_b365_ultima_utc", "pin_prob_chiusura", "ora_pin_chiusura_utc",
        "punti_casa", "punti_ospite", "vinta", "profitto", "clv", "clv_b365"]
R = []


def log(m=""):
    print(m, flush=True); R.append(m)


# ------------------------------------------------------------------ utilita'
def key(name):
    w = re.sub(r"[^a-z0-9 ]", "", str(name or "").lower()).split()
    return w[-1] if w else ""


def iso(ts_):
    return datetime.datetime.fromtimestamp(ts_, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(s):
    try:
        if isinstance(s, (int, float)):
            return float(s) / (1000.0 if s > 1e11 else 1.0)
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def novig_away(h, a):
    try:
        h, a = float(h), float(a)
        if h <= 1.0 or a <= 1.0:
            return None
        return (1 / a) / (1 / h + 1 / a)
    except Exception:
        return None


def fnum(x):
    try:
        return float(x)
    except Exception:
        return None


# ------------------------------------------------------------------ ESPN
def get_json(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            time.sleep(3 * (i + 1))
    return None


def espn_day(day):
    """Partite ESPN della data USA `day` -> lista di dict; None se la richiesta fallisce."""
    d = get_json(ESPN + day.strftime("%Y%m%d"))
    if d is None:
        return None
    out = []
    for ev in d.get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        st = ((ev.get("status") or {}).get("type") or {})
        o = {"id": str(ev.get("id")), "start": parse_ts(ev.get("date")), "completed": bool(st.get("completed")),
             "state": st.get("state"), "home": None, "away": None, "hs": None, "as": None}
        for c in comp.get("competitors") or []:
            k = "home" if c.get("homeAway") == "home" else "away"
            o[k] = (c.get("team") or {}).get("displayName")
            o["hs" if k == "home" else "as"] = fnum(c.get("score"))
        if o["home"] and o["away"] and o["start"]:
            out.append(o)
    return out


def candidates(today, prev):
    """Partite di oggi: casa ha giocato ieri, ospite no."""
    played = set()
    for e in prev:
        if e["completed"] or e["state"] == "in":
            played.add(key(e["home"])); played.add(key(e["away"]))
    return [e for e in today if key(e["home"]) in played and key(e["away"]) not in played]


# ------------------------------------------------------------------ fonti quote
def read_jsonl(path):
    try:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except Exception:
                    continue
    except OSError:
        return


def diretta_id(home, away, start, data_dir="data/diretta_nba"):
    files = sorted(glob.glob(os.path.join(data_dir, "20*.json")))
    if not files:
        return ""
    try:
        games = json.loads(pathlib.Path(files[-1]).read_text(encoding="utf-8")).get("games", {}).values()
    except Exception:
        return ""
    for g in games:
        if key(g.get("hn")) == key(home) and key(g.get("an")) == key(away) and abs((g.get("ts") or 0) - start) < 12 * 3600:
            return g["id"]
    return ""


def live_quote(did, tmax, data_dir="data/diretta_nba"):
    """(orario, quota ospite bet365.it) dell'ultima rilevazione Diretta con orario <= tmax."""
    if not did:
        return None
    best = None
    days = sorted({(datetime.datetime.fromtimestamp(tmax, datetime.timezone.utc) - datetime.timedelta(days=k)).strftime("%Y-%m-%d") for k in range(0, 5)})
    for day in days:
        for r in read_jsonl(os.path.join(data_dir, "live", day + ".jsonl")):
            if r.get("g") != did or r.get("t", 1e18) > tmax:
                continue
            row = (r.get("b") or {}).get(B365)
            if row and len(row) > 1 and row[1] is not None and (best is None or r["t"] > best[0]):
                best = (r["t"], row[1])
    return best


def pin_quote(home, away, start, tmax, pin_dir="data/pinnapi"):
    """(orario, quota casa, quota ospite) dell'ultima riga Pinnacle con orario <= tmax per questa partita."""
    best = None
    days = sorted({(datetime.datetime.fromtimestamp(tmax, datetime.timezone.utc) - datetime.timedelta(days=k)).strftime("%Y-%m-%d") for k in range(0, 5)})
    for day in days:
        for r in read_jsonl(os.path.join(pin_dir, day + ".jsonl")):
            if key(r.get("casa")) != key(home) or key(r.get("ospite")) != key(away):
                continue
            ini = parse_ts(r.get("inizio"))
            if ini is not None and abs(ini - start) > 24 * 3600:
                continue
            t = parse_ts(r.get("t"))
            if t is None or t > tmax:
                continue
            p = r.get("p") or {}
            per = p.get("num_0") or (list(p.values())[0] if p else {})
            ml = (per or {}).get("ml") or [None, None]
            if fnum(ml[0]) and fnum(ml[1]) and fnum(ml[0]) > 1 and fnum(ml[1]) > 1 and (best is None or t > best[0]):
                best = (t, float(ml[0]), float(ml[1]))
    return best


# ------------------------------------------------------------------ registro
def load_rows():
    try:
        return list(csv.DictReader(open(CSV, encoding="utf-8")))
    except OSError:
        return []


def save_rows(rows):
    DIR.mkdir(parents=True, exist_ok=True)
    with open(CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r.get("inizio_utc", ""), r["id"])):
            w.writerow(r)


def r4(x):
    return "" if x is None else round(x, 4)


def build_row(e, now, quote, pin, did):
    pn = novig_away(pin[1], pin[2]) if pin else None
    return {"id": e["id"], "data": "",
            "inizio_utc": iso(e["start"]), "casa": e["home"], "ospite": e["away"], "partita": "%s - %s" % (e["home"], e["away"]),
            "regola": REGOLA, "lato": "ospite", "ora_registrazione_utc": iso(now),
            "quota_b365_ospite": r4(quote[1]), "ora_quota_b365_utc": iso(quote[0]),
            "pin_quota_ospite": r4(pin[2]) if pin else "", "pin_prob_ospite_senza_margine": r4(pn),
            "ora_pin_utc": iso(pin[0]) if pin else "", "diretta_id": did, "stato": "aperta"}


def register(now, prova=False):
    local = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).astimezone(ROME)
    day = local.date()
    if not prova and local.hour < 8:
        log("registrazione: prima delle 08:00 italiane, salto")
        return []
    today, prev = espn_day(day), espn_day(day - datetime.timedelta(days=1))
    if today is None or prev is None:
        log("registrazione: calendario ESPN non letto, riprovo")
        return []
    cands = candidates(today, prev)
    log("registrazione: %d partite oggi, %d con la regola" % (len(today), len(cands)))
    have = {r["id"] for r in load_rows()}
    new = []
    for e in cands:
        tag = "%s - %s" % (e["home"], e["away"])
        if e["id"] in have:
            log("  %s: gia' registrata" % tag)
            continue
        if e["start"] <= now:
            log("  %s: gia' iniziata, non registrabile" % tag)
            continue
        did = diretta_id(e["home"], e["away"], e["start"])
        q = live_quote(did, now)
        if not q:
            log("  %s: nessuna quota bet365.it disponibile (diretta_id '%s'), riprovo al prossimo giro" % (tag, did))
            continue
        pin = pin_quote(e["home"], e["away"], e["start"], now)
        row = build_row(e, now, q, pin, did)
        row["data"] = day.isoformat()
        log("  %s: REGISTRO ospite a %.2f (rilevata %s), Pinnacle %s" % (tag, q[1], iso(q[0]), "%.4f" % novig_away(pin[1], pin[2]) if pin else "non disponibile"))
        new.append(row)
    return new


def complete(rows, now):
    cache, changed = {}, 0
    for r in rows:
        if r.get("stato") != "aperta":
            continue
        start = parse_ts(r["inizio_utc"])
        if not start or now < start + 2.5 * 3600:
            continue
        d = datetime.date.fromisoformat(r["data"])
        if d not in cache:
            cache[d] = espn_day(d)
        evs = cache[d]
        if evs is None:
            continue
        e = next((x for x in evs if x["id"] == r["id"]), None)
        if e and e["completed"] and e["hs"] is not None and e["as"] is not None:
            last = live_quote(r.get("diretta_id"), start)
            pin = pin_quote(r["casa"], r["ospite"], start, start)
            pc = novig_away(pin[1], pin[2]) if pin else None
            qreg = fnum(r["quota_b365_ospite"])
            vinta = 1 if e["as"] > e["hs"] else 0
            r.update({"quota_b365_ultima": r4(last[1]) if last else "", "ora_quota_b365_ultima_utc": iso(last[0]) if last else "",
                      "pin_prob_chiusura": r4(pc), "ora_pin_chiusura_utc": iso(pin[0]) if pin else "",
                      "punti_casa": int(e["hs"]), "punti_ospite": int(e["as"]), "vinta": vinta,
                      "profitto": r4(qreg - 1 if vinta else -1.0),
                      "clv": r4(qreg * pc - 1) if (qreg and pc) else "",
                      "clv_b365": r4(qreg / last[1] - 1) if (qreg and last and last[1]) else "",
                      "stato": "chiusa"})
            changed += 1
            log("  completata %s: %s-%s, vinta %s, CLV %s" % (r["partita"], int(e["hs"]), int(e["as"]), vinta, r["clv"] or "n/d"))
        elif now > start + 36 * 3600:
            r["stato"] = "senza_risultato"
            changed += 1
            log("  %s: nessun risultato dopo 36 ore, segno 'senza_risultato'" % r["partita"])
    return changed


def main():
    now = time.time()
    prova = "--prova" in sys.argv
    log("# Registro giocate finte - %s UTC%s" % (iso(now), " (PROVA, nessuna scrittura su finte.csv)" if prova else ""))
    new = register(now, prova)
    if prova:
        DIR.mkdir(parents=True, exist_ok=True)
        (DIR / "prova.md").write_text("\n".join(R) + "\n", encoding="utf-8")
        return
    rows = load_rows()
    ids = {r["id"] for r in rows}
    rows += [r for r in new if r["id"] not in ids]
    n = complete(rows, now)
    if new or n or not CSV.exists():
        save_rows(rows)
    log("righe totali %d, nuove %d, completate %d" % (len(rows), len(new), n))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
