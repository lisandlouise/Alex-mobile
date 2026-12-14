#!/usr/bin/env python3
"""Collector NBA da Diretta.it: partite, risultati e quote Bet365 Italia.

Modi:
  backfill  stagioni passate: elenco partite + quote mostrate da Diretta.it per le partite finite
  update    stagione corrente: partite, risultati, quote finali e rilevazioni prematch con orario
  export    genera data/diretta_nba/flat.csv (una riga per partita) per le analisi
  survey    controllo qualita': 20 partite sparse per ogni stagione passata + campioni grezzi

Fonte unica: Diretta.it. Bookmaker: Bet365 Italia (id 419). Solo libreria standard.
Gli archivi non vengono mai svuotati: un dato valido non e' sovrascritto da un valore vuoto.
"""
import argparse
import collections
import csv
import datetime
import json
import os
import pathlib
import random
import re
import sys
import time
import traceback
import urllib.error
import urllib.request

try:
    from zoneinfo import ZoneInfo
    ROME = ZoneInfo("Europe/Rome")
except Exception:  # fallback senza tzdata
    ROME = datetime.timezone(datetime.timedelta(hours=1))

BASE = "https://www.diretta.it"
ODDS_URL = "https://global.ds.lsapp.eu/odds/pq_graphql"
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36")
SPORT_ID, COUNTRY_ID, TOURNAMENT_ID = "3", "200", "IBmris38"
BOOKMAKER_ID = "419"  # bet365.it
SCOPES = ("FULL_TIME_OVER_TIME", "FULL_TIME")  # NBA: supplementari inclusi
SCOPE_SETS = {"full": SCOPES, "h1": ("FIRST_HALF",), "q1": ("FIRST_QUARTER",)}
ODDS_VERSION = 3  # 2 = tutte le linee, 1o tempo/1o quarto, Sisal; 3 = + riepilogo di tutti i bookmaker
FEED_SIGN_DEFAULT = "SW9D1eZo"
SEASONS = {"2021-22": "172", "2022-23": "176", "2023-24": "183",
           "2024-25": "184", "2025-26": "187", "2026-27": "190"}
STATUS_SCHEDULED, STATUS_FINISHED = 1, 3
DATA_DIR = pathlib.Path("data/diretta_nba")


class Ctx:
    def __init__(self):
        self.t0 = time.time()
        self.lines = []
        self.ok = 0
        self.fail = 0
        self.sign = FEED_SIGN_DEFAULT
        self.pause = 0.7
        self.statuses = {}
        self.book_names = {}   # id bookmaker -> nome, letto dalle risposte
        self.sisal_warned = False


CTX = Ctx()
RAW_LAST = {"entries": None}  # voci Bet365 grezze dell'ultima risposta (per i campioni)
SEASON_FILE_RE = re.compile(r"^\d{4}-\d{2}$")


def log(msg):
    print(msg, flush=True)
    CTX.lines.append(str(msg))


