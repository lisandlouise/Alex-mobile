#!/usr/bin/env python3
"""Bot Telegram Eurolega (regola E1: testa a testa CASA con quota migliore >= 2,00). Specifica: claude/eurolega-bot-specifica.md.

Nessuna puntata automatica: il bot avvisa, calcola la puntata, registra quello che l'utente dichiara di aver giocato e fa i conti.
Lo richiama il coordinatore (continuo.py) ogni ~5 minuti di giorno/sera e ogni 30 minuti di notte. Ogni giro:
  1. legge i messaggi e i pulsanti (getUpdates) e li registra;
  2. invia anteprima (18:00 italiane, partite di domani), avviso (-60 minuti), aggiornamento (-25 minuti), "non piu' in regola";
  3. completa gli esiti con i risultati di Diretta.it;
  4. dopo le 8:30 italiane invia il riepilogo (e, il lunedi', ricalcola la cassa); controlla lo STOP.
Dati letti: data/diretta_eurolega/2026-27.json e data/diretta_eurolega/live/*.jsonl (scritti da collect_diretta_eurolega.py).
Dati scritti: data/eurolega/giocate.csv, data/eurolega/giocate_tutte.csv (registro unico, colonne comuni col tennis),
data/eurolega/bot_stato.json (e il file bot_da_salvare, che fa salvare subito al coordinatore).
Registro unico: /stato e il resoconto del lunedi' uniscono le giocate del repo tennis (giocate_tutte.csv, letto da GitHub; vedi registro_unico.py).

SECRETS: TELEGRAM_TOKEN_EL (un SECONDO bot Telegram, cosi' non si mescola con il bot props: due programmi che leggono gli stessi messaggi
se li "mangiano" a vicenda) e TELEGRAM_CHAT_ID (lo stesso del bot props). Senza TELEGRAM_CHAT_ID il bot risponde a chi gli scrive con il
suo chat id. Esce sempre con 0. Solo libreria standard.
"""
import csv, datetime, glob, json, math, os, pathlib, re, statistics, sys, time, traceback, urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import registro_unico as RU

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.chdir(RADICE)

# ------------------------------------------------------------------ PARAMETRI (si possono cambiare qui)
STAGIONE = os.environ.get("STAGIONE", "2026-27")
MODALITA_REALE_DA = os.environ.get("MODALITA_REALE_DA", "2027-01-01")   # prima di questa data (ora italiana): PROVA
QUOTA_MIN = float(os.environ.get("QUOTA_MIN", "2.00"))
A_MOD, B_MOD = float(os.environ.get("A_MOD", "1.03")), float(os.environ.get("B_MOD", "0.17"))
EV_MIN = float(os.environ.get("EV_MIN", "0.02"))            # per "gioca se quota >="
N_FISSE = int(os.environ.get("N_FISSE", "30"))               # prime giocate: puntata fissa
PUNTATA_FISSA = float(os.environ.get("PUNTATA_FISSA", "0.01"))
KELLY, STAKE_MIN, STAKE_MAX = 0.25, 0.005, 0.02
CASSA_PROVA = float(os.environ.get("CASSA_PROVA", "1000"))
ORA_ANTEPRIMA = int(os.environ.get("ORA_ANTEPRIMA", "18"))
ORA_RIEPILOGO = (8, 30)
ANTEPRIMA_QUOTA = 1.90
AVVISO_MIN, AGG_MIN = 60, 25                                 # minuti prima dell'inizio
SOGLIA_MOV = 0.15                                            # freccia su/giu'
SOGLIA_AGG = 0.10                                            # variazione quota che fa partire l'aggiornamento
STOP_GIOCATE, STOP_REND, STOP_CASSA = 50, -0.15, 0.25
TETTO_ESPOSIZIONE = 0.08                                     # somma delle puntate vere aperte (tutti i mercati) / cassa
# ------------------------------------------------------------------

TOKEN = os.environ.get("TELEGRAM_TOKEN_EL", "").strip()
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
EURO = pathlib.Path(os.environ.get("EURO_DIR", "data/diretta_eurolega"))
EL = pathlib.Path(os.environ.get("BOT_EL_DIR", "data/eurolega"))
STATO = EL / "bot_stato.json"
GIOCATE = EL / "giocate.csv"
FLAG = EL / "bot_da_salvare"
TUTTE = EL / "giocate_tutte.csv"
TN_COPIA = EL / "giocate_tennis_copia.csv"
ROME = ZoneInfo("Europe/Rome")
UTC = datetime.timezone.utc

# bookmaker dell'utente: id Diretta.it -> etichetta nel messaggio
ETICHETTE = {"419": "bet365", "159": "Sisal/PokerStars", "199": "Sisal/PokerStars",
             "188": "Betflag/Lottomatica", "823": "Betflag/Lottomatica", "335": "Betflag/Lottomatica"}
LETTERE = {"b": "bet365", "s": "Sisal/PokerStars", "p": "Sisal/PokerStars", "f": "Betflag/Lottomatica", "l": "Betflag/Lottomatica"}
COLONNE = ["data", "id", "casa", "ospite", "inizio_utc", "modalita", "quota_apertura_migliore", "quota_avviso", "book_avviso", "quota_presa",
           "book_preso", "importo", "ora_giocata_utc", "p_mercato", "p_modello", "ev", "movimento", "titolare_casa_fuori", "stato", "motivo",
           "punteggio", "esito", "profitto", "cassa_prima", "puntata_suggerita", "ora_avviso_utc", "quota_ultima", "profitto_teorico"]

AIUTO = ("Bot Eurolega. Comandi:\n/cassa 1000 - imposta la cassa\n/stato - giocate, rendimento, cassa\n/pausa e /riprendi - sospende o riattiva gli avvisi\n"
         "/motivo testo - motivo dell'ultima partita saltata\n/aiuto\n\nQuando premi ✅ Giocata scrivi: book quota importo, per esempio\n"
         "s 2,75 9   (b = bet365, s = Sisal/PokerStars, f = Betflag/Lottomatica). Senza importo vale la puntata suggerita; senza lettera vale il book dell'avviso.")


def log(m):
    print(m, flush=True)


def adesso():
    return time.time()


def roma(ts):
    return datetime.datetime.fromtimestamp(ts, ROME)


