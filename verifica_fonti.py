#!/usr/bin/env python3
"""Verifica fonti quote: OddsPapi (piano gratuito) e bookmaker di Diretta.it per l'NBA.

Scrive solo in data/verifica_fonti/. Solo libreria standard. Esce sempre con 0.
Chiave OddsPapi dalla variabile d'ambiente ODDSPAPI_KEY (segreto del repository).
Budget: massimo MAX_CALLS richieste a OddsPapi, 5,5 secondi fra una e l'altra.
"""
import collections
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

OUT = pathlib.Path("data/verifica_fonti")
OUT.mkdir(parents=True, exist_ok=True)
KEY = os.environ.get("ODDSPAPI_KEY", "").strip()
OP = "https://api.oddspapi.io/v4"
MAX_CALLS = int(os.environ.get("MAX_CALLS", "45"))
UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/126.0 Mobile Safari/537.36"
BASE = "https://www.diretta.it"
ODDS_URL = "https://global.ds.lsapp.eu/odds/pq_graphql"
SIGN = "SW9D1eZo"
SEASONS = {"2021-22": "172", "2022-23": "176", "2023-24": "183", "2024-25": "184", "2025-26": "187", "2026-27": "190"}
IT_SLUGS = ["sisal.it", "goldbet.it", "eurobet.it", "admiralbet.it"]
REPORT, SUMMARY, CALLS = [], {}, [0]
LAST = [0.0]


def log(m=""):
    print(m, flush=True)
    REPORT.append(str(m))


def short(x, n=160):
    return re.sub(r"\s+", " ", str(x))[:n]


