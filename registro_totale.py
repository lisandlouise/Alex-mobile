#!/usr/bin/env python3
"""Registro delle giocate FINTE (nessun denaro) - regola "TOTALE CON ASSENZE": Over sui punti totali (supplementari inclusi).

Per ogni partita NBA che inizia nelle prossime 30 ore, ad ogni esecuzione (ogni ~5 minuti la sera):
  - rotazione di ogni squadra = primi 8 per minuti medi (minimo 15; ultime 10 partite giocate con la squadra nella stessa
    stagione, almeno 3), come nel pacchetto assenze (box score ESPN in data/espn/box e box_recenti);
  - ASSENZE NUOVE = giocatori di rotazione dati OUT nel report infortuni ESPN che avevano GIOCATO l'ultima partita della squadra;
  - minuti_persi_nuovi = somma dei loro minuti medi per le DUE squadre insieme. I giocatori in dubbio (QUESTIONABLE, DOUBTFUL,
    DAY-TO-DAY) non contano: la loro somma e' in una colonna a parte (minuti_dubbi).
  - quando la somma supera 40 e quando supera 70 si registra una riga per soglia (data/registro/totale_assenze.csv)
    e si salvano le linee/quote Over di tutti i bookmaker italiani (ultima rilevazione Diretta con il suo orario) e di Pinnacle
    in data/registro/totale_quote.csv (formato lungo).
  - le quote si ripetono circa 60 minuti (t60) e 15 minuti (t15) prima dell'inizio se la somma supera ancora la soglia.
  - a partita finita (2h30 dopo l'inizio) si completa: chiusura Pinnacle, ultima Diretta, punti totali, esito dell'Over alla
    quota migliore registrata e CLV contro Pinnacle senza margine sulla STESSA linea (se la linea non c'e': nota 'linea_diversa').
  --prova : non scrive nulla; scrive data/registro/totale_prova.md con la situazione attuale di tutte le partite.
Quota "migliore": fra i bookmaker italiani con la stessa linea di riferimento (linea principale di Pinnacle se presente, altrimenti
la linea piu' comune) la quota Over piu' alta. Solo libreria standard. Esce sempre con 0.
"""
import csv, datetime, glob, json, os, pathlib, re, sys, time, traceback
from collections import Counter, deque
from zoneinfo import ZoneInfo

import registro as RG
from registro import key, iso, parse_ts, fnum, read_jsonl, diretta_id, get_json

DIR = pathlib.Path(os.environ.get("REGISTRO_DIR", "data/registro"))
CSV = DIR / "totale_assenze.csv"
QCSV = DIR / "totale_quote.csv"
ESPN_DIR = os.environ.get("ESPN_DIR", "data/espn")
LIVE_DIR = os.environ.get("DIRETTA_DIR", "data/diretta_nba")
PIN_DIR = os.environ.get("PIN_DIR", "data/pinnapi")
ET = ZoneInfo("America/New_York")
SCORE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?limit=100&dates="
SOGLIE = (40, 70)
FINESTRA, ROTAZIONE, MIN_MEDI, MIN_GIOCATE = 10, 8, 15.0, 3
ORIZZONTE = 12 * 3600  # si registrano solo le partite che iniziano entro 12 ore
MOMENTI = {"t60": (45, 75), "t15": (5, 25)}  # minuti prima dell'inizio (finestre larghe: il coordinatore fa un giro ogni qualche minuto)
BOOK = {"1119": "Admiralbet", "1185": "DAZN Bet", "1273": "Marathonbet", "159": "Sisal", "188": "GoldBet", "199": "SNAI",
        "322": "Eurobet", "335": "Lottomatica", "372": "WilliamHill", "419": "bet365.it", "467": "Planetwin365",
        "489": "Starvegas", "53": "bwin", "548": "Domusbet", "773": "Betsson", "823": "Betflag", "897": "Netwin"}
