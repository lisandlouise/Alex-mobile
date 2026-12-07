#!/usr/bin/env python3
"""Raccolta ESPN NBA: infortuni (con orario di rilevazione) e box score dei giocatori.

Modi:
  injuries   fotografia del rapporto infortuni; salva solo i cambiamenti -> data/espn/infortuni/AAAA-MM.jsonl
  boxscores  partite finite degli ultimi --days giorni -> data/espn/box/AAAA-MM.jsonl
  backfill   box score dal --from al --to (dal piu' recente al piu' vecchio), riprende da dove si era fermato
Solo libreria standard. Esce sempre con 0.
"""
import argparse, datetime, json, pathlib, random, re, time, traceback, urllib.error, urllib.request

BASE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/"
ROOT = pathlib.Path("data/espn")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
PAUSE = 0.5
STATS = {"http": 0, "err": 0}


def log(m=""):
    print(m, flush=True)


def get_json(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                STATS["http"] += 1
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            STATS["err"] += 1
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(20 * (i + 1) if e.code == 429 else 3 * (i + 1) + random.random())
                continue
            return None
        except Exception:
            STATS["err"] += 1
            if i < tries - 1:
                time.sleep(3 * (i + 1))
                continue
            return None
    return None


def jload(p, default):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default


def jsave(p, obj):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def append_lines(p, rows):
    if not rows:
        return
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")


# ---------------------------------------------------------------- infortuni
def athlete_id(ath):
    """Codice ESPN del giocatore (lo stesso dei box score): athlete.id se c'è, altrimenti dal link della scheda (/id/NNN/).
    Il rapporto infortuni di ESPN di solito NON ha athlete.id: il campo id della voce è il codice dell'infortunio."""
    if ath.get("id"):
        return str(ath["id"])
    for l in ath.get("links") or []:
        m = re.search(r"/id/(\d+)", (l or {}).get("href") or "")
        if m:
            return m.group(1)
    return ""


def flatten_injuries(d):
    """{athleteId: record} dal rapporto ESPN (tollerante sulla struttura)."""
    out = {}
    for team in (d or {}).get("injuries", []) or []:
        tname = team.get("displayName") or team.get("name")
        for it in team.get("injuries", []) or []:
            ath = it.get("athlete") or {}
            aid = athlete_id(ath)
            if not aid:
                continue
            det = it.get("details") or {}
            if not isinstance(det, dict):
                det = {}
            out[aid] = {"team": tname, "n": ath.get("displayName") or ath.get("fullName"),
                        "pos": (ath.get("position") or {}).get("abbreviation") if isinstance(ath.get("position"), dict) else None,
                        "s": (it.get("status") or (it.get("type") or {}).get("description") if isinstance(it.get("type"), dict) else it.get("status")),
                        "d": it.get("date"), "det": det,
                        "c": (it.get("shortComment") or "")[:300]}
    return out


def run_injuries():
    now = int(time.time())
    d = get_json(BASE + "injuries")
    if not d:
        log("ERRORE: rapporto infortuni non letto")
        return
    cur = flatten_injuries(d)
    stato_p = ROOT / "infortuni" / "stato.json"
    prev = jload(stato_p, {})
    first = not prev
    rows = []
    for aid, r in cur.items():
        old = prev.get(aid)
        sig = json.dumps([r["s"], r["d"], r["det"], r["c"]], sort_keys=True, ensure_ascii=False)
        if old is None or old.get("gone"):
            rows.append(dict(r, t=now, a=aid, ev="base" if first else "new"))
        elif old.get("sig") != sig:
            rows.append(dict(r, t=now, a=aid, ev="chg"))
        r["sig"] = sig
    for aid, old in prev.items():
        if aid not in cur and not old.get("gone"):
            rows.append({"t": now, "a": aid, "team": old.get("team"), "n": old.get("n"), "ev": "gone", "s": old.get("s")})
            cur[aid] = dict(old, gone=True)
    # dimentica i "gone" vecchi
    cur = {k: v for k, v in cur.items() if not v.get("gone") or k in prev and not prev[k].get("gone")}
    month = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).strftime("%Y-%m")
    append_lines(ROOT / "infortuni" / (month + ".jsonl"), rows)
    jsave(stato_p, cur)
    jsave(ROOT / "infortuni" / "timestamp_espn.json", {"letto_utc": now, "timestamp_espn": d.get("timestamp"), "giocatori": len(cur)})
    if first:
        jsave(ROOT / "infortuni" / "campione_grezzo.json", (d.get("injuries") or [{}])[0] if d.get("injuries") else {})
    log("Infortuni: %d giocatori, %d righe nuove (%s)" % (len(cur), len(rows), "prima fotografia" if first else "cambi"))


# ---------------------------------------------------------------- box score
def event_meta(ev):
    comp = (ev.get("competitions") or [{}])[0]
    out = {"e": str(ev.get("id")), "start": ev.get("date"), "st": (ev.get("season") or {}).get("type"),
           "done": bool(((ev.get("status") or {}).get("type") or {}).get("completed"))}
    for c in comp.get("competitors", []) or []:
        k = "h" if c.get("homeAway") == "home" else "a"
        t = c.get("team") or {}
        out[k] = t.get("abbreviation")
        out[k + "n"] = t.get("displayName")
        out[k + "s"] = c.get("score")
    return out