def raw_get(url, headers=None, timeout=120, maxbytes=80_000_000):
    h = {"User-Agent": UA, "Accept": "application/json, */*", "Accept-Encoding": "gzip"}
    h.update(headers or {})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
            data = r.read(maxbytes)
            if r.headers.get("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
            return r.status, data.decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            body = e.read(20000).decode("utf-8", "replace")
        except Exception:
            body = ""
        return e.code, body, dict(e.headers or {})
    except Exception as e:
        return None, "%s: %s" % (type(e).__name__, e), {}


def op(path, **params):
    """Chiamata OddsPapi con tetto di richieste e pausa di 5,5 s. (status, json|None, testo)."""
    if CALLS[0] >= MAX_CALLS:
        return None, None, "tetto richieste raggiunto"
    wait = 5.5 - (time.time() - LAST[0])
    if wait > 0:
        time.sleep(wait)
    params["apiKey"] = KEY
    CALLS[0] += 1
    st, text, hdr = raw_get("%s%s?%s" % (OP, path, urllib.parse.urlencode(params)))
    LAST[0] = time.time()
    if st == 429:
        m = re.search(r"retryMs\D+(\d+)", text or "")
        time.sleep(min(30, (int(m.group(1)) / 1000.0 if m else 6)))
        CALLS[0] += 1
        st, text, hdr = raw_get("%s%s?%s" % (OP, path, urllib.parse.urlencode(params)))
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
        if all(isinstance(v, dict) for v in obj.values()):
            return [dict(v, _key=k) for k, v in obj.items()]
    return []


# ------------------------------------------------------------------ OddsPapi
def step_bookmakers():
    log("## 1a. Catalogo bookmaker OddsPapi")
    st, obj, text = op("/bookmakers")
    log("- /bookmakers: HTTP %s, %d voci" % (st, len(items(obj))))
    if not items(obj):
        log("- risposta: " + short(text))
        return
    (OUT / "bookmakers_oddspapi.json").write_text(json.dumps(obj)[:3_000_000], encoding="utf-8")
    bms = items(obj)
    log("- campi di una voce: %s" % short(sorted(bms[0].keys()) if isinstance(bms[0], dict) else bms[0]))

    def slug(b):
        return str(b.get("slug") or b.get("bookmaker") or b.get("_key") or b.get("id") or "")

    def clone(b):
        return b.get("cloneOf") or b.get("clone_of") or b.get("clone")

    it = [b for b in bms if slug(b).endswith(".it") or " IT" in str(b.get("bookmakerName") or b.get("name") or "")]
    log("- bookmaker italiani nel catalogo: %d" % len(it))
    for b in sorted(it, key=slug):
        log("    %-18s %-22s live=%s clone di=%s" % (slug(b), short(b.get("bookmakerName") or b.get("name"), 22),
                                                     b.get("liveOdds"), clone(b)))
    wanted = ["sisal", "snai", "lottomatica", "goldbet", "better", "eurobet", "betflag", "planetwin", "williamhill",
              "william hill", "bwin", "betsson", "admiral", "marathon", "betfair", "pinnacle", "bet365"]
    log("- ricerca dei nomi richiesti nell'intero catalogo:")
    for w in wanted:
        hit = [slug(b) + ("(clone di %s)" % clone(b) if clone(b) else "") for b in bms if w in slug(b).lower()
               or w in str(b.get("bookmakerName") or b.get("name") or "").lower()]
        log("    %-13s %s" % (w, short(", ".join(hit) if hit else "NESSUNO", 130)))
    SUMMARY["catalogo_it"] = [{"slug": slug(b), "clone": clone(b), "live": b.get("liveOdds")} for b in it]


def find_nba():
    st, obj, text = op("/tournaments", sportId=11)
    ts = items(obj)
    log("- /tournaments?sportId=11: HTTP %s, %d voci" % (st, len(ts)))
    nba = [t for t in ts if re.search(r"\bnba\b", json.dumps(t).lower()) and not re.search(r"wnba|g league|summer", json.dumps(t).lower())]
    for t in nba[:4]:
        log("    NBA?: " + short(t))
    if not nba:
        log("    nessun torneo NBA riconosciuto; primi: " + short(ts[:3]))
        return None
    t = nba[0]
    return t.get("tournamentId") or t.get("id") or t.get("_key")


def fix_start(f):
    for k, v in f.items():
        if isinstance(v, str) and re.match(r"\d{4}-\d{2}-\d{2}", v) and ("start" in k.lower() or "date" in k.lower() or "time" in k.lower()):
            try:
                return datetime.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
            except Exception:
                pass
        if isinstance(v, (int, float)) and "start" in k.lower() and v > 1e9:
            return float(v) / (1000 if v > 1e11 else 1)
    return None


def fixture_in(tid, days_ago, label):
    end = datetime.date.today() - datetime.timedelta(days=days_ago)
    start = end - datetime.timedelta(days=6)
    p = {"sportId": 11, "from": start.isoformat(), "to": end.isoformat()}
    if tid:
        p["tournamentId"] = tid
    st, obj, text = op("/fixtures", **p)
    fx = items(obj)
    log("- %s: /fixtures %s..%s -> HTTP %s, %d partite" % (label, start, end, st, len(fx)))
    if not fx:
        log("    risposta: " + short(text, 200))
        return None
    if tid is None:
        fx = [f for f in fx if "nba" in json.dumps(f).lower()] or fx
    fx = sorted(fx, key=lambda f: fix_start(f) or 0)
    pick = fx[-1] if days_ago < 10 else fx[len(fx) // 2]
    if days_ago < 10:
        done = [f for f in fx if (fix_start(f) or 0) < time.time() - 4 * 3600]
        pick = done[-1] if done else pick
    log("    scelta: " + short(pick, 220))
    pick["_label"] = label
    return pick


def summarize_history(obj, slugs):
    """slug -> mercato -> esito: righe, prezzi distinti, primo/ultimo orario e prezzo."""
    res = collections.defaultdict(dict)

    def walk(node, path):
        if isinstance(node, list):
            if node and isinstance(node[0], dict) and "price" in node[0]:
                rows = sorted(node, key=lambda r: str(r.get("createdAt")))
                if len(path) >= 4:
                    book, mk, oc = path[-4], path[-3], path[-2] + "/" + path[-1]
                    res[book].setdefault(mk, {})[oc] = {
                        "righe": len(rows), "prezzi_distinti": len({r.get("price") for r in rows}),
                        "primo": [rows[0].get("createdAt"), rows[0].get("price")],
                        "ultimo": [rows[-1].get("createdAt"), rows[-1].get("price")],
                        "limite": rows[-1].get("limit")}
            return
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, path + [str(k)])
    walk(obj, [])
    return res


def history(fid, slugs, label, tag):
    st, obj, text = op("/historical-odds", fixtureId=fid, bookmakers=",".join(slugs), active="true")
    log("- %s [%s]: HTTP %s" % (label, ",".join(slugs), st))
    if st != 200 or obj is None:
        log("    " + short(text, 220))
        return None
    res = summarize_history(obj, slugs)
    if not res:
        log("    nessuna serie di prezzi (struttura: %s)" % short(list(obj.keys()) if isinstance(obj, dict) else type(obj)))
        return {}
    SUMMARY.setdefault("storico", {})["%s|%s" % (tag, ",".join(slugs))] = res
    for book, mks in res.items():
        tot = sum(o["righe"] for m in mks.values() for o in m.values())
        log("    %s: %d mercati, %d righe con orario in totale" % (book, len(mks), tot))
        for mk, ocs in sorted(mks.items(), key=lambda kv: -sum(o["righe"] for o in kv[1].values()))[:9]:
            n_oc = len(ocs)
            any_oc = next(iter(ocs.values()))
            log("      mercato %s: %d esiti, righe %s, primo %s -> ultimo %s" % (
                mk, n_oc, [o["righe"] for o in list(ocs.values())[:4]], short(any_oc["primo"], 40), short(any_oc["ultimo"], 40)))
    return res


def step_oddspapi():
    log("## 1b. OddsPapi: partite e storico quote")
    if not KEY:
        log("- ODDSPAPI_KEY non impostata: salto OddsPapi")
        return None
    step_bookmakers()
    tid = find_nba()
    log("- tournamentId NBA: %s" % tid)
    found = []
    for days, label in ((2, "questa settimana"), (365, "stagione scorsa (2025-26)"), (730, "due stagioni fa (2024-25)")):
        f = fixture_in(tid, days, label)
        if f:
            found.append(f)
    recent = None
    for f in found:
        fid = f.get("fixtureId") or f.get("id")
        log("### %s: %s" % (f["_label"], fid))
        r = history(fid, ["pinnacle", "bet365", "bet365.it"], "pinnacle+bet365+bet365.it", f["_label"])
        if r is None:
            r = history(fid, ["pinnacle", "bet365.it"], "ripetizione senza bet365 internazionale", f["_label"])
        if r:
            for slug in IT_SLUGS:
                history(fid, ["bet365.it", slug], "italiano singolo", f["_label"])
                if f["_label"] != "questa settimana" and slug == "sisal.it":
                    break   # per le partite vecchie basta un controllo
            if f["_label"] == "questa settimana":
                recent = (f, r)
    return recent


# ------------------------------------------------------------------ Diretta
def d_get(url, hdr=None):
    return raw_get(url, hdr, timeout=60, maxbytes=20_000_000)


def feed_records(sid, part):
    st, text, _ = d_get("%s/x/feed/tr_3_200_IBmris38_%s_%d_1_it_1" % (BASE, sid, part),
                        {"x-fsign": SIGN, "Referer": BASE + "/", "Origin": BASE})
    recs = []
    if st == 200:
        for chunk in re.split(r"\\?~", text):
            if chunk.startswith("AA÷"):
                f = {"AA": chunk.split("¬")[0][3:]}
                for p in chunk.split("¬")[1:]:
                    if "÷" in p:
                        k, v = p.split("÷", 1)
                        f.setdefault(k, v)
                recs.append(f)
    return recs


def oce(eid):
    q = urllib.parse.urlencode({"_hash": "oce", "eventId": eid, "projectId": "400", "geoIpCode": "IT",
                                "geoIpSubdivisionCode": ""})
    st, text, _ = d_get(ODDS_URL + "?" + q, {"Origin": BASE, "Referer": BASE + "/"})
    try:
        return json.loads(text) if st == 200 else None
    except Exception:
        return None


def step_diretta_bookmakers():
    log("## 2. Bookmaker di Diretta.it per l'NBA (versione italiana)")
    sample = []
    for season, part in (("2026-27", 0), ("2025-26", 4), ("2024-25", 4), ("2023-24", 4), ("2022-23", 4), ("2021-22", 4)):
        recs = [r for r in feed_records(SEASONS[season], part) if r.get("AB") == "3"]
        step = max(1, len(recs) // 3)
        sample += [(season, r) for r in recs[::step][:3]]
        time.sleep(0.7)
    names, seen, kinds = {}, collections.Counter(), collections.defaultdict(collections.Counter)
    n = 0
    for season, r in sample:
        obj = oce(r["AA"])
        time.sleep(0.8)
        fo = ((obj or {}).get("data") or {}).get("findOddsByEventId")
        if not isinstance(fo, dict):
            continue
        n += 1
        for b in (fo.get("settings") or {}).get("bookmakers") or []:
            bm = b.get("bookmaker") or {}
            names[str(bm.get("id"))] = bm.get("name")
        per = collections.defaultdict(set)
        for o in fo.get("odds") or []:
            per[str(o.get("bookmakerId"))].add("%s/%s" % (o.get("bettingType"), o.get("bettingScope")))
        for bid, ks in per.items():
            seen[bid] += 1
            for k in ks:
                kinds[bid][k] += 1
    log("- partite campione con risposta valida: %d (6 stagioni, 3 ciascuna)" % n)
    log("- bookmaker nell'elenco (%d):" % len(names))
    for bid, nm in sorted(names.items(), key=lambda kv: str(kv[1]).lower()):
        full = [k for k in kinds[bid] if k.endswith("FULL_TIME_OVER_TIME") or k.endswith("/FULL_TIME")]
        log("    id %-5s %-22s partite con quote %d/%d; mercati: %s" % (
            bid, short(nm, 22), seen.get(bid, 0), n, short(", ".join("%s x%d" % (k.replace("_OVER_TIME", "+OT"), kinds[bid][k]) for k in sorted(kinds[bid])), 120)))
    SUMMARY["diretta_bookmaker"] = {bid: {"nome": nm, "partite": seen.get(bid, 0), "mercati": dict(kinds[bid])} for bid, nm in names.items()}
    return n


def step_compare(recent):
    log("## 3. Confronto a mano OddsPapi / Diretta.it (stessa partita recente)")
    if not recent:
        log("- nessuna partita recente con storico OddsPapi: confronto non possibile")
        return
    f, res = recent
    ts = fix_start(f)
    t1 = re.sub(r"[^a-z0-9 ]", "", str(f.get("participant1Name", "")).lower()).split()[-1:]
    t2 = re.sub(r"[^a-z0-9 ]", "", str(f.get("participant2Name", "")).lower()).split()[-1:]
    cand = None
    for part in (0, 1):
        for r in feed_records(SEASONS["2026-27"], part):
            nm = (r.get("AE", "") + " " + r.get("AF", "")).lower()
            if t1 and t2 and t1[0] in nm and t2[0] in nm and ts and abs(int(r.get("AD", "0")) - ts) < 86400:
                cand = r
    if not cand:
        log("- partita %s - %s non trovata nel feed Diretta.it" % (f.get("participant1Name"), f.get("participant2Name")))
        return
    log("- Diretta.it: %s %s - %s, %s-%s (id %s)" % (cand.get("AD"), cand.get("AE"), cand.get("AF"), cand.get("AG"), cand.get("AH"), cand["AA"]))
    obj = oce(cand["AA"])
    fo = ((obj or {}).get("data") or {}).get("findOddsByEventId") or {}
    for o in fo.get("odds") or []:
        if str(o.get("bookmakerId")) == "419" and o.get("bettingType") == "HOME_AWAY" and o.get("bettingScope") == "FULL_TIME_OVER_TIME":
            for it in o.get("odds") or []:
                side = "casa" if it.get("eventParticipantId") == cand.get("JA") else "ospite"
                log("    Diretta bet365 vincente %s: apertura %s, chiusura %s" % (side, it.get("opening"), it.get("value")))
    for book in ("bet365", "bet365.it"):
        for mk, ocs in (res.get(book) or {}).items():
            if len(ocs) == 2:
                for oc, d in ocs.items():
                    log("    OddsPapi %s mercato %s esito %s: primo %s, ultimo %s (%d righe)" % (
                        book, mk, oc, short(d["primo"], 40), short(d["ultimo"], 40), d["righe"]))


def main():
    log("# Verifica fonti - %s UTC" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"))
    recent = None
    for name, fn in (("oddspapi", lambda: step_oddspapi()), ("diretta", step_diretta_bookmakers)):
        try:
            r = fn()
            if name == "oddspapi":
                recent = r
        except Exception:
            log("ERRORE %s:\n%s" % (name, traceback.format_exc()))
        (OUT / "report.md").write_text("\n".join(REPORT), encoding="utf-8")
    try:
        step_compare(recent)
    except Exception:
        log("ERRORE confronto:\n%s" % traceback.format_exc())
    log("Richieste OddsPapi usate: %d (tetto %d)" % (CALLS[0], MAX_CALLS))
    (OUT / "report.md").write_text("\n".join(REPORT), encoding="utf-8")
    (OUT / "summary.json").write_text(json.dumps(SUMMARY, ensure_ascii=False)[:4_000_000], encoding="utf-8")


if __name__ == "__main__":
    main()