COLS = ["id", "data_us", "inizio_utc", "casa", "ospite", "partita", "soglia", "ora_registrazione_utc", "ora_report_utc",
        "minuti_persi_nuovi", "minuti_dubbi", "assenti_nuovi", "in_dubbio", "diretta_id", "n_book",
        "linea_rif", "best_book", "best_linea", "best_quota_over", "ora_quota_utc",
        "pin_linea", "pin_over", "pin_under", "pin_prob_over_senza_margine", "ora_pin_utc",
        "t60_min_persi", "t60_best_linea", "t60_best_quota", "t15_min_persi", "t15_best_linea", "t15_best_quota",
        "stato", "chiusura_pin_linea", "chiusura_pin_over", "chiusura_pin_under", "chiusura_pin_prob_over", "ora_pin_chiusura_utc",
        "ultima_diretta_linea_best_book", "ultima_diretta_quota_best_book", "ora_ultima_diretta_utc",
        "punti_totali", "esito_over", "profitto", "clv", "clv_nota", "clv_stesso_book",
        "ult_min_persi", "ora_ult_valutazione_utc",
        "fin_book", "fin_linea", "fin_quota", "fin_fonte", "fin_ora_utc", "fin_min_persi", "esito_fin", "profitto_fin"]
QCOLS = ["id_riga", "momento", "ora_utc", "min_a_inizio", "minuti_persi_nuovi", "bookmaker_id", "bookmaker", "linea", "quota_over", "quota_under",
         "ora_rilevazione_utc", "fonte"]
R = []


def log(m=""):
    print(m, flush=True)
    R.append(m)


def r4(x):
    return "" if x is None else round(x, 4)


# ------------------------------------------------------------------ calendario ESPN
def espn_giorno(day):
    """Partite ESPN della data USA (Eastern) `day`; None se la richiesta fallisce."""
    d = get_json(SCORE + day.strftime("%Y%m%d"))
    if d is None:
        return None
    out = []
    for ev in d.get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        st = (ev.get("status") or {}).get("type") or {}
        o = {"id": str(ev.get("id")), "start": parse_ts(ev.get("date")), "completed": bool(st.get("completed")),
             "state": st.get("state"), "home": None, "away": None, "ha": None, "aa": None, "hs": None, "as": None}
        for c in comp.get("competitors") or []:
            k = "home" if c.get("homeAway") == "home" else "away"
            t = c.get("team") or {}
            o[k] = t.get("displayName")
            o["ha" if k == "home" else "aa"] = t.get("abbreviation")
            o["hs" if k == "home" else "as"] = fnum(c.get("score"))
        if o["home"] and o["away"] and o["start"] and o["ha"] and o["aa"]:
            out.append(o)
    return out


def partite_prossime(now):
    d0 = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).astimezone(ET).date()
    evs, ids = [], set()
    for k in (0, 1):
        res = espn_giorno(d0 + datetime.timedelta(days=k))
        if res is None:
            log("calendario ESPN non letto per %s" % (d0 + datetime.timedelta(days=k)))
            continue
        for e in res:
            if e["id"] not in ids and now < e["start"] <= now + ORIZZONTE and e["state"] == "pre":
                ids.add(e["id"])
                evs.append(e)
    return sorted(evs, key=lambda e: e["start"])


def squadre_in_attesa(now):
    """Squadre con una partita GIA' INIZIATA (ultime 10 ore) il cui box score non e' ancora nei dati: non si sa chi ha giocato,
    quindi le assenze 'nuove' non si possono calcolare rispetto all'ultima partita giocata. Per loro non si registra."""
    d0 = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).astimezone(ET).date()
    ids = {str(g.get("e")) for g in leggi_box_stagione(now)}
    att = set()
    for k in (-1, 0, 1):
        for e in espn_giorno(d0 + datetime.timedelta(days=k)) or []:
            if e["state"] in ("in", "post") and now - 10 * 3600 < e["start"] < now and e["id"] not in ids:
                att.update((e["ha"], e["aa"]))
    return att


# ------------------------------------------------------------------ rotazione e assenze
def minuti(v):
    try:
        return int(str(v).split(":")[0])
    except (ValueError, TypeError):
        return 0