# ----------------------------------------------------------------- rete
def http_get(url, headers=None, timeout=90, attempts=4):
    h = {"User-Agent": UA, "Accept-Language": "it-IT,it;q=0.9", "Accept": "*/*"}
    if headers:
        h.update(headers)
    last = (None, "nessuna risposta")
    for i in range(attempts):
        req = urllib.request.Request(url, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                text = r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
                CTX.ok += 1
                return r.status, text
        except urllib.error.HTTPError as e:
            last = (e.code, "")
            if e.code in (429, 500, 502, 503, 504) and i < attempts - 1:
                time.sleep(2 * (i + 1) ** 2 + random.random())
                continue
            break
        except Exception as e:
            last = (None, "%s: %s" % (type(e).__name__, e))
            if i < attempts - 1:
                time.sleep(2 * (i + 1) ** 2)
                continue
    CTX.fail += 1
    return last


def feed_headers():
    return {"x-fsign": CTX.sign, "Referer": BASE + "/", "Origin": BASE}


def find_sign(html):
    m = re.search(r"feed_sign[\"']?\s*[:=]\s*[\"']([A-Za-z0-9]{4,20})", html or "")
    return m.group(1) if m else None


# --------------------------------------------------------------- parsing
def parse_feed(text):
    """Record evento del feed (delimitatori ~ ¬ ÷, anche dentro stringhe JS con backslash)."""
    recs, stage = [], None
    for chunk in re.split(r"\\?~", text or ""):
        if chunk.startswith("ZA÷"):
            stage = chunk[3:].split("¬", 1)[0]
        elif chunk.startswith("AA÷"):
            parts = chunk.split("¬")
            f = {"AA": parts[0][3:]}
            for p in parts[1:]:
                if "÷" in p:
                    k, v = p.split("÷", 1)
                    f.setdefault(k, v)
            f["_stage"] = stage
            recs.append(f)
    return recs


def num(x):
    return int(x) if isinstance(x, str) and re.fullmatch(r"-?\d+", x) else None


def to_float(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def to_game(rec):
    gid = rec.get("AA", "")
    ts = num(rec.get("AD"))
    if not re.fullmatch(r"[A-Za-z0-9]{6,12}", gid) or ts is None:
        return None
    g = {"id": gid, "ts": ts, "st": num(rec.get("AB")),
         "hn": rec.get("AE") or rec.get("CX"), "an": rec.get("AF"),
         "ha": rec.get("WM"), "aa": rec.get("WN"),
         "hp": rec.get("JA"), "ap": rec.get("JB"),
         "hid": rec.get("PX"), "aid": rec.get("PY"),
         "hs": num(rec.get("AG")), "as": num(rec.get("AH")),
         "stg": rec.get("_stage")}
    qh = [num(rec.get(k)) for k in ("BA", "BC", "BE", "BG")]
    qa = [num(rec.get(k)) for k in ("BB", "BD", "BF", "BH")]
    if None not in qh + qa:
        g["qh"], g["qa"] = qh, qa
    return g


def merge_game(old, new):
    """Aggiorna senza mai sostituire un dato valido con un valore vuoto."""
    if old is None:
        return dict(new)
    for k, v in new.items():
        if v is None or v == "":
            continue
        old[k] = v
    return old


# ------------------------------------------------------------------ quote
def hval(h):
    if isinstance(h, dict):
        return to_float(h.get("value"))
    return to_float(h)


def bookmaker_names(fo):
    out = {}
    try:
        for b in ((fo.get("settings") or {}).get("bookmakers") or []):
            bm = b.get("bookmaker") or {}
            if bm.get("id") is not None:
                out[str(bm["id"])] = str(bm.get("name") or "")
    except Exception:
        pass
    return out


def sisal_id():
    forced = os.environ.get("SISAL_ID", "").strip()
    if forced:
        return forced
    for i, n in CTX.book_names.items():
        if "sisal" in n.lower():
            return i
    return None


def _entries(odds, bm, btype, scopes):
    """Voci del bookmaker per tipo di scommessa, nel primo periodo disponibile fra `scopes`."""
    mine = [o for o in odds if str(o.get("bookmakerId")) == str(bm) and o.get("bettingType") == btype]
    for sc in scopes:
        sel = [o for o in mine if o.get("bettingScope") == sc]
        if sel:
            return sel, sc
    return [], None


def _parse_ml(ent, hp, ap, allow_draw):
    for e in ent:
        sides = {}
        for it in e.get("odds") or []:
            pid = it.get("eventParticipantId")
            v = to_float(it.get("value"))
            if v is None:
                continue
            side = "h" if pid and pid == hp else "a" if pid and pid == ap else "d" if allow_draw else None
            if side and side not in sides:
                sides[side] = {"o": to_float(it.get("opening")), "v": v, "r": (it.get("result") or "")[:1]}
        if "h" in sides and "a" in sides:
            return sides
    return None


def _parse_ou(ent):
    lines = {}
    for e in ent:
        for it in e.get("odds") or []:
            line = hval(it.get("handicap"))
            sel = str(it.get("selection") or "").upper()
            v = to_float(it.get("value"))
            if line is None or sel not in ("OVER", "UNDER") or v is None:
                continue
            row = lines.setdefault(line, [line, None, None, None, None, 1])
            i = 1 if sel == "OVER" else 3
            row[i], row[i + 1] = to_float(it.get("opening")), v
            if it.get("active") is False:
                row[5] = 0
    return [lines[k] for k in sorted(lines)]


def _parse_ah(ent, hp, ap):
    lines = {}
    for e in ent:
        for it in e.get("odds") or []:
            pid = it.get("eventParticipantId")
            hv = hval(it.get("handicap"))
            v = to_float(it.get("value"))
            if hv is None or v is None or not pid:
                continue
            if pid == hp:
                key, i = hv, 1
            elif pid == ap:
                key, i = -hv, 3
            else:
                continue
            row = lines.setdefault(key, [key, None, None, None, None, 1])
            row[i], row[i + 1] = to_float(it.get("opening")), v
            if it.get("active") is False:
                row[5] = 0
    return [lines[k] for k in sorted(lines)]


def market_for(odds, bm, scopes, hp, ap):
    """Mercati di un bookmaker in un periodo: ml (1X2 / vincente), ou, ah. None se non c'e' nulla."""
    scs, ml = {}, None
    for bt in ("HOME_AWAY", "HOME_DRAW_AWAY"):
        ent, sc = _entries(odds, bm, bt, scopes)
        ml = _parse_ml(ent, hp, ap, bt == "HOME_DRAW_AWAY")
        if ml:
            scs["ml"] = sc
            break
    ent, sc = _entries(odds, bm, "OVER_UNDER", scopes)
    ou = _parse_ou(ent)
    if ou:
        scs["ou"] = sc
    ent, sc = _entries(odds, bm, "ASIAN_HANDICAP", scopes)
    ah = _parse_ah(ent, hp, ap)
    if ah:
        scs["ah"] = sc
    if ml is None and not ou and not ah:
        return None
    return {"ml": ml, "ou": ou, "ah": ah, "sc": next(iter(scs.values())), "scs": scs}


def compact_market(m):
    """Riepilogo di un mercato: ml [h_ap, h_ch, a_ap, a_ch]; ou/ah [linea_ap, q1_ap, q2_ap, linea_ch, q1_ch, q2_ch, n_linee, linea_attiva]."""
    out = {}
    ml = (m or {}).get("ml") or {}
    if "h" in ml and "a" in ml:
        out["ml"] = [ml["h"].get("o"), ml["h"].get("v"), ml["a"].get("o"), ml["a"].get("v")]
    for k in ("ou", "ah"):
        rows = (m or {}).get(k) or []
        if not rows:
            continue
        o, c = main_line(rows, True), main_line(rows)
        act = [r[0] for r in rows if len(r) > 5 and r[5] == 1]
        out[k] = [o[0] if o else None, o[1] if o else None, o[3] if o else None,
                  c[0] if c else None, c[2] if c else None, c[4] if c else None,
                  len(rows), round(sum(act) / len(act), 3) if act else None]
    return out


def extract_odds(obj, game):
    """Da una risposta 'oce': Bet365 partita intera (ml, ou, ah) + 'x' con 1o tempo, 1o quarto e Sisal."""
    fo = ((obj or {}).get("data") or {}).get("findOddsByEventId")
    if not isinstance(fo, dict):
        return None
    CTX.book_names.update(bookmaker_names(fo))
    odds = fo.get("odds") or []
    hp, ap = game.get("hp"), game.get("ap")
    sid = sisal_id()
    if sid is None and CTX.book_names and not CTX.sisal_warned:
        CTX.sisal_warned = True
        log("ATTENZIONE: Sisal non trovato fra i bookmaker: %s" % ", ".join(sorted(CTX.book_names.values())))
    main = market_for(odds, BOOKMAKER_ID, SCOPE_SETS["full"], hp, ap)
    extra = {}
    for key, bm in (("b365", BOOKMAKER_ID), ("sisal", sid)):
        if not bm:
            continue
        for sk, scopes in SCOPE_SETS.items():
            if key == "b365" and sk == "full":
                continue
            m = market_for(odds, bm, scopes, hp, ap)
            if m:
                m.pop("sc", None)
                extra.setdefault(key, {})[sk] = {k: v for k, v in m.items() if v}
    bk = {}
    for bid in sorted({str(o.get("bookmakerId")) for o in odds if o.get("bookmakerId") is not None}):
        cm = compact_market(market_for(odds, bid, SCOPES, hp, ap))
        if cm:
            bk[bid] = cm
    if main is None and "b365" not in extra:
        return None   # nessuna quota Bet365: la partita resta 'senza quote' come prima
    out = {"ml": None, "ou": [], "ah": [], "sc": None, "scs": {}}
    if main:
        out.update(main)
    if extra:
        out["x"] = extra
    if bk:
        out["bk"] = bk
    out["v"] = ODDS_VERSION
    out["t"] = int(time.time())
    return out


def main_line(rows, opening=False):
    """Linea principale: quella con le due quote piu' vicine fra loro (a parita', la piu' centrale)."""
    ia, ib = (1, 3) if opening else (2, 4)
    ok = [r for r in rows if r[ia] is not None and r[ib] is not None]
    if not ok:
        return None
    lines = sorted(r[0] for r in rows)
    med = lines[len(lines) // 2]
    return min(ok, key=lambda r: (round(abs(r[ia] - r[ib]), 6), abs(r[0] - med)))


def closing_rows(rows):
    """Righe in vigore alla chiusura (flag 'attivo'); se manca il flag, la linea principale per prezzi."""
    act = [r for r in rows or [] if len(r) > 5 and r[5] == 1]
    if act:
        return act
    m = main_line(rows or [])
    return [m] if m else []


def mean_or_none(vals):
    vals = [v for v in vals if v is not None]
    return round(sum(vals) / len(vals), 4) if vals else None


def game_phase(stage, home="", away=""):
    st = (stage or "").lower()
    if "all-star" in st or "all star" in st or "allstar" in st or "star game" in st or "rising" in st:
        return "allstar"
    h, a = (home or "").lower(), (away or "").lower()
    if h.startswith("team ") or a.startswith("team ") or h in ("usa", "world") or a in ("usa", "world"):
        return "allstar"
    if "prepar" in st or "pre-season" in st or "preseason" in st:
        return "preseason"
    if "play off" in st or "playoff" in st or "play-off" in st:
        return "playoff"
    if "play in" in st or "play-in" in st:
        return "playin"
    return "regular" if st else ""


def needs_odds(g):
    """Partita finita da controllare: mai controllata o controllata con una versione vecchia dei dati."""
    return not g.get("oc") or g.get("ov") != ODDS_VERSION


def ml_consistent(game, odds):
    """True/False se l'esito WON/LOST delle quote coincide col punteggio; None se non verificabile."""
    ml = (odds or {}).get("ml")
    if not ml or game.get("hs") is None or game.get("as") is None or game["hs"] == game["as"]:
        return None
    home_won = game["hs"] > game["as"]
    rh, ra = ml["h"].get("r"), ml["a"].get("r")
    if rh in ("W", "L") and ra in ("W", "L"):
        return (rh == "W") == home_won and (ra == "W") == (not home_won)
    return None


def snapshot_row(odds, t):
    ml = odds.get("ml") or {}
    ou = main_line(odds.get("ou") or [])
    ah = main_line(odds.get("ah") or [])
    return [t,
            (ml.get("h") or {}).get("v"), (ml.get("a") or {}).get("v"),
            ou[0] if ou else None, ou[2] if ou else None, ou[4] if ou else None,
            ah[0] if ah else None, ah[2] if ah else None, ah[4] if ah else None,
            ((((odds.get("x") or {}).get("sisal") or {}).get("full") or {}).get("ml") or {}).get("h", {}).get("v"),
            ((((odds.get("x") or {}).get("sisal") or {}).get("full") or {}).get("ml") or {}).get("a", {}).get("v")]


# Gruppi di bookmaker con quote quasi sempre identiche (da catalogo, da confermare con i dati): clone -> principale
CLONI_NOTI = {"199": "159", "335": "188", "823": "188", "467": "188"}
LIVE_COLS = ["ml_h", "ml_a", "ou_linea", "ou_over", "ou_under", "ah_linea", "ah_h", "ah_a"]


def live_row(g, odds, t, skip_clones=False):
    """Una rilevazione prematch di TUTTI i bookmaker, per file che si accoda: {g, t, s, b: {id: [ml_h, ml_a, ou_l, ou_o, ou_u, ah_l, ah_h, ah_a]}}.
    I valori sono le quote correnti (colonna 'chiusura' del riepilogo, in prematch = quota di adesso)."""
    b = {}
    for bid, cm in ((odds or {}).get("bk") or {}).items():
        if skip_clones and bid in CLONI_NOTI:
            continue
        ml = cm.get("ml") or [None] * 4
        ou = cm.get("ou") or [None] * 8
        ah = cm.get("ah") or [None] * 8
        row = [ml[1], ml[3], ou[3], ou[4], ou[5], ah[3], ah[4], ah[5]]
        if any(v is not None for v in row):
            b[bid] = row
    return {"g": g["id"], "t": t, "s": g.get("ts"), "b": b} if b else None


def append_live(rows, data_dir=None):
    rows = [r for r in rows if r]
    if not rows:
        return
    d = pathlib.Path(data_dir or DATA_DIR) / "live"
    d.mkdir(parents=True, exist_ok=True)
    by_day = collections.defaultdict(list)
    for r in rows:
        by_day[datetime.datetime.fromtimestamp(r["t"], datetime.timezone.utc).strftime("%Y-%m-%d")].append(r)
    for day, rs in by_day.items():
        with open(d / (day + ".jsonl"), "a", encoding="utf-8") as f:
            for r in rs:
                f.write(json.dumps(r, separators=(",", ":")) + "\n")


def fetch_odds(event_id, game):
    """(kind, odds): kind = ok | none | http | format."""
    q = ("?_hash=oce&eventId=%s&projectId=400&geoIpCode=IT&geoIpSubdivisionCode=" % event_id)
    st, text = http_get(ODDS_URL + q, headers={"Origin": BASE, "Referer": BASE + "/",
                                               "Accept": "application/json"}, attempts=3)
    if st != 200:
        return "http", None
    try:
        obj = json.loads(text)
    except Exception:
        return "format", None
    if not isinstance(obj, dict) or "data" not in obj:
        return "format", None
    data = obj.get("data") or {}
    if "findOddsByEventId" not in data:
        return "format", None
    fo = data["findOddsByEventId"]
    if isinstance(fo, dict):
        CTX.book_names.update(bookmaker_names(fo))
        keep = {BOOKMAKER_ID, sisal_id()}
        RAW_LAST["entries"] = [o for o in fo.get("odds") or [] if str(o.get("bookmakerId")) in keep]
    else:
        RAW_LAST["entries"] = []
    odds = extract_odds(obj, game)
    return ("ok", odds) if odds else ("none", None)


# --------------------------------------------------------------- archivio
def season_label(dt=None):
    dt = dt or datetime.datetime.now(ROME)
    y = dt.year if dt.month >= 8 else dt.year - 1
    return "%d-%02d" % (y, (y + 1) % 100)


def load_season(label):
    p = DATA_DIR / ("%s.json" % label)
    if p.exists():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            d.setdefault("games", {})
            d.setdefault("meta", {})
            return d
        except Exception as e:
            raise SystemExit("ERRORE: archivio %s illeggibile (%s). Nessuna modifica fatta." % (p, e))
    return {"season": label, "sid": SEASONS.get(label), "meta": {}, "games": {}}


def save_season(arc):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    games = sorted(arc["games"].values(), key=lambda g: (g.get("ts") or 0, g["id"]))
    meta = arc.get("meta", {})
    if CTX.book_names:
        meta["bookmakers"] = CTX.book_names
    out = {"season": arc["season"], "sid": arc.get("sid"), "meta": meta,
           "games": {g["id"]: g for g in games}}
    p = DATA_DIR / ("%s.json" % arc["season"])
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, p)


def save_if_data(arc):
    """Non crea archivi vuoti: scrive solo se c'e' almeno una partita."""
    if arc["games"]:
        save_season(arc)


def upsert(arc, recs):
    n_new = 0
    for r in recs:
        g = to_game(r)
        if not g:
            continue
        CTX.statuses[g["st"]] = CTX.statuses.get(g["st"], 0) + 1
        if g["id"] not in arc["games"]:
            n_new += 1
        arc["games"][g["id"]] = merge_game(arc["games"].get(g["id"]), g)
    return n_new


def fetch_season_games(arc):
    """Elenco completo della stagione dai feed a pagine (parte 0 = piu' recente). (n_nuove, completo)."""
    sid = arc.get("sid")
    if not sid:
        return 0, False
    total = 0
    for part in range(40):
        url = "%s/x/feed/tr_%s_%s_%s_%s_%d_1_it_1" % (BASE, SPORT_ID, COUNTRY_ID, TOURNAMENT_ID, sid, part)
        st, text = http_get(url, headers=feed_headers())
        if st != 200:
            log("ERRORE HTTP %s sul feed stagione %s parte %d" % (st, arc["season"], part))
            return total, False
        recs = parse_feed(text)
        if not recs:
            return total, True
        total += upsert(arc, recs)
    return total, False


def process_final_odds(arc, todo, deadline, cap, stats, save_every=40, raw_limit=0):
    consec = 0
    for g in todo:
        if stats["done"] >= cap or time.time() > deadline:
            break
        kind, odds = fetch_odds(g["id"], g)
        stats["done"] += 1
        if kind == "http" or kind == "format":
            stats["err_" + kind] += 1
            consec += 1
            if consec >= 8:
                log("INTERROTTO: 8 errori consecutivi (possibile blocco o limite del servizio quote)")
                stats["aborted"] = True
                break
            continue
        consec = 0
        g["oc"] = int(time.time())
        g["ov"] = ODDS_VERSION
        if kind == "ok":
            g["odds"] = odds
            stats["ok"] += 1
            sample_raw(arc["season"], g, raw_limit)
            if ml_consistent(g, odds) is False:
                stats["ml_incoerenti"] += 1
                log("ATTENZIONE: esito moneyline non coerente col punteggio per %s" % g["id"])
        else:
            stats["none"] += 1
        if stats["done"] % save_every == 0:
            save_season(arc)
        time.sleep(CTX.pause + random.random() * 0.3)


def sample_raw(season, g, limit):
    """Salva le voci Bet365 grezze di una partita per stagione (max `limit` in totale)."""
    if limit <= 0 or not RAW_LAST["entries"]:
        return
    p = DATA_DIR / "raw_samples.json"
    try:
        cur = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except Exception:
        return
    if season in cur or len(cur) >= limit:
        return
    cur[season] = {"id": g["id"], "ts": g.get("ts"), "hp": g.get("hp"), "ap": g.get("ap"),
                   "hs": g.get("hs"), "as": g.get("as"), "entries": RAW_LAST["entries"]}
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cur, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _flat(rows, default=1.91):
    """True se almeno un prezzo e' diverso dal valore standard 1.91 (quota 'reale')."""
    for r in rows or []:
        for v in r[1:5]:
            if v is not None and abs(v - default) > 1e-9:
                return True
    return False


def write_quality():
    out = {}
    for p in sorted(DATA_DIR.glob("*.json")):
        if not SEASON_FILE_RE.match(p.stem):
            continue
        try:
            games = json.loads(p.read_text(encoding="utf-8")).get("games", {}).values()
        except Exception:
            continue
        games = list(games)
        fin = [g for g in games if g.get("st") == STATUS_FINISHED]
        checked = [g for g in fin if g.get("oc")]
        withodds = [g for g in checked if g.get("odds")]
        ml = [g for g in withodds if g["odds"].get("ml")]
        ou = [g for g in withodds if g["odds"].get("ou")]
        ah = [g for g in withodds if g["odds"].get("ah")]
        out[p.stem] = {
            "partite": len(games), "finite": len(fin), "controllate": len(checked),
            "con_quote_bet365": len(withodds), "con_moneyline": len(ml),
            "ml_quote_cambiate": len([g for g in ml if g["odds"]["ml"]["h"].get("o") != g["odds"]["ml"]["h"].get("v")]),
            "con_totale": len(ou), "totale_prezzi_non_standard": len([g for g in ou if _flat(g["odds"]["ou"])]),
            "righe_totale_medie": round(sum(len(g["odds"]["ou"]) for g in ou) / len(ou), 1) if ou else 0,
            "con_handicap": len(ah), "handicap_prezzi_non_standard": len([g for g in ah if _flat(g["odds"]["ah"])]),
            "righe_handicap_medie": round(sum(len(g["odds"]["ah"]) for g in ah) / len(ah), 1) if ah else 0,
            "con_primo_tempo_bet365": len([g for g in withodds if ((g["odds"].get("x") or {}).get("b365") or {}).get("h1")]),
            "con_primo_quarto_bet365": len([g for g in withodds if ((g["odds"].get("x") or {}).get("b365") or {}).get("q1")]),
            "con_sisal": len([g for g in withodds if (g["odds"].get("x") or {}).get("sisal")]),
            "versione_quote_2": len([g for g in fin if g.get("ov") == ODDS_VERSION]),
            "fasi": dict(collections.Counter(game_phase(g.get("stg"), g.get("hn"), g.get("an")) for g in games)),
            "stage": dict(collections.Counter(g.get("stg") for g in games)),
        }
    if out:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        (DATA_DIR / "quality.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def pick_spread(items, k):
    """Sceglie k partite equidistanti nel tempo."""
    items = sorted(items, key=lambda g: g.get("ts") or 0)
    if k <= 0 or k >= len(items):
        return items
    step = len(items) / float(k)
    return [items[int(i * step + step / 2)] for i in range(k)]


def new_stats():
    return {"done": 0, "ok": 0, "none": 0, "err_http": 0, "err_format": 0,
            "ml_incoerenti": 0, "aborted": False}


# ------------------------------------------------------------------ modi
def run_backfill(args):
    cur = season_label()
    names = [s.strip() for s in args.seasons.split(",") if s.strip()]
    if names == ["all"]:
        names = sorted((s for s in SEASONS if s != cur), reverse=True)
    deadline = CTX.t0 + args.max_minutes * 60
    stats, remaining, listed = new_stats(), 0, 0
    for name in names:
        if name not in SEASONS:
            log("Stagione sconosciuta: %s (valide: %s)" % (name, ", ".join(sorted(SEASONS))))
            continue
        if name == cur:
            log("Stagione %s: e' quella corrente, la gestisce la modalita' update" % name)
            continue
        arc = load_season(name)
        arc["sid"] = SEASONS[name]
        if not arc["meta"].get("list_done") or args.refresh_list:
            n, complete = fetch_season_games(arc)
            listed += n
            if complete:
                arc["meta"]["list_done"] = int(time.time())
            log("Stagione %s: elenco partite %s (+%d nuove, %d totali)" % (
                name, "completo" if complete else "INCOMPLETO", n, len(arc["games"])))
            save_if_data(arc)
        todo = sorted((g for g in arc["games"].values() if g.get("st") == STATUS_FINISHED and needs_odds(g)),
                      key=lambda g: -(g.get("ts") or 0))
        log("Stagione %s: %d partite finite da controllare" % (name, len(todo)))
        if args.order == "spread":
            todo = pick_spread(todo, args.per_season or len(todo))
        before = stats["done"]
        season_cap = stats["done"] + args.per_season if args.per_season else args.max_games
        process_final_odds(arc, todo, deadline, min(season_cap, args.max_games), stats, raw_limit=args.sample_raw)
        save_if_data(arc)
        remaining += len([g for g in arc["games"].values() if g.get("st") == STATUS_FINISHED and needs_odds(g)])
        log("Stagione %s: elaborate %d partite in questo giro" % (name, stats["done"] - before))
        if stats["aborted"]:
            break
    if stats["done"]:
        write_quality()
    return {"remaining": remaining, "progress": stats["done"] + listed, "stats": stats}


def snapshot_due(g, now):
    if g.get("st") != STATUS_SCHEDULED or not g.get("ts"):
        return False
    h = (g["ts"] - now) / 3600.0
    if h <= 0 or h > 48:
        return False
    snaps = g.get("snaps") or []
    if not snaps:
        return True
    gap = (now - snaps[-1][0]) / 60.0
    return gap >= intervallo_minimo(h, now)


def intervallo_minimo(h, now):
    """Minuti minimi fra due fotografie della stessa partita, con h = ore all'inizio. Nelle 6 ore prima dell'inizio, fra le 18:00
    e le 04:00 italiane, una fotografia ogni ~10 minuti (serve a misurare i ritardi dei book rispetto a Pinnacle); la soglia e'
    8 minuti perche' il coordinatore ripassa ogni ~5 minuti. Negli altri momenti restano le cadenze larghe."""
    if h > 24:
        return 360
    if h > 6:
        return 120
    try:
        from zoneinfo import ZoneInfo
        ore = datetime.datetime.fromtimestamp(now, ZoneInfo("Europe/Rome")).hour
    except Exception:
        ore = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).hour + 1
    if ore >= 18 or ore < 4:
        return 8
    return 45 if h > 1 else 12


def run_update(args):
    now = int(time.time())
    label = season_label()
    arc = load_season(label)
    arc["sid"] = SEASONS.get(label) or arc.get("sid")
    deadline = CTX.t0 + args.max_minutes * 60

    st, html = http_get(BASE + "/basket/usa/nba/calendario/")
    n_cal = 0
    if st == 200:
        sign = find_sign(html)
        if sign:
            CTX.sign = sign
        recs = parse_feed(html)
        if not recs:
            log("ATTENZIONE: pagina calendario scaricata ma senza partite riconoscibili (formato cambiato?)")
        n_cal = upsert(arc, recs)
        log("Calendario: %d record, %d partite nuove" % (len(recs), n_cal))
    else:
        log("ERRORE HTTP %s sulla pagina calendario" % st)

    hour = datetime.datetime.now(datetime.timezone.utc).hour
    if arc["sid"] and (not arc["meta"].get("list_done") or hour in (7, 12)):
        full = not arc["meta"].get("list_done")
        if full:
            n, complete = fetch_season_games(arc)
            if complete:
                arc["meta"]["list_done"] = now
        else:
            n = 0
            for part in (0, 1):
                u = "%s/x/feed/tr_%s_%s_%s_%s_%d_1_it_1" % (BASE, SPORT_ID, COUNTRY_ID, TOURNAMENT_ID, arc["sid"], part)
                s2, t2 = http_get(u, headers=feed_headers())
                if s2 == 200:
                    n += upsert(arc, parse_feed(t2))
                else:
                    log("ERRORE HTTP %s sul feed stagione parte %d" % (s2, part))
        log("Feed stagione %s: +%d partite nuove" % (label, n))

    # 1) quote finali delle partite finite
    stats = new_stats()
    todo = sorted((g for g in arc["games"].values() if g.get("st") == STATUS_FINISHED and needs_odds(g)),
                  key=lambda g: -(g.get("ts") or 0))
    process_final_odds(arc, todo, deadline, args.max_games, stats, raw_limit=args.sample_raw)

    # 2) rilevazioni prematch con orario
    snaps_done, snap_err, consec = 0, 0, 0
    live_rows = []
    kinds = collections.Counter()
    in_window = sum(1 for g in arc["games"].values() if g.get("st") == STATUS_SCHEDULED and g.get("ts") and 0 < (g["ts"] - now) / 3600.0 <= 48)
    n_due = sum(1 for g in arc["games"].values() if snapshot_due(g, now))
    for g in sorted(arc["games"].values(), key=lambda g: g.get("ts") or 0):
        if snaps_done >= 40 or time.time() > deadline or stats["aborted"]:
            break
        if not snapshot_due(g, now):
            continue
        kind, odds = fetch_odds(g["id"], g)
        kinds[kind] += 1
        if kind in ("http", "format"):
            snap_err += 1
            consec += 1
            if consec >= 8:
                log("INTERROTTO rilevazioni: 8 errori consecutivi")
                break
            continue
        consec = 0
        t = int(time.time())
        if kind == "ok":
            g["pre"] = odds
            g.setdefault("snaps", []).append(snapshot_row(odds, t))
            live_rows.append(live_row(g, odds, t, skip_clones=os.environ.get("ESCLUDI_CLONI") == "1"))
            snaps_done += 1
        else:
            g.setdefault("snaps", []).append([t] + [None] * 10)
        time.sleep(CTX.pause + random.random() * 0.3)

    save_if_data(arc)
    live_ok = [r for r in live_rows if r]
    append_live(live_ok)
    log("Fotografie: partite entro 48h %d, da fare %d, esiti %s, righe 'live' scritte %d" % (in_window, n_due, dict(kinds), len(live_ok)))
    if snaps_done and not live_ok:
        log("ATTENZIONE: fotografie fatte ma nessuna riga 'live' (riepilogo bookmaker assente nelle quote)")
    if hour == 7:
        export_csv()
        write_quality()
    remaining = len([g for g in arc["games"].values() if g.get("st") == STATUS_FINISHED and needs_odds(g)])
    return {"remaining": remaining, "progress": stats["done"] + snaps_done,
            "stats": stats, "snaps": snaps_done, "snap_err": snap_err}


def _ties(rows, opening):
    """Quante righe hanno la stessa distanza minima fra le due quote (1 = linea principale univoca)."""
    ia, ib = (1, 3) if opening else (2, 4)
    ok = [round(abs(r[ia] - r[ib]), 6) for r in rows if r[ia] is not None and r[ib] is not None]
    return ok.count(min(ok)) if ok else ""


def market_cols(prefix, m, pre=False):
    """Colonne piatte di un mercato {'ml','ou','ah'}; linea principale all'apertura e alla chiusura."""
    c = {}
    m = m or {}
    ml = m.get("ml") or {}
    for side in ("h", "d", "a"):
        if side in ml:
            c[prefix + "ml_%s_open" % side] = ml[side].get("o")
            c[prefix + "ml_%s_close" % side] = ml[side].get("v")
    for mk, na, nb in (("ou", "over", "under"), ("ah", "home", "away")):
        rows = m.get(mk) or []
        if not rows:
            continue
        o, cl, act = main_line(rows, True), main_line(rows), [r for r in rows if len(r) > 5 and r[5] == 1]
        c[prefix + mk + "_open_line"] = o[0] if o else ""
        c[prefix + mk + "_open_" + na] = o[1] if o else ""
        c[prefix + mk + "_open_" + nb] = o[3] if o else ""
        c[prefix + mk + "_close_line"] = cl[0] if cl else ""
        c[prefix + mk + "_close_" + na] = cl[2] if cl else ""
        c[prefix + mk + "_close_" + nb] = cl[4] if cl else ""
        c[prefix + mk + "_open_ties"] = _ties(rows, True)
        c[prefix + mk + "_close_ties"] = _ties(rows, False)
        c[prefix + mk + "_active_line"] = mean_or_none([r[0] for r in act]) if act else ""
        c[prefix + mk + "_n_active"] = len(act)
        c[prefix + mk + "_n_lines"] = len(rows)
        c[prefix + mk + "_min_line"] = min(r[0] for r in rows)
        c[prefix + mk + "_max_line"] = max(r[0] for r in rows)
        c[prefix + mk + "_prices_real"] = 1 if _flat(rows) else 0
    if m.get("scs"):
        c[prefix + "scope"] = "ot" if "FULL_TIME_OVER_TIME" in m["scs"].values() else \
            "ft" if "FULL_TIME" in m["scs"].values() else \
            "h1" if "FIRST_HALF" in m["scs"].values() else "q1" if "FIRST_QUARTER" in m["scs"].values() else ""
    return c


def game_row(arc, g):
    o = g.get("odds") or {}
    pre = g.get("pre") or {}
    dt = datetime.datetime.fromtimestamp(g["ts"], ROME) if g.get("ts") else None
    hs, as_ = g.get("hs"), g.get("as")
    qh, qa = g.get("qh"), g.get("qa")
    snaps = [x for x in (g.get("snaps") or []) if x and x[1] is not None]
    last = snaps[-1] if snaps else None
    row = {
        "season": arc.get("season"), "id": g["id"], "ts": g.get("ts"),
        "date_it": dt.strftime("%Y-%m-%d") if dt else "", "time_it": dt.strftime("%H:%M") if dt else "",
        "stage": g.get("stg") or "", "phase": game_phase(g.get("stg"), g.get("hn"), g.get("an")),
        "status": g.get("st"),
        "home": g.get("hn"), "away": g.get("an"), "home_abbr": g.get("ha"), "away_abbr": g.get("aa"),
        "home_pts": hs, "away_pts": as_,
        "total": (hs + as_) if hs is not None and as_ is not None else "",
        "margin": (hs - as_) if hs is not None and as_ is not None else "",
        "overtime": (1 if sum(qh) != hs or sum(qa) != as_ else 0) if qh and qa and hs is not None else "",
        "odds_checked": 1 if g.get("oc") else 0, "odds_version": g.get("ov") or 1,
    }
    if qh and qa:
        for i in range(4):
            row["q%d_home" % (i + 1)], row["q%d_away" % (i + 1)] = qh[i], qa[i]
        row["h1_home"], row["h1_away"] = qh[0] + qh[1], qa[0] + qa[1]
    if o:
        row.update(market_cols("b365_full_", {k: o.get(k) for k in ("ml", "ou", "ah", "scs")}))
        for bk in ("b365", "sisal"):
            for sk in ("full", "h1", "q1"):
                m = ((o.get("x") or {}).get(bk) or {}).get(sk)
                if m:
                    row.update(market_cols("%s_%s_" % (bk, sk), m))
    for bid, cm in sorted((o.get("bk") or {}).items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0):
        pf = "bk%s_" % bid
        if "ml" in cm:
            row.update({pf + "ml_h_open": cm["ml"][0], pf + "ml_h_close": cm["ml"][1],
                        pf + "ml_a_open": cm["ml"][2], pf + "ml_a_close": cm["ml"][3]})
        for k, (na, nb) in (("ou", ("over", "under")), ("ah", ("home", "away"))):
            if k in cm:
                v = cm[k]
                row.update({pf + k + "_open_line": v[0], pf + k + "_open_" + na: v[1], pf + k + "_open_" + nb: v[2],
                            pf + k + "_close_line": v[3], pf + k + "_close_" + na: v[4], pf + k + "_close_" + nb: v[5],
                            pf + k + "_n_lines": v[6], pf + k + "_active_line": v[7]})
    if pre:
        pm = pre.get("ml") or {}
        po, pa = main_line(pre.get("ou") or []), main_line(pre.get("ah") or [])
        sm = ((((pre.get("x") or {}).get("sisal") or {}).get("full") or {}).get("ml")) or {}
        row.update({"pre_b365_ml_h": (pm.get("h") or {}).get("v"), "pre_b365_ml_a": (pm.get("a") or {}).get("v"),
                    "pre_b365_ou_line": po[0] if po else "", "pre_b365_ou_over": po[2] if po else "",
                    "pre_b365_ou_under": po[4] if po else "",
                    "pre_b365_ah_line": pa[0] if pa else "", "pre_b365_ah_home": pa[2] if pa else "",
                    "pre_b365_ah_away": pa[4] if pa else "",
                    "pre_sisal_ml_h": (sm.get("h") or {}).get("v"), "pre_sisal_ml_a": (sm.get("a") or {}).get("v"),
                    "pre_t": (pre.get("t") or ""), "pre_hours_before": round((g["ts"] - pre["t"]) / 3600.0, 2)
                    if pre.get("t") and g.get("ts") else ""})
    row["n_snaps"] = len(g.get("snaps") or [])
    if last and g.get("ts"):
        row["last_snap_hours_before"] = round((g["ts"] - last[0]) / 3600.0, 2)
    return row


def _row_weight(r):
    """Per scegliere fra due righe duplicate: finita, con quote controllate, piu' campi pieni."""
    return (1 if r.get("status") == STATUS_FINISHED else 0, r.get("odds_checked") or 0,
            sum(1 for v in r.values() if v not in ("", None)))


def export_csv():
    rows = []
    for p in sorted(DATA_DIR.glob("*.json")):
        if not SEASON_FILE_RE.match(p.stem):
            continue
        try:
            arc = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for g in arc.get("games", {}).values():
            rows.append(game_row(arc, g))
    if not rows:
        log("Export: nessuna partita, file non scritto")
        return 0
    best = {}
    for r in rows:
        k = (r["date_it"], r["home"], r["away"])
        if k not in best or _row_weight(r) > _row_weight(best[k]):
            best[k] = r
    dropped = len(rows) - len(best)
    rows = list(best.values())
    rows.sort(key=lambda r: (r["ts"] or 0, r["id"]))
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    used = [k for k in cols if any(r.get(k) not in ("", None) for r in rows)]
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    p = DATA_DIR / "flat.csv"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=used, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in used})
    names = {}
    for q in sorted(DATA_DIR.glob("*.json")):
        if SEASON_FILE_RE.match(q.stem):
            try:
                names.update(json.loads(q.read_text(encoding="utf-8")).get("meta", {}).get("bookmakers") or {})
            except Exception:
                pass
    if names:
        (DATA_DIR / "bookmakers.json").write_text(json.dumps(names, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    log("Export: %d righe (%d duplicati scartati), %d colonne in %s" % (len(rows), dropped, len(used), p))
    return len(rows)


# ------------------------------------------------------------------ main
def write_outputs(res):
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write("remaining=%d\nprogress=%d\n" % (res.get("remaining", 0), res.get("progress", 0)))
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a", encoding="utf-8") as f:
            f.write("### Collector Diretta NBA\n\n" + "\n".join("- " + l for l in CTX.lines[-60:]) + "\n")


def main(argv=None):
    global DATA_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["backfill", "update", "export", "survey"], default="update")
    ap.add_argument("--seasons", default="2025-26")
    ap.add_argument("--max-games", type=int, default=600)
    ap.add_argument("--max-minutes", type=int, default=150)
    ap.add_argument("--refresh-list", action="store_true")
    ap.add_argument("--order", choices=["recent", "spread"], default="recent")
    ap.add_argument("--per-season", type=int, default=0)
    ap.add_argument("--sample-raw", type=int, default=0)
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    args = ap.parse_args(argv)
    DATA_DIR = pathlib.Path(args.data_dir)
    if args.mode == "survey":
        args.mode, args.seasons, args.order = "backfill", "all", "spread"
        args.per_season = args.per_season or 20
        args.sample_raw = args.sample_raw or 6
        args.max_games = max(args.max_games, 200)
    if args.sample_raw == 0 and args.mode in ("backfill", "update"):
        args.sample_raw = 6  # un campione grezzo per stagione, utile per controlli futuri
    if args.mode == "update" and args.max_games == 600:
        args.max_games = 150
    if args.mode == "update":
        args.max_minutes = min(args.max_minutes, 20)

    res = {"remaining": 0, "progress": 0}
    try:
        if args.mode == "backfill":
            res = run_backfill(args)
        elif args.mode == "update":
            res = run_update(args)
        else:
            export_csv()
            write_quality()
    except SystemExit:
        raise
    except Exception:
        log("ERRORE imprevisto:\n" + traceback.format_exc())
        write_outputs(res)
        return 1
    st = res.get("stats")
    if st:
        log("Quote: %d con Bet365, %d senza quote Bet365, %d errori HTTP, %d risposte in formato imprevisto, "
            "%d moneyline incoerenti" % (st["ok"], st["none"], st["err_http"], st["err_format"], st["ml_incoerenti"]))
    if args.mode == "update":
        log("Rilevazioni prematch: %d, errori %d" % (res.get("snaps", 0), res.get("snap_err", 0)))
    log("Codici stato visti: %s" % CTX.statuses)
    log("Richieste riuscite %d, fallite %d. Partite ancora senza controllo quote: %d" % (
        CTX.ok, CTX.fail, res.get("remaining", 0)))
    write_outputs(res)
    if CTX.ok == 0 and CTX.fail > 0:
        log("ERRORE: nessuna richiesta a Diretta.it riuscita; archivi lasciati intatti")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