def iso(ts):
    return datetime.datetime.fromtimestamp(ts, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def da_iso(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).timestamp()


def it(x, d=2):
    return ("%.*f" % (d, x)).replace(".", ",")


def pct(x, d=0):
    return it(100 * x, d) + "%"


def num(s):
    try:
        return float(str(s).replace(",", "."))
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ Telegram
def tg(metodo, **dati):
    req = urllib.request.Request("https://api.telegram.org/bot%s/%s" % (TOKEN, metodo), data=json.dumps(dati).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read().decode("utf-8"))
        if not d.get("ok"):
            log("Telegram %s rifiutato: %s" % (metodo, str(d.get("description"))[:150]))
            return None
        return d.get("result")
    except Exception as e:  # il token non compare mai nel messaggio
        log("Telegram %s non riuscito: %s" % (metodo, type(e).__name__))
        return None


def invia(testo, tastiera=None, chat=None):
    dati = {"chat_id": chat or CHAT_ID, "text": testo[:3900], "disable_web_page_preview": True}
    if tastiera:
        dati["reply_markup"] = {"inline_keyboard": tastiera}
    return tg("sendMessage", **dati) is not None


# ------------------------------------------------------------------ stato e registro giocate
def carica_stato():
    st = {}
    try:
        st = json.loads(STATO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    for k, v in (("offset", 0), ("cassa_iniziale", None), ("cassa", None), ("cassa_max", None), ("pausa", False), ("stop", False),
                 ("attesa", None), ("avvisi", {}), ("anteprima", ""), ("riepilogo", ""), ("settimana", ""), ("ultimo_saltato", ""), ("scritto", False)):
        st.setdefault(k, v)
    return st


def salva_stato(st):
    EL.mkdir(parents=True, exist_ok=True)
    tmp = STATO.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, STATO)
    if st.get("scritto"):
        FLAG.write_text("1", encoding="utf-8")
    st["scritto"] = False


def leggi_giocate():
    if not GIOCATE.exists():
        return {}
    with open(GIOCATE, encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def scrivi_giocate(rows):
    EL.mkdir(parents=True, exist_ok=True)
    tmp = GIOCATE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNE, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in sorted(rows.values(), key=lambda r: (r["inizio_utc"], r["id"])):
            w.writerow(r)
    os.replace(tmp, GIOCATE)


# ------------------------------------------------------------------ dati di mercato
def carica_dati():
    try:
        arc = json.loads((EURO / ("%s.json" % STAGIONE)).read_text(encoding="utf-8"))
    except Exception as e:
        log("archivio non leggibile: %s" % e)
        return {}, {}
    live = {}
    for f in sorted(glob.glob(str(EURO / "live" / "*.jsonl")))[-6:]:
        for l in open(f, encoding="utf-8"):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            live.setdefault(r["g"], []).append(r)
    for rows in live.values():
        rows.sort(key=lambda r: r["t"])
    return arc.get("games", {}), live


def novig(a, b):
    if not a or not b or a <= 1 or b <= 1:
        return None
    pa, pb = 1 / a, 1 / b
    return pa / (pa + pb)


def regular_season(g):
    s = (g.get("stg") or "").lower()
    return not any(k in s for k in ("play", "final", "super", "star"))


def migliori(quote_per_book):
    """{etichetta: quota massima} fra i book dell'utente."""
    out = {}
    for bid, q in quote_per_book.items():
        e = ETICHETTE.get(bid)
        if e and q:
            out[e] = max(out.get(e, 0), q)
    return out


def foto(g, rows, ts_max):
    """Ultima fotografia con orario <= ts_max: dict con t, pm (probabilita' senza margine, mediana), quote dei book dell'utente."""
    ok = [r for r in rows if r["t"] <= ts_max and r["t"] < g["ts"]]
    if not ok:
        return None
    r = ok[-1]
    p, quote = [], {}
    for bid, v in r["b"].items():
        if v and v[0] and v[1]:
            x = novig(v[0], v[1])
            if x is not None:
                p.append(x)
            quote[bid] = v[0]
    if not p:
        return None
    mine = migliori(quote)
    return {"t": r["t"], "pm": statistics.median(p), "n_book": len(p), "mine": mine}


def apertura_migliore(g):
    bk = ((g.get("pre") or {}).get("bk")) or {}
    q = {}
    for bid, cm in bk.items():
        ml = cm.get("ml")
        if ml and len(ml) == 4 and ml[0]:
            q[bid] = ml[0]
    m = migliori(q)
    return max(m.values()) if m else None


def modello(pm):
    pm = min(max(pm, 0.01), 0.99)
    z = A_MOD * math.log(pm / (1 - pm)) + B_MOD
    return 1 / (1 + math.exp(-z))


def valuta(g, f, ap):
    """Tutti i numeri dell'avviso per una partita e una fotografia."""
    best_book, best_q = max(f["mine"].items(), key=lambda kv: kv[1]) if f["mine"] else (None, 0)
    p = modello(f["pm"])
    ev = p * best_q - 1 if best_q else None
    q_gioca = max(QUOTA_MIN, (1 + EV_MIN) / p)
    mov = "ferma"
    if ap and best_q:
        if best_q - ap >= SOGLIA_MOV - 1e-9:
            mov = "su"
        elif ap - best_q >= SOGLIA_MOV - 1e-9:
            mov = "giu"
    return {"book": best_book, "q": best_q, "pm": f["pm"], "p": p, "ev": ev, "q_gioca": q_gioca, "mov": mov, "ap": ap,
            "altri": sorted(((k, v) for k, v in f["mine"].items() if k != best_book), key=lambda kv: -kv[1]), "t_foto": f["t"],
            "in_regola": bool(best_q and best_q >= QUOTA_MIN - 1e-9)}


def modalita(ts):
    return "REALE" if roma(ts).strftime("%Y-%m-%d") >= MODALITA_REALE_DA else "PROVA"


def cassa_di(st, mod):
    return CASSA_PROVA if mod == "PROVA" else st.get("cassa")


def stake(st, mod, v, rows):
    """(importo in euro o None se manca la cassa, percentuale della cassa)."""
    n = sum(1 for r in rows.values() if r["modalita"] == mod and r["stato"] == "giocata")
    if n < N_FISSE:
        frac = PUNTATA_FISSA
    else:
        k = KELLY * (v["ev"] or 0) / (v["q"] - 1) if v["q"] > 1 else 0
        frac = min(max(k, STAKE_MIN), STAKE_MAX)
    c = cassa_di(st, mod)
    if not c:
        return None, frac
    imp = max(1, round(frac * c))
    if mod == "REALE":
        aperta = RU.esposizione_aperta(RU.da_el(rows) + _TN)
        margine = TETTO_ESPOSIZIONE * c - aperta
        if imp > margine:
            imp = max(0, int(margine))
            _ST["nota_tetto"] = "⚠️ Tetto di esposizione: puntate vere aperte %s € su un massimo di %s € (8%% della cassa): puntata ridotta a %d €." % (
                it(aperta, 0), it(TETTO_ESPOSIZIONE * c, 0), imp)
            frac = imp / c
    return imp, frac


# ------------------------------------------------------------------ messaggi
def nome_partita(g):
    return "%s – %s" % (g.get("hn"), g.get("an"))


def testo_avviso(g, v, mod, imp, frac, intest="", scaduta_min=None):
    ora = roma(g["ts"]).strftime("%H:%M")
    prefisso = "🏀🇪🇺 " + ("PROVA · " if mod == "PROVA" else "")
    righe = [prefisso + (intest + " " if intest else "") + "%s · %s" % (nome_partita(g), ora),
             "Casa sfavorita · mercato %s → modello %s" % (pct(v["pm"]), pct(v["p"]))]
    alt = " · ".join("%s %s" % (k, it(q)) for k, q in v["altri"])
    righe.append("Quota migliore: %s %s%s" % (v["book"], it(v["q"]), " (%s)" % alt if alt else ""))
    if v["ap"]:
        fr = {"su": "⬆️ (quota salita: segnale forte)", "giu": "⬇️ (quota scesa)", "ferma": "(ferma)"}[v["mov"]]
        righe.append("Apertura %s → ora %s %s" % (it(v["ap"]), it(v["q"]), fr))
    if imp is None:
        puntata = "Puntata: %s della cassa (imposta la cassa con /cassa 1000)" % pct(frac, 1)
    else:
        puntata = "Puntata: %d € (%s cassa)" % (imp, pct(frac, 1))
    righe.append("Valore %s%s · %s · Gioca se quota ≥ %s" % ("+" if v["ev"] >= 0 else "", pct(v["ev"]), puntata, it(v["q_gioca"])))
    if v["ev"] < EV_MIN:
        righe.append("⚠️ Valore sotto +%s: con questa quota la regola non basta, meglio aspettare o saltare" % pct(EV_MIN))
    if scaduta_min:
        righe.append("⚠️ Quote di %d minuti fa" % scaduta_min)
    nota = _ST.pop("nota_tetto", "")
    if nota:
        righe.append(nota)
    righe.append("Manca un titolare della casa? [Sì] [No]")
    return "\n".join(righe)


def tastiera_avviso(gid, completa=True):
    if not completa:
        return None
    return [[{"text": "Sì", "callback_data": "TS|" + gid}, {"text": "No", "callback_data": "TN|" + gid}],
            [{"text": "✅ Giocata", "callback_data": "G|" + gid}, {"text": "❌ Saltata", "callback_data": "S|" + gid}]]


# ------------------------------------------------------------------ avvisi
def riga_nuova(g, v, mod, imp, frac, ora_avviso):
    return {"data": roma(g["ts"]).strftime("%Y-%m-%d"), "id": g["id"], "casa": g.get("hn", ""), "ospite": g.get("an", ""), "inizio_utc": iso(g["ts"]),
            "modalita": mod, "quota_apertura_migliore": v["ap"] or "", "quota_avviso": v["q"], "book_avviso": v["book"], "quota_presa": "",
            "book_preso": "", "importo": "", "ora_giocata_utc": "", "p_mercato": round(v["pm"], 4), "p_modello": round(v["p"], 4),
            "ev": round(v["ev"], 4), "movimento": v["mov"], "titolare_casa_fuori": "", "stato": "senza_risposta", "motivo": "", "punteggio": "",
            "esito": "", "profitto": "", "cassa_prima": cassa_di_str(mod), "puntata_suggerita": imp if imp is not None else "",
            "ora_avviso_utc": iso(ora_avviso), "quota_ultima": "", "profitto_teorico": ""}


_ST = {}
_TN = []          # giocate del repo tennis (registro unico)
_TN_NOTA = ""


def cassa_di_str(mod):
    c = cassa_di(_ST, mod)
    return "" if c is None else round(c, 2)


def avvisi(st, now, games, live, rows):
    for gid, g in sorted(games.items(), key=lambda kv: kv[1].get("ts") or 0):
        if g.get("st") != 1 or not g.get("ts") or not regular_season(g):
            continue
        m = (g["ts"] - now) / 60.0                       # minuti all'inizio
        if m <= 5 or m > AVVISO_MIN + 3:
            continue
        a = st["avvisi"].get(gid)
        f = foto(g, live.get(gid, []), now)
        if not f:
            continue
        ap = apertura_migliore(g)
        v = valuta(g, f, ap)
        mod = modalita(g["ts"])
        eta = (now - f["t"]) / 60.0
        if a is None:
            if not v["in_regola"]:
                continue
            if eta > 30 and m > 40:
                continue                                  # quote vecchie: si aspetta la fotografia di -60
            imp, frac = stake(st, mod, v, rows)
            ok = invia(testo_avviso(g, v, mod, imp, frac, scaduta_min=int(eta) if eta > 30 else None), tastiera_avviso(gid))
            if ok:
                st["avvisi"][gid] = {"mod": mod, "t": now, "t_foto": f["t"], "q": v["q"], "book": v["book"], "in_regola": True, "fuori": False}
                rows[gid] = riga_nuova(g, v, mod, imp, frac, now)
                st["scritto"] = True
                log("avviso inviato: %s" % nome_partita(g))
            continue
        # gia' avvisata: aggiornamento (-25 minuti) o uscita dalla regola
        r = rows.get(gid)
        if f["t"] <= a["t_foto"]:
            continue
        if not v["in_regola"] and a.get("in_regola"):
            invia("🏀🇪🇺 %s%s · non più in regola: la quota migliore è scesa a %s (%s)." % ("PROVA · " if a["mod"] == "PROVA" else "", nome_partita(g), it(v["q"]), v["book"]))
            a["in_regola"], a["t_foto"], a["q"] = False, f["t"], v["q"]
            st["scritto"] = True
        elif v["in_regola"] and (not a.get("in_regola") or abs(v["q"] - a["q"]) >= SOGLIA_AGG - 1e-9) and m <= AGG_MIN + 7:
            imp, frac = stake(st, a["mod"], v, rows)
            libera = r is not None and r["stato"] == "senza_risposta"
            if invia(testo_avviso(g, v, a["mod"], imp, frac, intest="AGGIORNATO"), tastiera_avviso(gid, libera)):
                a["in_regola"], a["t_foto"], a["q"], a["book"] = True, f["t"], v["q"], v["book"]
                if r is not None and r["stato"] == "senza_risposta":
                    r.update(quota_avviso=v["q"], book_avviso=v["book"], p_mercato=round(v["pm"], 4), p_modello=round(v["p"], 4), ev=round(v["ev"], 4),
                             movimento=v["mov"], puntata_suggerita=imp if imp is not None else "")
                st["scritto"] = True
                log("aggiornamento inviato: %s" % nome_partita(g))


def anteprima(st, now, games, live):
    r = roma(now)
    oggi = r.strftime("%Y-%m-%d")
    if r.hour < ORA_ANTEPRIMA or st["anteprima"] == oggi:
        return
    domani = (r + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    righe = []
    for g in sorted(games.values(), key=lambda g: g.get("ts") or 0):
        if g.get("st") != 1 or not g.get("ts") or roma(g["ts"]).strftime("%Y-%m-%d") != domani or not regular_season(g):
            continue
        f = foto(g, live.get(g["id"], []), now)
        if not f or not f["mine"]:
            righe.append("%s · %s · quote non ancora disponibili" % (roma(g["ts"]).strftime("%H:%M"), nome_partita(g)))
            continue
        v = valuta(g, f, apertura_migliore(g))
        if v["q"] >= ANTEPRIMA_QUOTA:
            righe.append("%s · %s · quota casa %s (%s)%s" % (roma(g["ts"]).strftime("%H:%M"), nome_partita(g), it(v["q"]), v["book"],
                                                             " ✅ già in regola" if v["in_regola"] else " · vicina"))
    st["anteprima"] = oggi
    st["scritto"] = True
    mod = modalita(now + 86400)
    if righe:
        invia("🏀🇪🇺 %sAnteprima di domani\n%s\n(Solo informativo: l'avviso vero arriva un'ora prima di ogni partita.)" % ("PROVA · " if mod == "PROVA" else "", "\n".join(righe)))
    else:
        log("anteprima: nessuna partita vicina alla regola")


# ------------------------------------------------------------------ risposte dell'utente
def riga_giocata_da(st, gid, rows):
    return rows.get(gid)


def parse_giocata(testo, r, st):
    toks = testo.replace(",", ".").lower().split()
    book = None
    if toks and toks[0] in LETTERE:
        book = LETTERE[toks.pop(0)]
    nums = [num(t) for t in toks]
    if not nums or any(x is None for x in nums) or len(nums) > 2:
        return None
    q = nums[0]
    if not 1.2 <= q <= 60:
        return None
    imp = nums[1] if len(nums) > 1 else None
    return book or r.get("book_avviso") or "", q, imp


def risposta_testo(st, testo, now, rows):
    t = testo.strip()
    low = t.lower()
    if low.startswith("/cassa"):
        v = num(t[6:].strip()) if t[6:].strip() else None
        if v is None or v <= 0:
            invia("Scrivi per esempio: /cassa 1000")
            return
        st["cassa_iniziale"] = st["cassa"] = st["cassa_max"] = v
        st["stop"] = False
        invia("Cassa impostata a %s €." % it(v, 0))
    elif low.startswith("/stato"):
        global _TN, _TN_NOTA
        try:
            _TN, _TN_NOTA = RU.tennis(TN_COPIA, st, forza=True)
        except Exception:
            log("ERRORE lettura registro tennis:\n" + traceback.format_exc())
        invia(testo_stato(st, rows, now))
    elif low.startswith("/pausa"):
        st["pausa"] = True
        invia("Avvisi in pausa. Scrivi /riprendi per riattivarli.")
    elif low.startswith("/riprendi"):
        st["pausa"], st["stop"] = False, False
        invia("Avvisi riattivati.")
    elif low.startswith("/motivo"):
        gid = st.get("ultimo_saltato")
        if gid and gid in rows:
            rows[gid]["motivo"] = t[7:].strip()[:200]
            invia("Motivo registrato.")
        else:
            invia("Nessuna partita saltata da annotare.")
    elif low.startswith("/start") or low.startswith("/aiuto") or low.startswith("/help"):
        invia(AIUTO)
    elif st.get("attesa"):
        at = st["attesa"]
        r = rows.get(at["gid"])
        if r is None or now - at["t"] > 6 * 3600:
            st["attesa"] = None
            invia("La richiesta è scaduta. Premi di nuovo ✅ Giocata sull'avviso.")
            return
        p = parse_giocata(t, r, st)
        if not p:
            invia("Non ho capito. Scrivi per esempio: s 2,75 9  (book quota importo)")
            return
        book, q, imp = p
        if imp is None:
            imp = num(r.get("puntata_suggerita"))
        if imp is None:
            invia("Manca l'importo (e la cassa non è impostata). Scrivi per esempio: s 2,75 9")
            return
        r.update(stato="giocata", quota_presa=q, book_preso=book, importo=imp, ora_giocata_utc=iso(now), cassa_prima=cassa_di_str(r["modalita"]))
        st["attesa"] = None
        invia("✅ Registrata%s: %s @ %s su %s, %s €." % (" (PROVA)" if r["modalita"] == "PROVA" else "", "%s – %s" % (r["casa"], r["ospite"]), it(q), book, it(imp, 0 if imp == int(imp) else 2)))
    else:
        invia("Non ho una giocata in attesa. Premi ✅ Giocata su un avviso, oppure /aiuto.")
    st["scritto"] = True


def risposta_pulsante(st, cb, now, rows):
    azione, _, gid = (cb.get("data") or "").partition("|")
    r = rows.get(gid)
    tg("answerCallbackQuery", callback_query_id=cb["id"])
    if r is None:
        invia("Questa partita non è più nel registro.")
        return
    if azione == "G":
        st["attesa"] = {"gid": gid, "t": now}
        invia("Scrivi: book quota importo, per esempio  s 2,75 9\n(b = bet365, s = Sisal/PokerStars, f = Betflag/Lottomatica; senza importo vale %s)." %
              ("%s €" % r["puntata_suggerita"] if r.get("puntata_suggerita") != "" else "la puntata suggerita"))
    elif azione == "S":
        if r["stato"] == "senza_risposta":
            r["stato"] = "saltata"
        st["ultimo_saltato"] = gid
        st["attesa"] = None
        invia("❌ Saltata: %s – %s. Se vuoi, scrivi /motivo seguito dal motivo." % (r["casa"], r["ospite"]))
    elif azione in ("TS", "TN"):
        r["titolare_casa_fuori"] = "si" if azione == "TS" else "no"
    st["scritto"] = True


def leggi_messaggi(st, now, rows):
    ups = tg("getUpdates", offset=st["offset"], timeout=0, allowed_updates=["message", "callback_query"])
    for u in ups or []:
        st["offset"] = u["update_id"] + 1
        cb, msg = u.get("callback_query"), u.get("message")
        chat = str(((cb or {}).get("message") or {}).get("chat", {}).get("id") or (msg or {}).get("chat", {}).get("id") or "")
        if chat != CHAT_ID:
            continue
        try:
            if cb:
                risposta_pulsante(st, cb, now, rows)
            elif msg and msg.get("text"):
                risposta_testo(st, msg["text"], now, rows)
        except Exception:
            log("ERRORE su un messaggio:\n" + traceback.format_exc())


def configurazione(st):
    ups = tg("getUpdates", offset=st["offset"], timeout=0, allowed_updates=["message"])
    for u in ups or []:
        st["offset"] = u["update_id"] + 1
        chat = str(((u.get("message") or {}).get("chat") or {}).get("id") or "")
        if chat:
            invia("Il tuo chat id è: %s\nÈ lo stesso del bot props: TELEGRAM_CHAT_ID nei Secrets del repo." % chat, chat=chat)
    salva_stato(st)


# ------------------------------------------------------------------ esiti, conti, riepilogo
def best_ultima(g, rows_live):
    f = foto(g, rows_live, g["ts"] - 1)
    return max(f["mine"].values()) if f and f["mine"] else None


def aggiorna_esiti(st, now, games, live, rows):
    cambi = 0
    for gid, r in rows.items():
        g = games.get(gid)
        if not g or r["esito"]:
            continue
        if r.get("quota_ultima") == "":
            q = best_ultima(g, live.get(gid, [])) if g.get("ts") and g["ts"] < now else None
            if q:
                r["quota_ultima"] = q
        fin = g.get("st") == 3 and g.get("hs") is not None and g.get("as") is not None and g["hs"] != g["as"]
        if fin:
            r["punteggio"] = "%d-%d" % (g["hs"], g["as"])
            vinta = g["hs"] > g["as"]
            r["esito"] = "vinta" if vinta else "persa"
            qa = num(r.get("quota_avviso"))
            r["profitto_teorico"] = round((qa - 1) if vinta else -1.0, 4) if qa else ""
            if r["stato"] == "giocata":
                q, imp = num(r["quota_presa"]), num(r["importo"])
                r["profitto"] = round(imp * (q - 1), 2) if vinta else round(-imp, 2)
            cambi += 1
        elif g.get("ts") and now - g["ts"] > 24 * 3600 and g.get("st") != 3:
            r["esito"] = "annullata"
            r["profitto"] = 0 if r["stato"] == "giocata" else ""
            r["profitto_teorico"] = 0
            cambi += 1
    if cambi:
        st["scritto"] = True
    return cambi


def chiuse(rows, mod=None):
    return [r for r in rows.values() if r["stato"] == "giocata" and r["esito"] in ("vinta", "persa", "annullata") and (mod is None or r["modalita"] == mod)]


def sintesi(rr):
    imp = sum(num(r["importo"]) or 0 for r in rr if r["esito"] != "annullata")
    prof = sum(num(r["profitto"]) or 0 for r in rr)
    return len(rr), imp, prof, (prof / imp if imp else None)


def cassa_corrente(st, rows):
    """Cassa unica = cassa iniziale + profitti chiusi di TUTTI i mercati veri (Eurolega + tennis)."""
    if st.get("cassa_iniziale") is None:
        return None, None
    c = st["cassa_iniziale"]
    top = c
    for _, prof in sorted(RU.profitti_reali(RU.da_el(rows) + _TN)):
        c += prof
        top = max(top, c)
    return c, top


def tabella_mercati(righe, mod, titolo):
    res = RU.per_mercato(righe, mod)
    if not res:
        return []
    out = [titolo]
    tot_n = tot_imp = tot_prof = 0
    for m in RU.ordina(res):
        x = res[m]
        t = "%s: %d chiuse" % (m, x["n"])
        if x["aperte"]:
            t += " (+%d aperte)" % x["aperte"]
        t += ", importo %s €, profitto %s €, rend. %s" % (it(x["importo"], 0), it(x["profitto"], 2), "-" if x["rend"] is None else pct(x["rend"], 1))
        if x["quota_media"]:
            t += ", quota media %s" % it(x["quota_media"])
        if x["clv_medio"] is not None:
            t += ", CLV %s" % pct(x["clv_medio"], 1)
        out.append(t)
        tot_n, tot_imp, tot_prof = tot_n + x["n"], tot_imp + x["importo"], tot_prof + x["profitto"]
    if len(res) > 1:
        out.append("TOTALE: %d chiuse, importo %s €, profitto %s €, rend. %s" % (tot_n, it(tot_imp, 0), it(tot_prof, 2), pct(tot_prof / tot_imp, 1) if tot_imp else "-"))
    return out


def stop_mercati(righe):
    """Mercati veri con almeno STOP_GIOCATE giocate e rendimento sotto soglia."""
    return [m for m, x in RU.per_mercato(righe, "REALE").items() if x["n"] >= STOP_GIOCATE and x["rend"] is not None and x["rend"] < STOP_REND]


def testo_stato(st, rows, now):
    tutte = RU.da_el(rows) + _TN
    out = ["📊 Stato" + (" · EUROLEGA IN PAUSA" if st["pausa"] else "") + (" · STOP" if st["stop"] else "")]
    if _TN_NOTA:
        out.append(_TN_NOTA)
    elif not _TN:
        out.append("Tennis: nessuna giocata nel registro (file non ancora presente o vuoto).")
    for mod, tit in (("REALE", "Giocate VERE"), ("FINTA", "Giocate FINTE")):
        t = tabella_mercati(tutte, mod, tit + ":")
        out += t if t else [tit + ": nessuna chiusa"]
    avv = [r for r in rows.values() if r["modalita"] == "PROVA"]
    if avv:
        out.append("Eurolega: %d avvisi in prova finora." % len(avv))
    c, top = cassa_corrente(st, rows)
    out.append("Cassa: %s" % ("non impostata (/cassa 1000)" if c is None else "%s € (massimo %s €, in uso per le puntate %s €)" % (it(c, 0), it(top, 0), it(st["cassa"], 0))))
    if c is not None:
        aperta = RU.esposizione_aperta(tutte)
        out.append("Esposizione aperta: %s € su un tetto di %s € (8%%)" % (it(aperta, 0), it(TETTO_ESPOSIZIONE * c, 0)))
    ferma = stop_mercati(tutte)
    out.append("Stop mercati: " + (", ".join(ferma) + " → revisione con la chat di analisi" if ferma else "nessuno"))
    return "\n".join(out)


def controlla_stop(st, rows):
    rr = chiuse(rows, "REALE")
    n, imp, prof, rend = sintesi(rr)
    c, top = cassa_corrente(st, rows)
    motivo = None
    if n >= STOP_GIOCATE and rend is not None and rend < STOP_REND:
        motivo = "dopo %d giocate il rendimento è %s (soglia %s)" % (n, pct(rend, 1), pct(STOP_REND))
    elif c is not None and top and c < top * (1 - STOP_CASSA):
        motivo = "la cassa è scesa del %s dal massimo (%s € → %s €)" % (pct(1 - c / top), it(top, 0), it(c, 0))
    if motivo and not st["stop"]:
        st["stop"], st["pausa"] = True, True
        st["scritto"] = True
        invia("🛑 STOP: revisione con la chat di analisi.\nMotivo: %s.\nGli avvisi sono in pausa finché scrivi /riprendi." % motivo)


def riepilogo(st, now, rows):
    r = roma(now)
    oggi = r.strftime("%Y-%m-%d")
    if (r.hour, r.minute) < ORA_RIEPILOGO or st["riepilogo"] == oggi:
        return
    st["riepilogo"] = oggi
    st["scritto"] = True
    righe = ["🏀🇪🇺 Riepilogo del %s" % oggi]
    ieri_data = (r - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    ieri = [x for x in rows.values() if x["data"] == ieri_data]
    if r.weekday() == 0 and st["cassa_iniziale"] is not None and st["settimana"] != r.strftime("%G-W%V"):
        c, _ = cassa_corrente(st, rows)
        st["cassa"], st["settimana"] = c, r.strftime("%G-W%V")
        righe.append("Cassa per le puntate della settimana: %s € (cassa iniziale + profitti chiusi)." % it(c, 0))
    for x in sorted(ieri, key=lambda x: x["inizio_utc"]):
        stato = {"giocata": "giocata", "saltata": "saltata", "senza_risposta": "senza risposta"}[x["stato"]]
        res = x["esito"] or "in corso"
        extra = ""
        if x["stato"] == "giocata" and x["esito"] in ("vinta", "persa"):
            extra = " · %s%s €" % ("+" if num(x["profitto"]) >= 0 else "", it(num(x["profitto"]), 2))
        righe.append("%s%s – %s: %s, %s %s%s" % ("PROVA · " if x["modalita"] == "PROVA" else "", x["casa"], x["ospite"], stato, res, x["punteggio"], extra))
    tn_ieri = [x for x in _TN if x["data"] == ieri_data and RU.chiusa(x)]
    for m in RU.ordina({x["mercato"] for x in tn_ieri}):
        for mod in ("REALE", "FINTA"):
            xs = [x for x in tn_ieri if x["mercato"] == m and x["modalita"] == mod]
            if xs:
                righe.append("%s%s ieri: %d chiuse, profitto %s €" % ("FINTA · " if mod == "FINTA" else "", m, len(xs), it(sum(RU.num(x["profitto"]) or 0 for x in xs), 2)))
    for mod in ("PROVA", "REALE"):
        rr = chiuse(rows, mod)
        if not rr and not any(x["modalita"] == mod for x in rows.values()):
            continue
        n, imp, prof, rend = sintesi(rr)
        qp = [num(x["quota_presa"]) for x in rr if num(x["quota_presa"])]
        qu = [(num(x["quota_presa"]), num(x["quota_ultima"])) for x in rr if num(x["quota_presa"]) and num(x["quota_ultima"])]
        t = "%s totale: %d giocate chiuse, profitto %s €, rendimento %s" % (mod, n, it(prof, 2), "-" if rend is None else pct(rend, 1))
        if qp:
            t += ", quota media %s" % it(sum(qp) / len(qp))
        if qu:
            t += "; quota presa vs ultima: %s contro %s (CLV %s)" % (it(sum(a for a, _ in qu) / len(qu)), it(sum(b for _, b in qu) / len(qu)),
                                                                     pct(sum(a / b - 1 for a, b in qu) / len(qu), 1))
        righe.append(t)
        teor = [num(x["profitto_teorico"]) for x in rows.values() if x["modalita"] == mod and x["profitto_teorico"] != ""]
        if teor:
            righe.append("%s su tutti gli avvisi (1 unità al prezzo dell'avviso, anche non giocati): %d partite, %s unità" % (mod, len(teor), it(sum(teor), 2)))
    if r.weekday() == 0:
        tutte = RU.da_el(rows) + _TN
        righe.append("")
        righe.append("📅 Resoconto settimanale (tutti i mercati, dall'inizio)")
        if _TN_NOTA:
            righe.append(_TN_NOTA)
        for mod, tit in (("REALE", "VERE"), ("FINTA", "FINTE")):
            righe += tabella_mercati(tutte, mod, "Giocate %s:" % tit)
        c, top = cassa_corrente(st, rows)
        if c is not None:
            righe.append("Cassa nuova: %s € (massimo %s €)" % (it(c, 0), it(top, 0)))
        ferma = stop_mercati(tutte)
        righe.append("Stop mercati: " + (", ".join(ferma) + " → revisione con la chat di analisi" if ferma else "nessuno"))
    if len(righe) > 1:
        invia("\n".join(righe))
    controlla_stop(st, rows)


# ------------------------------------------------------------------ giro
def main():
    global _ST
    if not TOKEN:
        log("manca il secret TELEGRAM_TOKEN_EL: bot fermo")
        return 0
    st = carica_stato()
    _ST = st
    if not CHAT_ID:
        configurazione(st)
        return 0
    now = adesso()
    rows = leggi_giocate()
    global _TN, _TN_NOTA
    try:
        _TN, _TN_NOTA = RU.tennis(TN_COPIA, st)
    except Exception:
        log("ERRORE lettura registro tennis:\n" + traceback.format_exc())
        _TN, _TN_NOTA = RU.leggi_file(TN_COPIA), "⚠️ tennis non letto"
    games, live = carica_dati()
    leggi_messaggi(st, now, rows)
    if not st["pausa"] and not st["stop"] and games:
        avvisi(st, now, games, live, rows)
        anteprima(st, now, games, live)
    if games:
        aggiorna_esiti(st, now, games, live, rows)
        controlla_stop(st, rows)
    riepilogo(st, now, rows)
    if st.get("scritto"):
        scrivi_giocate(rows)
        EL.mkdir(parents=True, exist_ok=True)
        RU.scrivi(TUTTE, RU.da_el(rows))
    salva_stato(st)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        log("ERRORE imprevisto:\n" + traceback.format_exc())
        sys.exit(0)#!/usr/bin/env python3
"""Bot Telegram Eurolega (regola E1: testa a testa CASA con quota migliore >= 2,00). Specifica: claude/eurolega-bot-specifica.md.

Nessuna puntata automatica: il bot avvisa, calcola la puntata, registra quello che l'utente dichiara di aver giocato e fa i conti.
Lo richiama il coordinatore (continuo.py) ogni ~5 minuti di giorno/sera e ogni 30 minuti di notte. Ogni giro:
  1. legge i messaggi e i pulsanti (getUpdates) e li registra;
  2. invia anteprima (18:00 italiane, partite di domani), avviso (-60 minuti), aggiornamento (-25 minuti), "non piu' in regola";
  3. completa gli esiti con i risultati di Diretta.it;
  4. dopo le 8:30 italiane invia il riepilogo (e, il lunedi', ricalcola la cassa); controlla lo STOP.
Dati letti: data/diretta_eurolega/2026-27.json e data/diretta_eurolega/live/*.jsonl (scritti da collect_diretta_eurolega.py).
Dati scritti: data/eurolega/giocate.csv, data/eurolega/giocate_tutte.csv (registro unico, colonne comuni col tennis),
data/eurolega/bot_stato.json (e il file bot_da_salvare, che fa salvare subito al coordinatore).
Registro unico: /stato e il resoconto del lunedi' uniscono le giocate del repo tennis (giocate_tutte.csv, letto da GitHub; vedi registro_unico.py).

SECRETS: TELEGRAM_TOKEN_EL (un SECONDO bot Telegram, cosi' non si mescola con il bot props: due programmi che leggono gli stessi messaggi
se li "mangiano" a vicenda) e TELEGRAM_CHAT_ID (lo stesso del bot props). Senza TELEGRAM_CHAT_ID il bot risponde a chi gli scrive con il
suo chat id. Esce sempre con 0. Solo libreria standard.
"""
import csv, datetime, glob, json, math, os, pathlib, re, statistics, sys, time, traceback, urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import registro_unico as RU

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.chdir(RADICE)

# ------------------------------------------------------------------ PARAMETRI (si possono cambiare qui)
STAGIONE = os.environ.get("STAGIONE", "2026-27")
MODALITA_REALE_DA = os.environ.get("MODALITA_REALE_DA", "2027-01-01")   # prima di questa data (ora italiana): PROVA
QUOTA_MIN = float(os.environ.get("QUOTA_MIN", "2.00"))
A_MOD, B_MOD = float(os.environ.get("A_MOD", "1.03")), float(os.environ.get("B_MOD", "0.17"))
EV_MIN = float(os.environ.get("EV_MIN", "0.02"))            # per "gioca se quota >="
N_FISSE = int(os.environ.get("N_FISSE", "30"))               # prime giocate: puntata fissa
PUNTATA_FISSA = float(os.environ.get("PUNTATA_FISSA", "0.01"))
KELLY, STAKE_MIN, STAKE_MAX = 0.25, 0.005, 0.02
CASSA_PROVA = float(os.environ.get("CASSA_PROVA", "1000"))
ORA_ANTEPRIMA = int(os.environ.get("ORA_ANTEPRIMA", "18"))
ORA_RIEPILOGO = (8, 30)
ANTEPRIMA_QUOTA = 1.90
AVVISO_MIN, AGG_MIN = 60, 25                                 # minuti prima dell'inizio
SOGLIA_MOV = 0.15                                            # freccia su/giu'
SOGLIA_AGG = 0.10                                            # variazione quota che fa partire l'aggiornamento
STOP_GIOCATE, STOP_REND, STOP_CASSA = 50, -0.15, 0.25
TETTO_ESPOSIZIONE = 0.08                                     # somma delle puntate vere aperte (tutti i mercati) / cassa
# ------------------------------------------------------------------

TOKEN = os.environ.get("TELEGRAM_TOKEN_EL", "").strip()
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
EURO = pathlib.Path(os.environ.get("EURO_DIR", "data/diretta_eurolega"))
EL = pathlib.Path(os.environ.get("BOT_EL_DIR", "data/eurolega"))
STATO = EL / "bot_stato.json"
GIOCATE = EL / "giocate.csv"
FLAG = EL / "bot_da_salvare"
TUTTE = EL / "giocate_tutte.csv"
TN_COPIA = EL / "giocate_tennis_copia.csv"
ROME = ZoneInfo("Europe/Rome")
UTC = datetime.timezone.utc

# bookmaker dell'utente: id Diretta.it -> etichetta nel messaggio
ETICHETTE = {"419": "bet365", "159": "Sisal/PokerStars", "199": "Sisal/PokerStars",
             "188": "Betflag/Lottomatica", "823": "Betflag/Lottomatica", "335": "Betflag/Lottomatica"}
LETTERE = {"b": "bet365", "s": "Sisal/PokerStars", "p": "Sisal/PokerStars", "f": "Betflag/Lottomatica", "l": "Betflag/Lottomatica"}
COLONNE = ["data", "id", "casa", "ospite", "inizio_utc", "modalita", "quota_apertura_migliore", "quota_avviso", "book_avviso", "quota_presa",
           "book_preso", "importo", "ora_giocata_utc", "p_mercato", "p_modello", "ev", "movimento", "titolare_casa_fuori", "stato", "motivo",
           "punteggio", "esito", "profitto", "cassa_prima", "puntata_suggerita", "ora_avviso_utc", "quota_ultima", "profitto_teorico"]

AIUTO = ("Bot Eurolega. Comandi:\n/cassa 1000 - imposta la cassa\n/stato - giocate, rendimento, cassa\n/pausa e /riprendi - sospende o riattiva gli avvisi\n"
         "/motivo testo - motivo dell'ultima partita saltata\n/aiuto\n\nQuando premi ✅ Giocata scrivi: book quota importo, per esempio\n"
         "s 2,75 9   (b = bet365, s = Sisal/PokerStars, f = Betflag/Lottomatica). Senza importo vale la puntata suggerita; senza lettera vale il book dell'avviso.")


def log(m):
    print(m, flush=True)


def adesso():
    return time.time()


def roma(ts):
    return datetime.datetime.fromtimestamp(ts, ROME)


def iso(ts):
    return datetime.datetime.fromtimestamp(ts, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def da_iso(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).timestamp()


def it(x, d=2):
    return ("%.*f" % (d, x)).replace(".", ",")


def pct(x, d=0):
    return it(100 * x, d) + "%"


def num(s):
    try:
        return float(str(s).replace(",", "."))
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ Telegram
def tg(metodo, **dati):
    req = urllib.request.Request("https://api.telegram.org/bot%s/%s" % (TOKEN, metodo), data=json.dumps(dati).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read().decode("utf-8"))
        if not d.get("ok"):
            log("Telegram %s rifiutato: %s" % (metodo, str(d.get("description"))[:150]))
            return None
        return d.get("result")
    except Exception as e:  # il token non compare mai nel messaggio
        log("Telegram %s non riuscito: %s" % (metodo, type(e).__name__))
        return None


def invia(testo, tastiera=None, chat=None):
    dati = {"chat_id": chat or CHAT_ID, "text": testo[:3900], "disable_web_page_preview": True}
    if tastiera:
        dati["reply_markup"] = {"inline_keyboard": tastiera}
    return tg("sendMessage", **dati) is not None


# ------------------------------------------------------------------ stato e registro giocate
def carica_stato():
    st = {}
    try:
        st = json.loads(STATO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    for k, v in (("offset", 0), ("cassa_iniziale", None), ("cassa", None), ("cassa_max", None), ("pausa", False), ("stop", False),
                 ("attesa", None), ("avvisi", {}), ("anteprima", ""), ("riepilogo", ""), ("settimana", ""), ("ultimo_saltato", ""), ("scritto", False)):
        st.setdefault(k, v)
    return st


def salva_stato(st):
    EL.mkdir(parents=True, exist_ok=True)
    tmp = STATO.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, STATO)
    if st.get("scritto"):
        FLAG.write_text("1", encoding="utf-8")
    st["scritto"] = False


def leggi_giocate():
    if not GIOCATE.exists():
        return {}
    with open(GIOCATE, encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def scrivi_giocate(rows):
    EL.mkdir(parents=True, exist_ok=True)
    tmp = GIOCATE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNE, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in sorted(rows.values(), key=lambda r: (r["inizio_utc"], r["id"])):
            w.writerow(r)
    os.replace(tmp, GIOCATE)


# ------------------------------------------------------------------ dati di mercato
def carica_dati():
    try:
        arc = json.loads((EURO / ("%s.json" % STAGIONE)).read_text(encoding="utf-8"))
    except Exception as e:
        log("archivio non leggibile: %s" % e)
        return {}, {}
    live = {}
    for f in sorted(glob.glob(str(EURO / "live" / "*.jsonl")))[-6:]:
        for l in open(f, encoding="utf-8"):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            live.setdefault(r["g"], []).append(r)
    for rows in live.values():
        rows.sort(key=lambda r: r["t"])
    return arc.get("games", {}), live


def novig(a, b):
    if not a or not b or a <= 1 or b <= 1:
        return None
    pa, pb = 1 / a, 1 / b
    return pa / (pa + pb)


def regular_season(g):
    s = (g.get("stg") or "").lower()
    return not any(k in s for k in ("play", "final", "super", "star"))


def migliori(quote_per_book):
    """{etichetta: quota massima} fra i book dell'utente."""
    out = {}
    for bid, q in quote_per_book.items():
        e = ETICHETTE.get(bid)
        if e and q:
            out[e] = max(out.get(e, 0), q)
    return out


def foto(g, rows, ts_max):
    """Ultima fotografia con orario <= ts_max: dict con t, pm (probabilita' senza margine, mediana), quote dei book dell'utente."""
    ok = [r for r in rows if r["t"] <= ts_max and r["t"] < g["ts"]]
    if not ok:
        return None
    r = ok[-1]
    p, quote = [], {}
    for bid, v in r["b"].items():
        if v and v[0] and v[1]:
            x = novig(v[0], v[1])
            if x is not None:
                p.append(x)
            quote[bid] = v[0]
    if not p:
        return None
    mine = migliori(quote)
    return {"t": r["t"], "pm": statistics.median(p), "n_book": len(p), "mine": mine}


def apertura_migliore(g):
    bk = ((g.get("pre") or {}).get("bk")) or {}
    q = {}
    for bid, cm in bk.items():
        ml = cm.get("ml")
        if ml and len(ml) == 4 and ml[0]:
            q[bid] = ml[0]
    m = migliori(q)
    return max(m.values()) if m else None


def modello(pm):
    pm = min(max(pm, 0.01), 0.99)
    z = A_MOD * math.log(pm / (1 - pm)) + B_MOD
    return 1 / (1 + math.exp(-z))


def valuta(g, f, ap):
    """Tutti i numeri dell'avviso per una partita e una fotografia."""
    best_book, best_q = max(f["mine"].items(), key=lambda kv: kv[1]) if f["mine"] else (None, 0)
    p = modello(f["pm"])
    ev = p * best_q - 1 if best_q else None
    q_gioca = max(QUOTA_MIN, (1 + EV_MIN) / p)
    mov = "ferma"
    if ap and best_q:
        if best_q - ap >= SOGLIA_MOV - 1e-9:
            mov = "su"
        elif ap - best_q >= SOGLIA_MOV - 1e-9:
            mov = "giu"
    return {"book": best_book, "q": best_q, "pm": f["pm"], "p": p, "ev": ev, "q_gioca": q_gioca, "mov": mov, "ap": ap,
            "altri": sorted(((k, v) for k, v in f["mine"].items() if k != best_book), key=lambda kv: -kv[1]), "t_foto": f["t"],
            "in_regola": bool(best_q and best_q >= QUOTA_MIN - 1e-9)}


def modalita(ts):
    return "REALE" if roma(ts).strftime("%Y-%m-%d") >= MODALITA_REALE_DA else "PROVA"


def cassa_di(st, mod):
    return CASSA_PROVA if mod == "PROVA" else st.get("cassa")


def stake(st, mod, v, rows):
    """(importo in euro o None se manca la cassa, percentuale della cassa)."""
    n = sum(1 for r in rows.values() if r["modalita"] == mod and r["stato"] == "giocata")
    if n < N_FISSE:
        frac = PUNTATA_FISSA
    else:
        k = KELLY * (v["ev"] or 0) / (v["q"] - 1) if v["q"] > 1 else 0
        frac = min(max(k, STAKE_MIN), STAKE_MAX)
    c = cassa_di(st, mod)
    if not c:
        return None, frac
    imp = max(1, round(frac * c))
    if mod == "REALE":
        aperta = RU.esposizione_aperta(RU.da_el(rows) + _TN)
        margine = TETTO_ESPOSIZIONE * c - aperta
        if imp > margine:
            imp = max(0, int(margine))
            _ST["nota_tetto"] = "⚠️ Tetto di esposizione: puntate vere aperte %s € su un massimo di %s € (8%% della cassa): puntata ridotta a %d €." % (
                it(aperta, 0), it(TETTO_ESPOSIZIONE * c, 0), imp)
            frac = imp / c
    return imp, frac


# ------------------------------------------------------------------ messaggi
def nome_partita(g):
    return "%s – %s" % (g.get("hn"), g.get("an"))


def testo_avviso(g, v, mod, imp, frac, intest="", scaduta_min=None):
    ora = roma(g["ts"]).strftime("%H:%M")
    prefisso = "🏀🇪🇺 " + ("PROVA · " if mod == "PROVA" else "")
    righe = [prefisso + (intest + " " if intest else "") + "%s · %s" % (nome_partita(g), ora),
             "Casa sfavorita · mercato %s → modello %s" % (pct(v["pm"]), pct(v["p"]))]
    alt = " · ".join("%s %s" % (k, it(q)) for k, q in v["altri"])
    righe.append("Quota migliore: %s %s%s" % (v["book"], it(v["q"]), " (%s)" % alt if alt else ""))
    if v["ap"]:
        fr = {"su": "⬆️ (quota salita: segnale forte)", "giu": "⬇️ (quota scesa)", "ferma": "(ferma)"}[v["mov"]]
        righe.append("Apertura %s → ora %s %s" % (it(v["ap"]), it(v["q"]), fr))
    if imp is None:
        puntata = "Puntata: %s della cassa (imposta la cassa con /cassa 1000)" % pct(frac, 1)
    else:
        puntata = "Puntata: %d € (%s cassa)" % (imp, pct(frac, 1))
    righe.append("Valore %s%s · %s · Gioca se quota ≥ %s" % ("+" if v["ev"] >= 0 else "", pct(v["ev"]), puntata, it(v["q_gioca"])))
    if v["ev"] < EV_MIN:
        righe.append("⚠️ Valore sotto +%s: con questa quota la regola non basta, meglio aspettare o saltare" % pct(EV_MIN))
    if scaduta_min:
        righe.append("⚠️ Quote di %d minuti fa" % scaduta_min)
    nota = _ST.pop("nota_tetto", "")
    if nota:
        righe.append(nota)
    righe.append("Manca un titolare della casa? [Sì] [No]")
    return "\n".join(righe)


def tastiera_avviso(gid, completa=True):
    if not completa:
        return None
    return [[{"text": "Sì", "callback_data": "TS|" + gid}, {"text": "No", "callback_data": "TN|" + gid}],
            [{"text": "✅ Giocata", "callback_data": "G|" + gid}, {"text": "❌ Saltata", "callback_data": "S|" + gid}]]


# ------------------------------------------------------------------ avvisi
def riga_nuova(g, v, mod, imp, frac, ora_avviso):
    return {"data": roma(g["ts"]).strftime("%Y-%m-%d"), "id": g["id"], "casa": g.get("hn", ""), "ospite": g.get("an", ""), "inizio_utc": iso(g["ts"]),
            "modalita": mod, "quota_apertura_migliore": v["ap"] or "", "quota_avviso": v["q"], "book_avviso": v["book"], "quota_presa": "",
            "book_preso": "", "importo": "", "ora_giocata_utc": "", "p_mercato": round(v["pm"], 4), "p_modello": round(v["p"], 4),
            "ev": round(v["ev"], 4), "movimento": v["mov"], "titolare_casa_fuori": "", "stato": "senza_risposta", "motivo": "", "punteggio": "",
            "esito": "", "profitto": "", "cassa_prima": cassa_di_str(mod), "puntata_suggerita": imp if imp is not None else "",
            "ora_avviso_utc": iso(ora_avviso), "quota_ultima": "", "profitto_teorico": ""}


_ST = {}
_TN = []          # giocate del repo tennis (registro unico)
_TN_NOTA = ""


def cassa_di_str(mod):
    c = cassa_di(_ST, mod)
    return "" if c is None else round(c, 2)


def avvisi(st, now, games, live, rows):
    for gid, g in sorted(games.items(), key=lambda kv: kv[1].get("ts") or 0):
        if g.get("st") != 1 or not g.get("ts") or not regular_season(g):
            continue
        m = (g["ts"] - now) / 60.0                       # minuti all'inizio
        if m <= 5 or m > AVVISO_MIN + 3:
            continue
        a = st["avvisi"].get(gid)
        f = foto(g, live.get(gid, []), now)
        if not f:
            continue
        ap = apertura_migliore(g)
        v = valuta(g, f, ap)
        mod = modalita(g["ts"])
        eta = (now - f["t"]) / 60.0
        if a is None:
            if not v["in_regola"]:
                continue
            if eta > 30 and m > 40:
                continue                                  # quote vecchie: si aspetta la fotografia di -60
            imp, frac = stake(st, mod, v, rows)
            ok = invia(testo_avviso(g, v, mod, imp, frac, scaduta_min=int(eta) if eta > 30 else None), tastiera_avviso(gid))
            if ok:
                st["avvisi"][gid] = {"mod": mod, "t": now, "t_foto": f["t"], "q": v["q"], "book": v["book"], "in_regola": True, "fuori": False}
                rows[gid] = riga_nuova(g, v, mod, imp, frac, now)
                st["scritto"] = True
                log("avviso inviato: %s" % nome_partita(g))
            continue
        # gia' avvisata: aggiornamento (-25 minuti) o uscita dalla regola
        r = rows.get(gid)
        if f["t"] <= a["t_foto"]:
            continue
        if not v["in_regola"] and a.get("in_regola"):
            invia("🏀🇪🇺 %s%s · non più in regola: la quota migliore è scesa a %s (%s)." % ("PROVA · " if a["mod"] == "PROVA" else "", nome_partita(g), it(v["q"]), v["book"]))
            a["in_regola"], a["t_foto"], a["q"] = False, f["t"], v["q"]
            st["scritto"] = True
        elif v["in_regola"] and (not a.get("in_regola") or abs(v["q"] - a["q"]) >= SOGLIA_AGG - 1e-9) and m <= AGG_MIN + 7:
            imp, frac = stake(st, a["mod"], v, rows)
            libera = r is not None and r["stato"] == "senza_risposta"
            if invia(testo_avviso(g, v, a["mod"], imp, frac, intest="AGGIORNATO"), tastiera_avviso(gid, libera)):
                a["in_regola"], a["t_foto"], a["q"], a["book"] = True, f["t"], v["q"], v["book"]
                if r is not None and r["stato"] == "senza_risposta":
                    r.update(quota_avviso=v["q"], book_avviso=v["book"], p_mercato=round(v["pm"], 4), p_modello=round(v["p"], 4), ev=round(v["ev"], 4),
                             movimento=v["mov"], puntata_suggerita=imp if imp is not None else "")
                st["scritto"] = True
                log("aggiornamento inviato: %s" % nome_partita(g))


def anteprima(st, now, games, live):
    r = roma(now)
    oggi = r.strftime("%Y-%m-%d")
    if r.hour < ORA_ANTEPRIMA or st["anteprima"] == oggi:
        return
    domani = (r + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    righe = []
    for g in sorted(games.values(), key=lambda g: g.get("ts") or 0):
        if g.get("st") != 1 or not g.get("ts") or roma(g["ts"]).strftime("%Y-%m-%d") != domani or not regular_season(g):
            continue
        f = foto(g, live.get(g["id"], []), now)
        if not f or not f["mine"]:
            righe.append("%s · %s · quote non ancora disponibili" % (roma(g["ts"]).strftime("%H:%M"), nome_partita(g)))
            continue
        v = valuta(g, f, apertura_migliore(g))
        if v["q"] >= ANTEPRIMA_QUOTA:
            righe.append("%s · %s · quota casa %s (%s)%s" % (roma(g["ts"]).strftime("%H:%M"), nome_partita(g), it(v["q"]), v["book"],
                                                             " ✅ già in regola" if v["in_regola"] else " · vicina"))
    st["anteprima"] = oggi
    st["scritto"] = True
    mod = modalita(now + 86400)
    if righe:
        invia("🏀🇪🇺 %sAnteprima di domani\n%s\n(Solo informativo: l'avviso vero arriva un'ora prima di ogni partita.)" % ("PROVA · " if mod == "PROVA" else "", "\n".join(righe)))
    else:
        log("anteprima: nessuna partita vicina alla regola")


# ------------------------------------------------------------------ risposte dell'utente
def riga_giocata_da(st, gid, rows):
    return rows.get(gid)


def parse_giocata(testo, r, st):
    toks = testo.replace(",", ".").lower().split()
    book = None
    if toks and toks[0] in LETTERE:
        book = LETTERE[toks.pop(0)]
    nums = [num(t) for t in toks]
    if not nums or any(x is None for x in nums) or len(nums) > 2:
        return None
    q = nums[0]
    if not 1.2 <= q <= 60:
        return None
    imp = nums[1] if len(nums) > 1 else None
    return book or r.get("book_avviso") or "", q, imp


def risposta_testo(st, testo, now, rows):
    t = testo.strip()
    low = t.lower()
    if low.startswith("/cassa"):
        v = num(t[6:].strip()) if t[6:].strip() else None
        if v is None or v <= 0:
            invia("Scrivi per esempio: /cassa 1000")
            return
        st["cassa_iniziale"] = st["cassa"] = st["cassa_max"] = v
        st["stop"] = False
        invia("Cassa impostata a %s €." % it(v, 0))
    elif low.startswith("/stato"):
        global _TN, _TN_NOTA
        try:
            _TN, _TN_NOTA = RU.tennis(TN_COPIA, st, forza=True)
        except Exception:
            log("ERRORE lettura registro tennis:\n" + traceback.format_exc())
        invia(testo_stato(st, rows, now))
    elif low.startswith("/pausa"):
        st["pausa"] = True
        invia("Avvisi in pausa. Scrivi /riprendi per riattivarli.")
    elif low.startswith("/riprendi"):
        st["pausa"], st["stop"] = False, False
        invia("Avvisi riattivati.")
    elif low.startswith("/motivo"):
        gid = st.get("ultimo_saltato")
        if gid and gid in rows:
            rows[gid]["motivo"] = t[7:].strip()[:200]
            invia("Motivo registrato.")
        else:
            invia("Nessuna partita saltata da annotare.")
    elif low.startswith("/start") or low.startswith("/aiuto") or low.startswith("/help"):
        invia(AIUTO)
    elif st.get("attesa"):
        at = st["attesa"]
        r = rows.get(at["gid"])
        if r is None or now - at["t"] > 6 * 3600:
            st["attesa"] = None
            invia("La richiesta è scaduta. Premi di nuovo ✅ Giocata sull'avviso.")
            return
        p = parse_giocata(t, r, st)
        if not p:
            invia("Non ho capito. Scrivi per esempio: s 2,75 9  (book quota importo)")
            return
        book, q, imp = p
        if imp is None:
            imp = num(r.get("puntata_suggerita"))
        if imp is None:
            invia("Manca l'importo (e la cassa non è impostata). Scrivi per esempio: s 2,75 9")
            return
        r.update(stato="giocata", quota_presa=q, book_preso=book, importo=imp, ora_giocata_utc=iso(now), cassa_prima=cassa_di_str(r["modalita"]))
        st["attesa"] = None
        invia("✅ Registrata%s: %s @ %s su %s, %s €." % (" (PROVA)" if r["modalita"] == "PROVA" else "", "%s – %s" % (r["casa"], r["ospite"]), it(q), book, it(imp, 0 if imp == int(imp) else 2)))
    else:
        invia("Non ho una giocata in attesa. Premi ✅ Giocata su un avviso, oppure /aiuto.")
    st["scritto"] = True


def risposta_pulsante(st, cb, now, rows):
    azione, _, gid = (cb.get("data") or "").partition("|")
    r = rows.get(gid)
    tg("answerCallbackQuery", callback_query_id=cb["id"])
    if r is None:
        invia("Questa partita non è più nel registro.")
        return
    if azione == "G":
        st["attesa"] = {"gid": gid, "t": now}
        invia("Scrivi: book quota importo, per esempio  s 2,75 9\n(b = bet365, s = Sisal/PokerStars, f = Betflag/Lottomatica; senza importo vale %s)." %
              ("%s €" % r["puntata_suggerita"] if r.get("puntata_suggerita") != "" else "la puntata suggerita"))
    elif azione == "S":
        if r["stato"] == "senza_risposta":
            r["stato"] = "saltata"
        st["ultimo_saltato"] = gid
        st["attesa"] = None
        invia("❌ Saltata: %s – %s. Se vuoi, scrivi /motivo seguito dal motivo." % (r["casa"], r["ospite"]))
    elif azione in ("TS", "TN"):
        r["titolare_casa_fuori"] = "si" if azione == "TS" else "no"
    st["scritto"] = True


def leggi_messaggi(st, now, rows):
    ups = tg("getUpdates", offset=st["offset"], timeout=0, allowed_updates=["message", "callback_query"])
    for u in ups or []:
        st["offset"] = u["update_id"] + 1
        cb, msg = u.get("callback_query"), u.get("message")
        chat = str(((cb or {}).get("message") or {}).get("chat", {}).get("id") or (msg or {}).get("chat", {}).get("id") or "")
        if chat != CHAT_ID:
            continue
        try:
            if cb:
                risposta_pulsante(st, cb, now, rows)
            elif msg and msg.get("text"):
                risposta_testo(st, msg["text"], now, rows)
        except Exception:
            log("ERRORE su un messaggio:\n" + traceback.format_exc())


def configurazione(st):
    ups = tg("getUpdates", offset=st["offset"], timeout=0, allowed_updates=["message"])
    for u in ups or []:
        st["offset"] = u["update_id"] + 1
        chat = str(((u.get("message") or {}).get("chat") or {}).get("id") or "")
        if chat:
            invia("Il tuo chat id è: %s\nÈ lo stesso del bot props: TELEGRAM_CHAT_ID nei Secrets del repo." % chat, chat=chat)
    salva_stato(st)


# ------------------------------------------------------------------ esiti, conti, riepilogo
def best_ultima(g, rows_live):
    f = foto(g, rows_live, g["ts"] - 1)
    return max(f["mine"].values()) if f and f["mine"] else None


def aggiorna_esiti(st, now, games, live, rows):
    cambi = 0
    for gid, r in rows.items():
        g = games.get(gid)
        if not g or r["esito"]:
            continue
        if r.get("quota_ultima") == "":
            q = best_ultima(g, live.get(gid, [])) if g.get("ts") and g["ts"] < now else None
            if q:
                r["quota_ultima"] = q
        fin = g.get("st") == 3 and g.get("hs") is not None and g.get("as") is not None and g["hs"] != g["as"]
        if fin:
            r["punteggio"] = "%d-%d" % (g["hs"], g["as"])
            vinta = g["hs"] > g["as"]
            r["esito"] = "vinta" if vinta else "persa"
            qa = num(r.get("quota_avviso"))
            r["profitto_teorico"] = round((qa - 1) if vinta else -1.0, 4) if qa else ""
            if r["stato"] == "giocata":
                q, imp = num(r["quota_presa"]), num(r["importo"])
                r["profitto"] = round(imp * (q - 1), 2) if vinta else round(-imp, 2)
            cambi += 1
        elif g.get("ts") and now - g["ts"] > 24 * 3600 and g.get("st") != 3:
            r["esito"] = "annullata"
            r["profitto"] = 0 if r["stato"] == "giocata" else ""
            r["profitto_teorico"] = 0
            cambi += 1
    if cambi:
        st["scritto"] = True
    return cambi


def chiuse(rows, mod=None):
    return [r for r in rows.values() if r["stato"] == "giocata" and r["esito"] in ("vinta", "persa", "annullata") and (mod is None or r["modalita"] == mod)]


def sintesi(rr):
    imp = sum(num(r["importo"]) or 0 for r in rr if r["esito"] != "annullata")
    prof = sum(num(r["profitto"]) or 0 for r in rr)
    return len(rr), imp, prof, (prof / imp if imp else None)


def cassa_corrente(st, rows):
    """Cassa unica = cassa iniziale + profitti chiusi di TUTTI i mercati veri (Eurolega + tennis)."""
    if st.get("cassa_iniziale") is None:
        return None, None
    c = st["cassa_iniziale"]
    top = c
    for _, prof in sorted(RU.profitti_reali(RU.da_el(rows) + _TN)):
        c += prof
        top = max(top, c)
    return c, top


def tabella_mercati(righe, mod, titolo):
    res = RU.per_mercato(righe, mod)
    if not res:
        return []
    out = [titolo]
    tot_n = tot_imp = tot_prof = 0
    for m in RU.ordina(res):
        x = res[m]
        t = "%s: %d chiuse" % (m, x["n"])
        if x["aperte"]:
            t += " (+%d aperte)" % x["aperte"]
        t += ", importo %s €, profitto %s €, rend. %s" % (it(x["importo"], 0), it(x["profitto"], 2), "-" if x["rend"] is None else pct(x["rend"], 1))
        if x["quota_media"]:
            t += ", quota media %s" % it(x["quota_media"])
        if x["clv_medio"] is not None:
            t += ", CLV %s" % pct(x["clv_medio"], 1)
        out.append(t)
        tot_n, tot_imp, tot_prof = tot_n + x["n"], tot_imp + x["importo"], tot_prof + x["profitto"]
    if len(res) > 1:
        out.append("TOTALE: %d chiuse, importo %s €, profitto %s €, rend. %s" % (tot_n, it(tot_imp, 0), it(tot_prof, 2), pct(tot_prof / tot_imp, 1) if tot_imp else "-"))
    return out


def stop_mercati(righe):
    """Mercati veri con almeno STOP_GIOCATE giocate e rendimento sotto soglia."""
    return [m for m, x in RU.per_mercato(righe, "REALE").items() if x["n"] >= STOP_GIOCATE and x["rend"] is not None and x["rend"] < STOP_REND]


def testo_stato(st, rows, now):
    tutte = RU.da_el(rows) + _TN
    out = ["📊 Stato" + (" · EUROLEGA IN PAUSA" if st["pausa"] else "") + (" · STOP" if st["stop"] else "")]
    if _TN_NOTA:
        out.append(_TN_NOTA)
    elif not _TN:
        out.append("Tennis: nessuna giocata nel registro (file non ancora presente o vuoto).")
    for mod, tit in (("REALE", "Giocate VERE"), ("FINTA", "Giocate FINTE")):
        t = tabella_mercati(tutte, mod, tit + ":")
        out += t if t else [tit + ": nessuna chiusa"]
    avv = [r for r in rows.values() if r["modalita"] == "PROVA"]
    if avv:
        out.append("Eurolega: %d avvisi in prova finora." % len(avv))
    c, top = cassa_corrente(st, rows)
    out.append("Cassa: %s" % ("non impostata (/cassa 1000)" if c is None else "%s € (massimo %s €, in uso per le puntate %s €)" % (it(c, 0), it(top, 0), it(st["cassa"], 0))))
    if c is not None:
        aperta = RU.esposizione_aperta(tutte)
        out.append("Esposizione aperta: %s € su un tetto di %s € (8%%)" % (it(aperta, 0), it(TETTO_ESPOSIZIONE * c, 0)))
    ferma = stop_mercati(tutte)
    out.append("Stop mercati: " + (", ".join(ferma) + " → revisione con la chat di analisi" if ferma else "nessuno"))
    return "\n".join(out)


def controlla_stop(st, rows):
    rr = chiuse(rows, "REALE")
    n, imp, prof, rend = sintesi(rr)
    c, top = cassa_corrente(st, rows)
    motivo = None
    if n >= STOP_GIOCATE and rend is not None and rend < STOP_REND:
        motivo = "dopo %d giocate il rendimento è %s (soglia %s)" % (n, pct(rend, 1), pct(STOP_REND))
    elif c is not None and top and c < top * (1 - STOP_CASSA):
        motivo = "la cassa è scesa del %s dal massimo (%s € → %s €)" % (pct(1 - c / top), it(top, 0), it(c, 0))
    if motivo and not st["stop"]:
        st["stop"], st["pausa"] = True, True
        st["scritto"] = True
        invia("🛑 STOP: revisione con la chat di analisi.\nMotivo: %s.\nGli avvisi sono in pausa finché scrivi /riprendi." % motivo)


def riepilogo(st, now, rows):
    r = roma(now)
    oggi = r.strftime("%Y-%m-%d")
    if (r.hour, r.minute) < ORA_RIEPILOGO or st["riepilogo"] == oggi:
        return
    st["riepilogo"] = oggi
    st["scritto"] = True
    righe = ["🏀🇪🇺 Riepilogo del %s" % oggi]
    ieri_data = (r - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    ieri = [x for x in rows.values() if x["data"] == ieri_data]
    if r.weekday() == 0 and st["cassa_iniziale"] is not None and st["settimana"] != r.strftime("%G-W%V"):
        c, _ = cassa_corrente(st, rows)
        st["cassa"], st["settimana"] = c, r.strftime("%G-W%V")
        righe.append("Cassa per le puntate della settimana: %s € (cassa iniziale + profitti chiusi)." % it(c, 0))
    for x in sorted(ieri, key=lambda x: x["inizio_utc"]):
        stato = {"giocata": "giocata", "saltata": "saltata", "senza_risposta": "senza risposta"}[x["stato"]]
        res = x["esito"] or "in corso"
        extra = ""
        if x["stato"] == "giocata" and x["esito"] in ("vinta", "persa"):
            extra = " · %s%s €" % ("+" if num(x["profitto"]) >= 0 else "", it(num(x["profitto"]), 2))
        righe.append("%s%s – %s: %s, %s %s%s" % ("PROVA · " if x["modalita"] == "PROVA" else "", x["casa"], x["ospite"], stato, res, x["punteggio"], extra))
    tn_ieri = [x for x in _TN if x["data"] == ieri_data and RU.chiusa(x)]
    for m in RU.ordina({x["mercato"] for x in tn_ieri}):
        for mod in ("REALE", "FINTA"):
            xs = [x for x in tn_ieri if x["mercato"] == m and x["modalita"] == mod]
            if xs:
                righe.append("%s%s ieri: %d chiuse, profitto %s €" % ("FINTA · " if mod == "FINTA" else "", m, len(xs), it(sum(RU.num(x["profitto"]) or 0 for x in xs), 2)))
    for mod in ("PROVA", "REALE"):
        rr = chiuse(rows, mod)
        if not rr and not any(x["modalita"] == mod for x in rows.values()):
            continue
        n, imp, prof, rend = sintesi(rr)
        qp = [num(x["quota_presa"]) for x in rr if num(x["quota_presa"])]
        qu = [(num(x["quota_presa"]), num(x["quota_ultima"])) for x in rr if num(x["quota_presa"]) and num(x["quota_ultima"])]
        t = "%s totale: %d giocate chiuse, profitto %s €, rendimento %s" % (mod, n, it(prof, 2), "-" if rend is None else pct(rend, 1))
        if qp:
            t += ", quota media %s" % it(sum(qp) / len(qp))
        if qu:
            t += "; quota presa vs ultima: %s contro %s (CLV %s)" % (it(sum(a for a, _ in qu) / len(qu)), it(sum(b for _, b in qu) / len(qu)),
                                                                     pct(sum(a / b - 1 for a, b in qu) / len(qu), 1))
        righe.append(t)
        teor = [num(x["profitto_teorico"]) for x in rows.values() if x["modalita"] == mod and x["profitto_teorico"] != ""]
        if teor:
            righe.append("%s su tutti gli avvisi (1 unità al prezzo dell'avviso, anche non giocati): %d partite, %s unità" % (mod, len(teor), it(sum(teor), 2)))
    if r.weekday() == 0:
        tutte = RU.da_el(rows) + _TN
        righe.append("")
        righe.append("📅 Resoconto settimanale (tutti i mercati, dall'inizio)")
        if _TN_NOTA:
            righe.append(_TN_NOTA)
        for mod, tit in (("REALE", "VERE"), ("FINTA", "FINTE")):
            righe += tabella_mercati(tutte, mod, "Giocate %s:" % tit)
        c, top = cassa_corrente(st, rows)
        if c is not None:
            righe.append("Cassa nuova: %s € (massimo %s €)" % (it(c, 0), it(top, 0)))
        ferma = stop_mercati(tutte)
        righe.append("Stop mercati: " + (", ".join(ferma) + " → revisione con la chat di analisi" if ferma else "nessuno"))
    if len(righe) > 1:
        invia("\n".join(righe))
    controlla_stop(st, rows)


# ------------------------------------------------------------------ giro
def main():
    global _ST
    if not TOKEN:
        log("manca il secret TELEGRAM_TOKEN_EL: bot fermo")
        return 0
    st = carica_stato()
    _ST = st
    if not CHAT_ID:
        configurazione(st)
        return 0
    now = adesso()
    rows = leggi_giocate()
    global _TN, _TN_NOTA
    try:
        _TN, _TN_NOTA = RU.tennis(TN_COPIA, st)
    except Exception:
        log("ERRORE lettura registro tennis:\n" + traceback.format_exc())
        _TN, _TN_NOTA = RU.leggi_file(TN_COPIA), "⚠️ tennis non letto"
    games, live = carica_dati()
    leggi_messaggi(st, now, rows)
    if not st["pausa"] and not st["stop"] and games:
        avvisi(st, now, games, live, rows)
        anteprima(st, now, games, live)
    if games:
        aggiorna_esiti(st, now, games, live, rows)
        controlla_stop(st, rows)
    riepilogo(st, now, rows)
    if st.get("scritto"):
        scrivi_giocate(rows)
        EL.mkdir(parents=True, exist_ok=True)
        RU.scrivi(TUTTE, RU.da_el(rows))
    salva_stato(st)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        log("ERRORE imprevisto:\n" + traceback.format_exc())
        sys.exit(0)