def leggi_box_stagione(now):
    dt = datetime.datetime.fromtimestamp(now, datetime.timezone.utc)
    y = dt.year if dt.month >= 8 else dt.year - 1
    lo, hi = "%d-08" % y, "%d-07" % (y + 1)
    viste, out = set(), []
    for sub in ("box", "box_recenti"):
        for f in sorted(glob.glob(os.path.join(ESPN_DIR, sub, "*.jsonl"))):
            if not (lo <= os.path.basename(f)[:7] <= hi):
                continue
            for g in read_jsonl(f):
                if g.get("e") in viste or g.get("st") in (1, "1"):
                    continue
                viste.add(g.get("e"))
                out.append(g)
    out.sort(key=lambda g: (g.get("d", ""), g.get("e", "")))
    return out


def stato_rotazione(now):
    """{squadra: {'n': partite, 'ultima': data, 'rot': [(pid, nome, media, giocato_ultima)]}} + nomi."""
    gioc, n_sq, ultima, nomi = {}, Counter(), {}, {}
    try:
        nomi.update(json.load(open(os.path.join(ESPN_DIR, "giocatori.json"), encoding="utf-8")))
        nomi.update(json.load(open(os.path.join(ESPN_DIR, "giocatori_recenti.json"), encoding="utf-8")))
    except (OSError, ValueError):
        pass
    for g in leggi_box_stagione(now):
        labels = g.get("L") or []
        if "MIN" not in labels:
            continue
        im = labels.index("MIN")
        for t in g.get("T") or []:
            sq = t.get("t")
            partite = {}
            for r in t.get("r", []):
                pid = r[0]
                vals = r[4:]
                m = 0 if r[2] else (minuti(vals[im]) if len(vals) > im else 0)
                partite[pid] = m
                s = gioc.get(pid)
                if s is None:
                    gioc[pid] = {"team": sq, "mins": deque(maxlen=FINESTRA), "last_idx": -9}
                elif s["team"] != sq:
                    s.update(team=sq, mins=deque(maxlen=FINESTRA), last_idx=-9)
            for pid, m in partite.items():
                if m > 0:
                    gioc[pid]["mins"].append(m)
                    gioc[pid]["last_idx"] = n_sq[sq]
            n_sq[sq] += 1
            ultima[sq] = g.get("d")
    out = {}
    for sq in n_sq:
        cand = sorted(((sum(s["mins"]) / len(s["mins"]), pid, s["last_idx"]) for pid, s in gioc.items()
                       if s["team"] == sq and len(s["mins"]) >= MIN_GIOCATE), reverse=True)
        rot = [(pid, nomi.get(pid, pid), media, last == n_sq[sq] - 1) for media, pid, last in cand[:ROTAZIONE] if media >= MIN_MEDI]
        out[sq] = {"n": n_sq[sq], "ultima": ultima.get(sq), "rot": rot}
    return out


def classifica(s):
    u = str(s or "").upper()
    if "OUT" in u:
        return "out"
    if any(k in u for k in ("QUESTIONABLE", "DOUBTFUL", "DAY")):
        return "dubbio"
    return "altro"


TXT_DUBBIO = re.compile(r"questionable|doubtful|probable|game[- ]time|day[- ]to[- ]day", re.I)
TXT_FUORI = re.compile(r"ruled out|will miss|\bout for\b|won'?t play|will not play|sidelined|surgery|inactive|out indefinitely", re.I)


def ultimo_giocato(now):
    """{pid: data USA dell'ultima partita in cui ha giocato (minuti > 0)} nella stagione in corso."""
    ult = {}
    for g in leggi_box_stagione(now):
        L = g.get("L") or []
        if "MIN" not in L:
            continue
        im = L.index("MIN")
        d = g.get("d") or ""
        for t in g.get("T") or []:
            for r in t.get("r", []):
                v = r[4:]
                if not r[2] and len(v) > im and minuti(v[im]) > 0 and d > ult.get(str(r[0]), ""):
                    ult[str(r[0])] = d
    return ult