def extract_box(d):
    """(etichette, righe per squadra) dal summary; righe: [pid, titolare, nonGioca, motivo, stat...]."""
    labels, teams, names = None, [], {}
    for t in ((d.get("boxscore") or {}).get("players") or []):
        tm = t.get("team") or {}
        rows = []
        for blk in t.get("statistics", []) or []:
            if labels is None and blk.get("labels"):
                labels = blk["labels"]
            for a in blk.get("athletes", []) or []:
                ath = a.get("athlete") or {}
                pid = str(ath.get("id") or "")
                if not pid:
                    continue
                names[pid] = ath.get("displayName")
                rows.append([pid, 1 if a.get("starter") else 0, 1 if a.get("didNotPlay") else 0, a.get("reason") or ""] + list(a.get("stats") or []))
        teams.append({"t": tm.get("abbreviation"), "r": rows})
    return labels or [], teams, names


def compact_odds(d):
    """Solo il blocco 'odds' (poche righe per book), se piccolo; pickcenter e againstTheSpread pesano troppo e si scartano."""
    v = d.get("odds")
    if not v:
        return {}
    s = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return {"odds": v} if len(s) <= 2500 else {}


def day_events(day):
    d = get_json(BASE + "scoreboard?dates=%s&limit=100" % day.strftime("%Y%m%d"))
    return None if d is None else (d.get("events") or [])


def done_ids(month_file):
    ids = set()
    try:
        for line in open(month_file, encoding="utf-8"):
            m = re.match(r'\{"e":"(\d+)"', line)
            if m:
                ids.add(m.group(1))
    except OSError:
        pass
    return ids


def process_day(day, names_all, boxdir="box"):
    evs = day_events(day)
    if evs is None:
        return None
    month_file = ROOT / boxdir / (day.strftime("%Y-%m") + ".jsonl")
    have = done_ids(month_file)
    rows, pending = [], 0
    for ev in evs:
        meta = event_meta(ev)
        if not meta["done"]:
            pending += 1
            continue
        if meta["e"] in have:
            continue
        time.sleep(PAUSE)
        d = get_json(BASE + "summary?event=%s" % meta["e"])
        if not d:
            pending += 1
            continue
        labels, teams, names = extract_box(d)
        names_all.update(names)
        line = {"e": meta["e"], "d": day.isoformat()}
        line.update({k: v for k, v in meta.items() if k not in ("e", "done")})
        line["L"] = labels
        line["T"] = teams
        od = compact_odds(d)
        if od:
            line["o"] = od
        rows.append(line)
    append_lines(month_file, rows)
    return len(rows), pending


def run_boxscores(start, end, deadline, resume, boxdir="box", names_file="giocatori.json"):
    names_p = ROOT / names_file
    names_all = jload(names_p, {})
    prog_p = ROOT / ("stato_box.json" if resume else "stato_box_recenti.json")
    prog = jload(prog_p, {"fatti": []}) if resume else {"fatti": []}
    fatti = set(prog["fatti"])
    day, n_games, n_days = end, 0, 0
    while day >= start:
        if time.time() > deadline:
            log("Tempo finito: mi fermo al %s" % day)
            break
        key = day.isoformat()
        if key in fatti and resume:
            day -= datetime.timedelta(days=1)
            continue
        time.sleep(PAUSE)
        res = process_day(day, names_all, boxdir)
        if res is None:
            log("Giorno %s: calendario non letto, riprovo alla prossima" % key)
        else:
            n_games += res[0]
            n_days += 1
            if res[1] == 0 and day < datetime.date.today() - datetime.timedelta(days=1):
                fatti.add(key)
        if n_days % 25 == 0:
            jsave(names_p, names_all)
            jsave(prog_p, {"fatti": sorted(fatti)})
        day -= datetime.timedelta(days=1)
    jsave(names_p, names_all)
    jsave(prog_p, {"fatti": sorted(fatti)})
    log("Box score: %d giorni letti, %d partite nuove, chiamate %d, errori %d" % (n_days, n_games, STATS["http"], STATS["err"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["injuries", "boxscores", "backfill"], default="injuries")
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--from-date", default="2021-10-01")
    ap.add_argument("--to-date", default="")
    ap.add_argument("--max-minutes", type=int, default=300)
    a = ap.parse_args()
    t0 = time.time()
    try:
        if a.mode == "injuries":
            run_injuries()
        elif a.mode == "boxscores":
            today = datetime.date.today()
            run_boxscores(today - datetime.timedelta(days=a.days), today, t0 + a.max_minutes * 60, resume=False,
                          boxdir="box_recenti", names_file="giocatori_recenti.json")
        else:
            end = datetime.date.fromisoformat(a.to_date) if a.to_date else datetime.date.today()
            run_boxscores(datetime.date.fromisoformat(a.from_date), end, t0 + a.max_minutes * 60, resume=True)
    except Exception:
        log("ERRORE:\n" + traceback.format_exc())


if __name__ == "__main__":
    main()