def leggi_infortuni():
    """({pid: 'out'|'dubbio'|'altro'}, orario lettura UTC, Counter degli stati grezzi).
    ESPN lascia a volte lo stato 'Out' con una nota piu' recente o diversa: due correzioni (contate in Counter con chiavi '>...'):
      - nota che dice questionable/doubtful/probable/day-to-day e nessuna parola di assenza certa -> 'dubbio';
      - il giocatore ha giocato DOPO la data della nota -> la nota e' superata -> 'altro'."""
    try:
        st = json.load(open(os.path.join(ESPN_DIR, "infortuni", "stato.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}, None, Counter()
    try:
        ts = json.load(open(os.path.join(ESPN_DIR, "infortuni", "timestamp_espn.json"), encoding="utf-8")).get("letto_utc")
    except (OSError, ValueError):
        ts = None
    cls, grezzi, ult = {}, Counter(), None
    for pid, r in st.items():
        if r.get("gone"):
            continue
        grezzi[str(r.get("s"))] += 1
        c = classifica(r.get("s"))
        if c == "out":
            nota = r.get("c") or ""
            if TXT_DUBBIO.search(nota) and not TXT_FUORI.search(nota):
                c = "dubbio"
                grezzi[">dubbio per la nota"] += 1
            else:
                t = parse_ts(r.get("d"))
                if t:
                    if ult is None:
                        try:
                            ult = ultimo_giocato(time.time())
                        except Exception:
                            ult = {}
                    d_nota = datetime.datetime.fromtimestamp(t, datetime.timezone.utc).astimezone(ET).date().isoformat()
                    if ult.get(str(pid), "") > d_nota:
                        c = "altro"
                        grezzi[">ha giocato dopo la nota"] += 1
        cls[str(pid)] = c
    return cls, ts, grezzi


def assenze_squadra(rot, inj, sq):
    """Per una squadra: nuovi (OUT che hanno giocato l'ultima partita), noti (OUT che no), dubbi (in dubbio che hanno giocato)."""
    info = rot.get(sq)
    if not info:
        return None
    nuovi, noti, dubbi = [], [], []
    for pid, nome, media, giocato in info["rot"]:
        c = inj.get(str(pid))
        if c == "out":
            (nuovi if giocato else noti).append((nome, round(media, 1)))
        elif c == "dubbio" and giocato:
            dubbi.append((nome, round(media, 1)))
    return {"nuovi": nuovi, "noti": noti, "dubbi": dubbi,
            "min_nuovi": sum(m for _, m in nuovi), "min_noti": sum(m for _, m in noti), "min_dubbi": sum(m for _, m in dubbi)}


def descr(lista, sq):
    return "; ".join("%s (%s, %.0f)" % (n, sq, m) for n, m in lista)


# ------------------------------------------------------------------ quote
_LIVE = {}


def live_ultima(did, tmax):
    """(orario, {book: [ml_h, ml_a, ou_l, ou_o, ou_u, ...]}) ultima rilevazione Diretta con orario <= tmax e linee Over/Under."""
    if not did:
        return None
    best = None
    for k in range(0, 3):
        day = (datetime.datetime.fromtimestamp(tmax, datetime.timezone.utc) - datetime.timedelta(days=k)).strftime("%Y-%m-%d")
        if day not in _LIVE:
            _LIVE[day] = list(read_jsonl(os.path.join(LIVE_DIR, "live", day + ".jsonl")))
        for r in _LIVE[day]:
            if r.get("g") != did or r.get("t", 1e18) > tmax:
                continue
            if any(len(v) > 4 and v[2] is not None and v[3] is not None for v in (r.get("b") or {}).values()):
                if best is None or r["t"] > best[0]:
                    best = (r["t"], r["b"])
    return best


def libri_it(live):
    """[(book_id, linea, over, under)] dalla rilevazione Diretta."""
    out = []
    for bid, v in (live[1] if live else {}).items():
        if len(v) > 4 and fnum(v[2]) is not None and fnum(v[3]) and fnum(v[3]) > 1:
            out.append((bid, fnum(v[2]), fnum(v[3]), fnum(v[4])))
    return out


def pin_totali(home, away, start, tmax):
    """(orario, [[linea, over, under, max], ...]) ultima riga Pinnacle con orario <= tmax; periodo intero (supplementari inclusi)."""
    best = None
    for k in range(0, 5):
        day = (datetime.datetime.fromtimestamp(tmax, datetime.timezone.utc) - datetime.timedelta(days=k)).strftime("%Y-%m-%d")
        for r in read_jsonl(os.path.join(PIN_DIR, day + ".jsonl")):
            if key(r.get("casa")) != key(home) or key(r.get("ospite")) != key(away):
                continue
            ini = parse_ts(r.get("inizio"))
            if ini is not None and abs(ini - start) > 24 * 3600:
                continue
            t = parse_ts(r.get("t"))
            if t is None or t > tmax or (best and t <= best[0]):
                continue
            p = r.get("p") or {}
            per = p.get("num_0") or (list(p.values())[0] if p else {})
            tot = [x for x in (per or {}).get("tot") or [] if x and fnum(x[0]) is not None and fnum(x[1]) and fnum(x[2]) and x[1] > 1 and x[2] > 1]
            if tot:
                best = (t, tot)
    return best


def pin_principale(pin):
    """Linea principale = quella con over e under piu' vicini; a parita' il limite massimo piu' alto."""
    if not pin:
        return None
    return min(pin[1], key=lambda x: (abs(x[1] - x[2]), -(x[3] or 0)))


def prob_over(over, under):
    return (1 / over) / (1 / over + 1 / under)


def scegli_migliore(libri, linea_rif):
    """(book, linea, quota) con la quota Over piu' alta fra i book sulla linea di riferimento (altrimenti la piu' comune)."""
    if not libri:
        return None
    linea = linea_rif
    if linea is None or not any(abs(l - linea) < 1e-9 for _, l, _, _ in libri):
        linea = Counter(l for _, l, _, _ in libri).most_common(1)[0][0]
    cand = [x for x in libri if abs(x[1] - linea) < 1e-9]
    b = max(cand, key=lambda x: x[2])
    return b[0], b[1], b[2]


# ------------------------------------------------------------------ file
def load_csv(path):
    try:
        return list(csv.DictReader(open(path, encoding="utf-8")))
    except OSError:
        return []


def save_csv(path, cols, rows, sort=None):
    DIR.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in (sorted(rows, key=sort) if sort else rows):
            w.writerow(r)


def righe_quote(rid, momento, now, mancano, min_persi, libri, live, pin):
    out = []
    base = [rid, momento, iso(now), round(mancano), round(min_persi, 1)]
    for bid, linea, over, under in sorted(libri, key=lambda x: int(x[0]) if x[0].isdigit() else 0):
        out.append(base + [bid, BOOK.get(bid, bid), linea, over, under if under else "", iso(live[0]), "diretta"])
    if pin:
        for x in sorted(pin[1], key=lambda x: x[0]):
            out.append(base + ["pin", "Pinnacle", x[0], x[1], x[2], iso(pin[0]), "pinnacle"])
    return out


# ------------------------------------------------------------------ registrazione
def valuta(e, rot, inj):
    a = assenze_squadra(rot, inj, e["ha"])
    b = assenze_squadra(rot, inj, e["aa"])
    if a is None or b is None:
        return None
    return {"a": a, "b": b, "nuovi": a["min_nuovi"] + b["min_nuovi"], "dubbi": a["min_dubbi"] + b["min_dubbi"],
            "tx_nuovi": ", ".join(x for x in (descr(a["nuovi"], e["ha"]), descr(b["nuovi"], e["aa"])) if x),
            "tx_dubbi": ", ".join(x for x in (descr(a["dubbi"], e["ha"]), descr(b["dubbi"], e["aa"])) if x)}


def nuova_riga(e, soglia, now, v, ts_report, did, live, pin):
    libri = libri_it(live)
    pm = pin_principale(pin)
    best = scegli_migliore(libri, pm[0] if pm else None)
    data_us = datetime.datetime.fromtimestamp(e["start"], datetime.timezone.utc).astimezone(ET).date().isoformat()
    row = {"id": "%s_%d" % (e["id"], soglia), "data_us": data_us, "inizio_utc": iso(e["start"]), "casa": e["home"], "ospite": e["away"],
           "partita": "%s - %s" % (e["home"], e["away"]), "soglia": soglia, "ora_registrazione_utc": iso(now),
           "ora_report_utc": iso(ts_report) if ts_report else "", "minuti_persi_nuovi": round(v["nuovi"], 1),
           "minuti_dubbi": round(v["dubbi"], 1), "assenti_nuovi": v["tx_nuovi"], "in_dubbio": v["tx_dubbi"], "diretta_id": did,
           "n_book": len(libri), "stato": "aperta"}
    if pm:
        row.update({"pin_linea": pm[0], "pin_over": pm[1], "pin_under": pm[2], "pin_prob_over_senza_margine": r4(prob_over(pm[1], pm[2])),
                    "ora_pin_utc": iso(pin[0])})
        row["linea_rif"] = pm[0]
    if best:
        row.update({"best_book": BOOK.get(best[0], best[0]), "best_linea": best[1], "best_quota_over": best[2], "ora_quota_utc": iso(live[0])})
    return row


def cattura_momento(row, rid, mom, now, mancano, min_persi, e, did, qhave, qrows):
    """Salva le quote (Diretta e Pinnacle) di un momento (t60/t15) e i valori nella riga. Ritorna True se salvate."""
    live = live_ultima(did, now)
    pin = pin_totali(e["home"], e["away"], e["start"], now)
    if not (live or pin):
        return False
    libri = libri_it(live)
    pm = pin_principale(pin)
    b = scegli_migliore(libri, pm[0] if pm else fnum(row.get("linea_rif")))
    qrows += righe_quote(rid, mom, now, mancano, min_persi, libri, live, pin)
    qhave.add((rid, mom))
    row[mom + "_min_persi"] = round(min_persi, 1)
    if b:
        row[mom + "_best_linea"], row[mom + "_best_quota"] = b[1], b[2]
    return True


def registra(now, prova=False):
    evs = partite_prossime(now)
    inj, ts_report, grezzi = leggi_infortuni()
    log("infortuni: %d giocatori nel report (stati: %s), lettura %s" % (len(inj), dict(grezzi), iso(ts_report) if ts_report else "n/d"))
    rot = stato_rotazione(now)
    log("rotazione: %d squadre, partita piu' recente nei box %s" % (len(rot), max([r["ultima"] or "" for r in rot.values()] or [""])))
    attesa = squadre_in_attesa(now)
    if attesa:
        log("squadre con una partita iniziata e box non ancora disponibile: %s" % ", ".join(sorted(attesa)))
    rows = load_csv(CSV)
    have = {r["id"]: r for r in rows}
    qrows = []
    qhave = {(r["id_riga"], r["momento"]) for r in load_csv(QCSV)}
    log("partite nelle prossime %d ore: %d" % (ORIZZONTE // 3600, len(evs)))
    for e in evs:
        tag = "%s - %s" % (e["home"], e["away"])
        v = valuta(e, rot, inj)
        if v is None:
            log("  %s: squadre senza dati box, salto" % tag)
            continue
        in_att = sorted(s for s in (e["ha"], e["aa"]) if s in attesa)
        mancano = (e["start"] - now) / 60.0
        log("  %s (fra %.0f min): minuti persi nuovi %.1f, in dubbio %.1f%s%s" % (tag, mancano, v["nuovi"], v["dubbi"],
            " | " + v["tx_nuovi"] if v["tx_nuovi"] else "",
            " | IN ATTESA del box di %s: niente nuove registrazioni" % "/".join(in_att) if in_att else ""))
        did = diretta_id(e["home"], e["away"], e["start"])
        for soglia in SOGLIE:
            rid = "%s_%d" % (e["id"], soglia)
            row = have.get(rid)
            if row is None:
                if v["nuovi"] > soglia and not in_att:
                    live = live_ultima(did, now)
                    pin = pin_totali(e["home"], e["away"], e["start"], now)
                    row = nuova_riga(e, soglia, now, v, ts_report, did, live, pin)
                    row["ult_min_persi"], row["ora_ult_valutazione_utc"] = round(v["nuovi"], 1), iso(now)
                    have[rid] = row
                    rows.append(row)
                    qrows += righe_quote(rid, "registrazione", now, mancano, v["nuovi"], libri_it(live), live, pin) if live or pin else []
                    qhave.add((rid, "registrazione"))
                    log("    REGISTRO soglia %d: %d book, migliore %s %s @ %s, Pinnacle %s" % (soglia, row["n_book"], row.get("best_book", "-"),
                        row.get("best_linea", "-"), row.get("best_quota_over", "-"), row.get("pin_linea", "n/d")))
                else:
                    continue
            if row["stato"] != "aperta":
                continue
            if not in_att:  # ultima valutazione delle assenze prima dell'inizio (serve per la riga 'finale')
                row["ult_min_persi"], row["ora_ult_valutazione_utc"] = round(v["nuovi"], 1), iso(now)
            mp = fnum(row.get("ult_min_persi")) or fnum(row.get("minuti_persi_nuovi")) or 0.0
            # t60 / t15: sempre, anche se la soglia era gia' superata alla registrazione e anche se ora la somma e' scesa
            # (min_persi del momento e' nella riga: chi analizza filtra)
            for mom, (lo, hi) in MOMENTI.items():
                if lo <= mancano <= hi and (rid, mom) not in qhave:
                    if cattura_momento(row, rid, mom, now, mancano, mp, e, did, qhave, qrows):
                        log("    %s soglia %d: quote salvate (minuti persi %.1f)" % (mom, soglia, mp))
    if prova:
        return rows, qrows
    if qrows:
        old = load_csv(QCSV)
        save_csv(QCSV, QCOLS, old + [dict(zip(QCOLS, r)) for r in qrows])
    return rows, qrows


# ------------------------------------------------------------------ completamento
def calcola_fin(r, tot, start, qora):
    """Riga 'finale': la quota Over all'ULTIMA linea prima dell'inizio. Fonte: il momento t15 se salvato, altrimenti l'ultima
    rilevazione Diretta prima dell'inizio. L'esito della regola si valuta su questa (esito_fin / profitto_fin); il CLV e' solo informativo."""
    fin = None
    ql, qq = fnum(r.get("t15_best_linea")), fnum(r.get("t15_best_quota"))
    if ql is not None and qq:
        fin = (r.get("best_book") or "", ql, qq, "t15", qora.get((r["id"], "t15"), ""))
        mp = r.get("t15_min_persi")
    else:
        last = live_ultima(r.get("diretta_id"), start)
        if last:
            pin = pin_totali(r["casa"], r["ospite"], start, start)
            pm = pin_principale(pin)
            b = scegli_migliore(libri_it(last), pm[0] if pm else fnum(r.get("linea_rif")))
            if b:
                fin = (BOOK.get(b[0], b[0]), b[1], b[2], "ultima_diretta", iso(last[0]))
        mp = r.get("ult_min_persi") or r.get("minuti_persi_nuovi")
    if not fin:
        r["fin_fonte"] = "senza_quote"
        return
    r["fin_book"], r["fin_linea"], r["fin_quota"], r["fin_fonte"], r["fin_ora_utc"] = fin
    r["fin_min_persi"] = mp
    esito = "vinto" if tot > fin[1] else ("perso" if tot < fin[1] else "rimborso")
    r["esito_fin"] = esito
    r["profitto_fin"] = r4(fin[2] - 1 if esito == "vinto" else (-1.0 if esito == "perso" else 0.0))


def completa(rows, now):
    cache, cambiate = {}, 0
    qora = {(x["id_riga"], x["momento"]): x["ora_utc"] for x in load_csv(QCSV)}
    for r in rows:  # righe gia' chiuse prima dell'introduzione della riga 'finale': si ricalcola
        if r.get("stato") == "chiusa" and not r.get("fin_fonte") and r.get("punti_totali") not in (None, ""):
            st0 = parse_ts(r["inizio_utc"])
            if st0:
                calcola_fin(r, float(r["punti_totali"]), st0, qora)
                cambiate += 1
    for r in rows:
        if r.get("stato") != "aperta":
            continue
        start = parse_ts(r["inizio_utc"])
        if not start or now < start + 2.5 * 3600:
            continue
        d = datetime.date.fromisoformat(r["data_us"])
        if d not in cache:
            cache[d] = espn_giorno(d)
        evs = cache[d]
        if evs is None:
            continue
        e = next((x for x in evs if x["id"] == r["id"].split("_")[0]), None)
        if e and e["completed"] and e["hs"] is not None and e["as"] is not None:
            tot = e["hs"] + e["as"]
            pin = pin_totali(r["casa"], r["ospite"], start, start)
            pm = pin_principale(pin)
            if pm:
                r.update({"chiusura_pin_linea": pm[0], "chiusura_pin_over": pm[1], "chiusura_pin_under": pm[2],
                          "chiusura_pin_prob_over": r4(prob_over(pm[1], pm[2])), "ora_pin_chiusura_utc": iso(pin[0])})
            r["punti_totali"] = int(tot)
            q, linea = fnum(r.get("best_quota_over")), fnum(r.get("best_linea"))
            if q and linea is not None:
                esito = "vinto" if tot > linea else ("perso" if tot < linea else "rimborso")
                r["esito_over"] = esito
                r["profitto"] = r4(q - 1 if esito == "vinto" else (-1.0 if esito == "perso" else 0.0))
                if not pin:
                    r["clv_nota"] = "senza_pinnacle"
                else:
                    same = next((x for x in pin[1] if abs(x[0] - linea) < 1e-9), None)
                    if same:
                        r["clv"] = r4(q * prob_over(same[1], same[2]) - 1)
                        r["clv_nota"] = "ok"
                    else:
                        r["clv_nota"] = "linea_diversa"
                book_id = next((k for k, v in BOOK.items() if v == r.get("best_book")), None)
                last = live_ultima(r.get("diretta_id"), start)
                if last and book_id and book_id in last[1]:
                    v = last[1][book_id]
                    r["ultima_diretta_linea_best_book"], r["ultima_diretta_quota_best_book"] = v[2], v[3]
                    r["ora_ultima_diretta_utc"] = iso(last[0])
                    if fnum(v[2]) is not None and abs(fnum(v[2]) - linea) < 1e-9 and fnum(v[3]):
                        r["clv_stesso_book"] = r4(q / fnum(v[3]) - 1)
            else:
                r["clv_nota"] = "senza_quote_registrate"
            calcola_fin(r, tot, start, qora)
            r["stato"] = "chiusa"
            cambiate += 1
            log("  completata %s soglia %s: totale %d, esito %s, CLV %s (%s)" % (r["partita"], r["soglia"], tot, r.get("esito_over", "n/d"), r.get("clv") or "n/d", r.get("clv_nota", "")))
        elif now > start + 36 * 3600:
            r["stato"] = "senza_risultato"
            cambiate += 1
    return cambiate


def main():
    now = time.time()
    prova = "--prova" in sys.argv
    log("# Registro totale con assenze - %s UTC%s" % (iso(now), " (PROVA, nessuna scrittura)" if prova else ""))
    rows, qrows = registra(now, prova)
    if prova:
        DIR.mkdir(parents=True, exist_ok=True)
        (DIR / "totale_prova.md").write_text("\n".join(R) + "\n", encoding="utf-8")
        return
    n = completa(rows, now)
    save_csv(CSV, COLS, rows, sort=lambda r: (r.get("inizio_utc", ""), r["id"]))
    log("righe totali %d, nuove quote %d, completate %d" % (len(rows), len(qrows), n))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
