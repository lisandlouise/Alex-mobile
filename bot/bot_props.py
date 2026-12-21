#!/usr/bin/env python3
"""Bot Telegram per raccogliere A MANO le quote props a gradini di bet365.it (punti 20+/25+/30+, rimbalzi e assist
5+/7+/10+). Nessun server: il coordinatore (continuo.py) lo richiama ogni ~5 minuti la sera e ogni ~15 minuti di giorno.
Due liste per serata: alle 18 ("sera") e a −60 minuti dalla prima partita ("notte"). Sono liste diverse; la numerazione
della seconda prosegue dalla prima (es. 16-30), così ogni numero indica una sola riga della serata. Ogni quota salvata ha il
campo momento = sera / notte, per confrontare le due letture o tenerle separate.
Più bookmaker (dal 21/12): la risposta può iniziare con una lettera dopo il numero: b o niente = bet365, s = Sisal,
l = Lottomatica/Betflag (gruppo Goldbet). Due formati: gradini (come prima) oppure Over/Under "over/under@linea"
(es. "3 s 1.85/1.95@24.5"); per l'Over/Under si salvano le due quote, il margine (1/over + 1/under − 1) e il vantaggio
del modello su entrambi i lati. In pratica (21/12) nessun book italiano quota l'Under sui giocatori: si inserisce il solo
Over ("3 s 1.85@24.5"), e il riepilogo misura il ricarico confrontando i book sulla stessa scommessa e con gli esiti.
A ogni giro:
  1. legge i messaggi arrivati (getUpdates) e salva le quote in data/props/quote_manuali.csv (una riga per gradino);
  2. se props_task.py ha appena scritto una lista nuova (data/props/liste/lista_*.csv), sceglie le righe e la invia;
  3. completa gli esiti con i box score ESPN recenti (valore reale, vinta/persa/rimborsata);
  4. dopo le 8:00 italiane manda il riepilogo della sera prima.
Una riga della lista = un giocatore e una statistica, con una scala di 3 gradini suggerita vicino al suo valore atteso.
Risposte: "1 1.30 1.95 3.40" = le 3 quote dei gradini suggeriti ("-" se uno manca); "1 3 1.12 5 1.40 7 2.55" = coppie
gradino-quota con i gradini veri di bet365 (quanti ce ne sono); "1 nc" (o il pulsante) se la statistica non c'è.
Segreti (Settings > Secrets del repo): TELEGRAM_TOKEN e TELEGRAM_CHAT_ID. Senza TELEGRAM_CHAT_ID il bot risponde a chi
gli scrive soltanto con il suo chat id (serve una volta, per la configurazione). Esce sempre con 0.
Quando scrive qualcosa (quote, lista inviata, esiti, riepilogo) lascia il file data/props/bot_da_salvare: il coordinatore
lo vede e salva subito data/props nel repo, senza aspettare il salvataggio ogni 30 minuti.
DIPENDENZE da non cambiare senza avvisare l'altra chat: da registro_totale.py usa espn_giorno, leggi_infortuni,
stato_rotazione, leggi_box_stagione, minuti, ET; legge i file ingresso_partite_* e ingresso_fuori_* scritti da props_task.py
e le liste lista_* (colonne nome, pid, squadra, stat, attesi, minuti_persi_nuovi, p_<gradino>)."""
import csv, datetime, glob, hashlib, json, math, os, pathlib, random, re, sys, time, traceback, urllib.request
from zoneinfo import ZoneInfo

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
os.chdir(RADICE)
import registro_totale as T  # noqa: E402

# ------------------------------------------------------------------ PARAMETRI (si possono cambiare qui)
RIGHE_TOTALI = int(os.environ.get("RIGHE_TOTALI", "15"))        # righe per lista (giocatore + statistica)
RIGHE_CASUALI = int(os.environ.get("RIGHE_CASUALI", "5"))       # di cui scelte a caso
# fase di misura del margine su più bookmaker: liste più corte fino a questa data (esclusa), poi si torna a 15/5 da sole
FASE_MARGINE_FINO = os.environ.get("FASE_MARGINE_FINO", "2026-12-28")
RIGHE_FASE_MARGINE = int(os.environ.get("RIGHE_FASE_MARGINE", "8"))
CASUALI_FASE_MARGINE = int(os.environ.get("CASUALI_FASE_MARGINE", "3"))
PROB_MIN = float(os.environ.get("PROB_MIN", "0.35"))            # una riga entra se almeno un gradino della scala
PROB_MAX = float(os.environ.get("PROB_MAX", "0.65"))            # suggerita ha probabilità in questo intervallo
SOGLIA_VANTAGGIO = float(os.environ.get("SOGLIA_VANTAGGIO", "0.05"))  # soglia della giocata finta
LISTA_NOTTURNA = os.environ.get("LISTA_NOTTURNA", "si").lower() in ("si", "sì", "yes", "1", "true")  # lista di −60 min anche di notte
# scale tipiche di bet365: per ogni riga il bot suggerisce quella col gradino centrale più vicino al 50%
SCALE = {"punti": [[10, 15, 20], [15, 20, 25], [20, 25, 30], [25, 30, 35], [30, 35, 40]],
         "rimbalzi": [[3, 5, 7], [5, 7, 10], [7, 10, 13], [10, 13, 15]],
         "assist": [[3, 5, 7], [5, 7, 10], [7, 10, 13], [10, 13, 15]]}
MIN_MINUTI = float(os.environ.get("MIN_MINUTI", "22"))  # solo chi gioca almeno tanti minuti (media ultime 10): bet365
                                                         # di solito non ha props per i giocatori di panchina
BOOKMAKER = "bet365"  # quello di default, se la risposta non ha la lettera
LIBRI = {"b": "bet365", "s": "sisal", "l": "lottomatica"}  # lettera nella risposta -> bookmaker salvato
NOME_BOOK = {"bet365": "bet365", "sisal": "Sisal", "lottomatica": "Lottomatica"}
# ------------------------------------------------------------------

TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
PROPS = pathlib.Path("data/props")
LISTE = PROPS / "liste"
QM = PROPS / "quote_manuali.csv"
STATO = PROPS / "bot_stato.json"
FLAG = PROPS / "bot_da_salvare"
ROME = ZoneInfo("Europe/Rome")
UTC = datetime.timezone.utc
COLONNA_BOX = {"punti": "PTS", "rimbalzi": "REB", "assist": "AST"}
COLS = ["data", "lista", "numero_riga", "tipo", "giocatore", "pid", "partita", "inizio_partita_utc", "bookmaker",
        "statistica", "soglia", "quota", "orario_risposta_utc", "prob_modello", "vantaggio_lordo", "lista_superata",
        "valore_reale", "esito", "momento",  # momento = sera (lista delle 18) o notte (lista di −60 min)
        # dal 21/12: mercato = gradino / ou. Per ou: soglia = gradino equivalente all'Over (linea 24,5 -> 25),
        # quota / prob_modello / vantaggio_lordo / esito = lato Over; *_under = lato Under; margine = 1/over + 1/under − 1
        "mercato", "linea", "quota_under", "prob_under", "vantaggio_under", "esito_under", "margine"]
ESEMPIO = ("Formato (bet365 se non metti la lettera; s = Sisal, l = Lottomatica dopo il numero):\n"
           "• 1 1.30 1.95 3.40   (quote dei 3 gradini della lista)\n"
           "• 1 1.30 1.95 -   (l'ultimo gradino non c'è)\n"
           "• 1 3 1.12 5 1.40 7 2.55   (gradini diversi: gradino e quota, a coppie, quanti ce ne sono)\n"
           "• 1 nc   (la statistica non c'è proprio)\n"
           "• 3 s 1.85@24.5   (Sisal, Over 24,5 a 1,85)\n"
           "• 3 l 1.80@24.5 3.25@27.5   (Lottomatica, due linee)\n"
           "• 3 s nc   (Sisal non ce l'ha) · se un giorno c'è anche l'Under: 3 s 1.85/1.95@24.5\n"
           "Più righe nello stesso messaggio vanno bene; la virgola va bene. Se sbagli, rimanda la riga intera: vale l'ultima.\n"
           "Comandi: /lista rimanda la lista, /stato righe raccolte.")


def log(m):
    print("bot: %s" % m, flush=True)


# ------------------------------------------------------------------ utilità
def roma(ts):
    return datetime.datetime.fromtimestamp(ts, UTC).astimezone(ROME)


def utc_iso(ts):
    return datetime.datetime.fromtimestamp(ts, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def da_iso(s):
    try:
        return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).timestamp()
    except (ValueError, TypeError):
        return None


def notte(ts):
    t = roma(ts)
    m = t.hour * 60 + t.minute
    return 30 <= m < 8 * 60


def it(x, dec=2):
    return ("%.*f" % (dec, x)).replace(".", ",")


def pct(x):
    return "%+.0f%%" % (100 * x)


def fnum(x):
    try:
        return float(str(x).replace(",", "."))
    except (ValueError, TypeError):
        return None


def momento_di(sigla):
    """'sera' per la lista delle 18 (calcolata fra le 8 e le 21 italiane), altrimenti 'notte'."""
    h = roma(sigla_ts(sigla)).hour
    return "sera" if 8 <= h < 21 else "notte"


def riga_n(L, n):
    for c in L["righe"]:
        if c["n"] == n:
            return c
    return None


def sigla_ts(sigla):
    return datetime.datetime.strptime(sigla, "%Y-%m-%d_%H%MZ").replace(tzinfo=UTC).timestamp()


def carica_stato():
    try:
        st = json.loads(STATO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
    for k, v in (("offset", 0), ("liste", {}), ("viste", {}), ("riepiloghi", [])):
        st.setdefault(k, v)
    return st


def salva_stato(st):
    limite = time.time() - 4 * 86400
    st["liste"] = {s: l for s, l in st["liste"].items() if l.get("inviata", 0) > limite or s == st.get("attiva")}
    st["viste"] = {s: v for s, v in st["viste"].items() if sigla_ts(s) > limite}
    st["riepiloghi"] = st["riepiloghi"][-30:]
    STATO.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ Telegram
def tg(metodo, **dati):
    req = urllib.request.Request("https://api.telegram.org/bot%s/%s" % (TOKEN, metodo),
                                 data=json.dumps(dati).encode("utf-8"), headers={"Content-Type": "application/json"})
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
    pezzi, cur = [], ""
    for riga in testo.split("\n"):
        if len(cur) + len(riga) > 3800:
            pezzi.append(cur)
            cur = ""
        cur += riga + "\n"
    pezzi.append(cur)
    ok = True
    for i, p in enumerate(pezzi):
        dati = {"chat_id": chat or CHAT_ID, "text": p.strip(), "disable_web_page_preview": True}
        if tastiera and i == len(pezzi) - 1:
            dati["reply_markup"] = {"inline_keyboard": tastiera}
        ok = tg("sendMessage", **dati) is not None and ok
    return ok


# ------------------------------------------------------------------ dati di contorno (letti una volta per giro)
_CACHE = {}


def infortuni():
    if "inj" not in _CACHE:
        _CACHE["inj"] = T.leggi_infortuni()[0]
    return _CACHE["inj"]


def rotazioni(now):
    if "rot" not in _CACHE:
        _CACHE["rot"] = T.stato_rotazione(now)
    return _CACHE["rot"]


def box_stagione(now):
    if "box" not in _CACHE:
        _CACHE["box"] = T.leggi_box_stagione(now)
    return _CACHE["box"]


def valori_box(g):
    """{pid: {'punti': x, 'rimbalzi': y, 'assist': z}} per chi ha giocato, None per chi non ha giocato."""
    L = g.get("L") or []
    if "MIN" not in L or any(c not in L for c in COLONNA_BOX.values()):
        return None
    im = L.index("MIN")
    idx = {s: L.index(c) for s, c in COLONNA_BOX.items()}
    out = {}
    for t in g.get("T") or []:
        for r in t.get("r", []):
            v = r[4:]
            if r[2] or len(v) <= max([im] + list(idx.values())) or T.minuti(v[im]) <= 0:
                out[str(r[0])] = None
                continue
            out[str(r[0])] = {s: fnum(v[i]) for s, i in idx.items()}
    return out


def medie_recenti(now):
    """{(pid, statistica): media delle ultime 10 partite giocate} (stagione in corso); statistica 'minuti' compresa."""
    storia = {}
    for g in box_stagione(now):
        L = g.get("L") or []
        im = L.index("MIN") if "MIN" in L else None
        minuti_g = {}
        for t in g.get("T") or []:
            for r in t.get("r", []):
                v = r[4:]
                if im is not None and not r[2] and len(v) > im:
                    minuti_g[str(r[0])] = T.minuti(v[im])
        for pid, vals in (valori_box(g) or {}).items():
            if vals is None:
                continue
            for s, x in vals.items():
                if x is not None:
                    storia.setdefault((pid, s), []).append(x)
            if pid in minuti_g:
                storia.setdefault((pid, "minuti"), []).append(minuti_g[pid])
    return {k: sum(x[-10:]) / len(x[-10:]) for k, x in storia.items()}


# ------------------------------------------------------------------ 1. lista
def data_usa(sigla):
    try:
        with open(LISTE / ("ingresso_partite_%s.csv" % sigla), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                return datetime.date.fromisoformat(r["data"])
    except (OSError, KeyError, ValueError):
        pass
    return datetime.datetime.fromtimestamp(sigla_ts(sigla), UTC).astimezone(T.ET).date()


def righe_lista(now):
    """(righe totali, di cui casuali): più corte durante la fase di misura del margine."""
    if roma(now).date().isoformat() < FASE_MARGINE_FINO:
        return RIGHE_FASE_MARGINE, CASUALI_FASE_MARGINE
    return RIGHE_TOTALI, RIGHE_CASUALI


def prepara_lista(sigla, now, primo_numero=1, gia=None):
    """gia = {(pid, statistica): minuti persi nuovi della squadra} delle liste già inviate per la stessa serata: quelle righe
    passano in fondo, salvo che la squadra abbia avuto assenze nuove nel frattempo (allora il confronto sera/notte serve)."""
    gia = gia or {}
    with open(LISTE / ("lista_%s.csv" % sigla), encoding="utf-8") as f:
        righe = list(csv.DictReader(f))
    d_us = data_usa(sigla)
    evs = T.espn_giorno(d_us) or []
    per_squadra = {}
    for e in evs:
        per_squadra[e["ha"]] = e
        per_squadra[e["aa"]] = e
    medie = medie_recenti(now)
    cand = []
    for r in righe:
        stat = r.get("stat") or "punti"
        e = per_squadra.get(r.get("squadra"))
        if stat not in SCALE or not e or e["start"] <= now + 300:
            continue
        if (medie.get((str(r.get("pid")), "minuti")) or 0) < MIN_MINUTI:
            continue
        p_tutte = {}
        for k, v in r.items():
            if k and k.startswith("p_") and k[2:].isdigit() and fnum(v) is not None:
                p_tutte[k[2:]] = fnum(v)
        scale = [s for s in SCALE[stat] if all(str(g) in p_tutte for g in s)]
        if not scale:
            continue
        gradini = min(scale, key=lambda s: abs(p_tutte[str(s[1])] - 0.5))
        probs = [p_tutte[str(g)] for g in gradini]
        if not any(PROB_MIN <= p <= PROB_MAX for p in probs):
            continue
        mu = fnum(r.get("attesi", r.get("punti_attesi")))
        media = medie.get((str(r["pid"]), stat))
        cand.append({"giocatore": r["nome"], "pid": str(r["pid"]), "squadra": r["squadra"], "stat": stat,
                     "gradini": gradini, "prob": probs, "p_tutte": p_tutte, "mu": mu,
                     "media10": None if media is None else round(media, 1),
                     "mpn": fnum(r.get("minuti_persi_nuovi")) or 0.0, "inizio": e["start"],
                     "partita": "%s-%s" % (e["aa"], e["ha"])})

    def scarto(c):  # quanto il modello si discosta dalla media recente, in proporzione
        if c["mu"] is None or c["media10"] is None:
            return 0
        return abs(c["mu"] - c["media10"]) / max(c["media10"], 1.0)

    def ripetuta(c):
        k = (c["pid"], c["stat"])
        return k in gia and c["mpn"] <= gia[k] + 1

    ordinati = sorted(cand, key=lambda c: (ripetuta(c), 0 if c["mpn"] > 0 else 1, -c["mpn"], -scarto(c)))
    tot_righe, tot_casuali = righe_lista(now)
    n_pri = max(0, tot_righe - tot_casuali)
    pri, resto = ordinati[:n_pri], ordinati[n_pri:]
    seme = int(hashlib.sha256(sigla.encode()).hexdigest()[:8], 16)
    nuove = [c for c in resto if not ripetuta(c)]
    cas = random.Random(seme).sample(nuove, min(tot_casuali, len(nuove)))
    if len(cas) < tot_casuali:
        altre = [c for c in resto if ripetuta(c)]
        cas += random.Random(seme).sample(altre, min(tot_casuali - len(cas), len(altre)))
    for c in pri:
        c["tipo"] = "priorita"
    for c in cas:
        c["tipo"] = "casuale"
    ordine_stat = list(SCALE)
    scelte = sorted(pri + cas, key=lambda c: (c["inizio"], c["partita"], c["giocatore"], ordine_stat.index(c["stat"])))
    for i, c in enumerate(scelte, primo_numero):
        c["n"] = i
    primo = min((e["start"] for e in evs if e["start"] > now), default=None)
    with open(LISTE / ("bot_%s.csv" % sigla), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["numero_riga", "tipo", "giocatore", "pid", "squadra", "partita", "inizio_partita_utc", "statistica",
                    "gradini", "prob_modello", "attesi", "media_ultime10", "minuti_persi_nuovi", "seme"])
        for c in scelte:
            w.writerow([c["n"], c["tipo"], c["giocatore"], c["pid"], c["squadra"], c["partita"], utc_iso(c["inizio"]),
                        c["stat"], " ".join(map(str, c["gradini"])), " ".join("%.3f" % p for p in c["prob"]),
                        c["mu"], c["media10"], c["mpn"], seme])
    return {"data": d_us.isoformat(), "seme": seme, "primo": primo, "righe": scelte, "momento": momento_di(sigla)}


def gradini_txt(c):
    return " ".join("%d+" % g for g in c["gradini"])


def testo_lista(sigla, L):
    t = roma(sigla_ts(sigla))
    nome = "della notte" if L.get("momento", momento_di(sigla)) == "notte" else "della sera"
    serata = datetime.date.fromisoformat(L["data"]).strftime("%d/%m") if L.get("data") else t.strftime("%d/%m")
    out = ["🏀 Lista props bet365 %s – serata %s (calcolata alle %s) – righe %d-%d" % (
        nome, serata, t.strftime("%H:%M"), L["righe"][0]["n"], L["righe"][-1]["n"])]
    partita = None
    for c in L["righe"]:
        if c["partita"] != partita:
            partita = c["partita"]
            out += ["", "%s %s" % (partita, roma(c["inizio"]).strftime("%H:%M"))]
        out.append("%d) %s – %s %s" % (c["n"], c["giocatore"], c["stat"], gradini_txt(c)))
    out += ["", "Rispondi: numero e le 3 quote (es. 1 1.30 1.95 3.40), - se un gradino manca, 1 nc se non c'è niente.",
            "Se bet365 ha gradini diversi: gradino e quota a coppie (es. 1 3 1.12 5 1.40 7 2.55).",
            "Altri book: s = Sisal, l = Lottomatica dopo il numero, poi quota@linea dell'Over (es. 1 s 1.85@24.5).",
            "Pulsanti sotto = statistica che non c'è. /aiuto per gli esempi."]
    return "\n".join(out)


def tastiera(sigla, L):
    bott = [{"text": "❌ %d" % c["n"], "callback_data": "nc|%s|%d" % (sigla, c["n"])} for c in L["righe"]]
    return [bott[i:i + 5] for i in range(0, len(bott), 5)]


def controlla_nuove_liste(st, now):
    for f in sorted(glob.glob(str(LISTE / "lista_*.csv"))):
        sigla = os.path.basename(f)[6:-4]
        try:
            ts = sigla_ts(sigla)
        except ValueError:
            continue
        if sigla in st["liste"] or sigla in st["viste"]:
            continue
        if now - ts > 3 * 3600:
            st["viste"][sigla] = "vecchia"
            continue
        d_us = data_usa(sigla).isoformat()
        stessa = [c for x in st["liste"].values() if x.get("data") == d_us for c in x["righe"]]
        L = prepara_lista(sigla, now, max((c["n"] for c in stessa), default=0) + 1,
                          {(c["pid"], c["stat"]): c.get("mpn", 0) for c in stessa})
        if not L["righe"]:
            st["viste"][sigla] = "vuota"
            log("lista %s: nessuna riga con un gradino fra %.0f%% e %.0f%%" % (sigla, PROB_MIN * 100, PROB_MAX * 100))
            continue
        if notte(now) and not LISTA_NOTTURNA:
            st["viste"][sigla] = "notte"
            log("lista %s non inviata: è notte (LISTA_NOTTURNA = no)" % sigla)
            continue
        if invia(testo_lista(sigla, L), tastiera(sigla, L)):
            L["inviata"] = now
            da_salvare()
            st["liste"][sigla] = L
            st["attiva"] = sigla
            log("lista %s inviata: %d righe" % (sigla, len(L["righe"])))


def lista_per(st, ts, n=None):
    """Lista a cui si riferisce la riga n scritta all'orario ts: la più recente, inviata prima di quel momento
    (e nelle 18 ore precedenti), che contiene il numero n. Senza n: l'ultima inviata."""
    ok = sorted(((L["inviata"], s) for s, L in st["liste"].items()
                 if ts - 18 * 3600 <= L.get("inviata", 0) <= ts + 30), reverse=True)
    for _, s in ok:
        if n is None or riga_n(st["liste"][s], n):
            return s
    return ok[0][1] if ok else None


# ------------------------------------------------------------------ 2-3. risposte e salvataggio
RE_Q = re.compile(r"^\d+(?:[.,]\d+)?$")
RE_RIGA = re.compile(r"^(\d+)[).:]?\s+(.+)$")
NC = {"nc", "x", "non c'è", "non ce", "non c'e", "nessuno"}


def leggi_quota(tok):
    """None = non capita; 'manca' = '-'; altrimenti la quota."""
    if tok in ("-", "–", "—"):
        return "manca"
    if not RE_Q.match(tok):
        return None
    q = fnum(tok)
    return q if 1.01 <= q <= 100 else None


RE_OU = re.compile(r"^(\d+(?:[.,]\d+)?|-)(?:/(\d+(?:[.,]\d+)?|-))?@(\d+(?:[.,]\d+)?)$")


def leggi_ou(tok):
    """'1.85/1.95@24.5' -> (24.5, 1.85, 1.95); '1.85@24.5' o '1.85/-@24.5' -> solo Over; None se non capito."""
    m = RE_OU.match(tok)
    if not m:
        return None
    o = None if m.group(1) == "-" else fnum(m.group(1))
    u = None if not m.group(2) or m.group(2) == "-" else fnum(m.group(2))
    linea = fnum(m.group(3))
    if (o is None and u is None) or not 0.5 <= linea <= 80:
        return None
    if any(q is not None and not 1.01 <= q <= 100 for q in (o, u)):
        return None
    return linea, o, u


def leggi_coppie(L, n, tok):
    """3 quote -> sui gradini suggeriti della riga; numero pari di valori -> coppie gradino-quota. None se non capito."""
    c = riga_n(L, n)
    if len(tok) == 3 and c is not None:
        q = [leggi_quota(t) for t in tok]
        if None not in q:
            return [(g, None if x == "manca" else x) for g, x in zip(c["gradini"], q)]
    if len(tok) < 2 or len(tok) % 2:
        return None
    coppie = []
    for g_tok, q_tok in zip(tok[0::2], tok[1::2]):
        g_tok = g_tok.rstrip("+")
        q = leggi_quota(q_tok)
        if not g_tok.isdigit() or not 1 <= int(g_tok) <= 60 or q is None:
            return None
        coppie.append((int(g_tok), None if q == "manca" else q))
    if len({g for g, _ in coppie}) != len(coppie):
        return None
    return sorted(coppie)


def prepara_csv():
    if QM.exists():
        with open(QM, encoding="utf-8") as f:
            righe = f.read().strip().split("\n")
        testa = righe[0].strip().split(",") if righe else []
        if testa == COLS:
            return
        if testa and set(testa) <= set(COLS):  # stesso formato con colonne in meno: le aggiunge senza perdere niente
            vecchie = leggi_csv()
            for r in vecchie:
                if "mercato" not in testa:
                    r["mercato"] = "gradino"
                if "momento" not in testa:
                    try:
                        r["momento"] = momento_di(r["lista"][6:-4])
                    except (ValueError, KeyError):
                        r["momento"] = ""
            scrivi_csv(vecchie)
            log("quote_manuali.csv: aggiunte le colonne %s" % ", ".join(c for c in COLS if c not in testa))
            return
        if len(righe) > 1:
            vecchio = PROPS / ("quote_manuali_vecchio_%d.csv" % time.time())
            QM.rename(vecchio)
            log("quote_manuali.csv aveva un formato vecchio: spostato in %s" % vecchio.name)
    with open(QM, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(COLS)


def leggi_csv():
    try:
        with open(QM, encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def scrivi_csv(rows):
    da_salvare()
    tmp = QM.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(QM)


def da_salvare():
    FLAG.write_text("1", encoding="utf-8")


def aggiungi_csv(rows):
    da_salvare()
    with open(QM, "a", encoding="utf-8", newline="") as f:
        csv.DictWriter(f, COLS, lineterminator="\n", extrasaction="ignore").writerows(rows)


def superata(sigla, c, now):
    """(True, motivo) se dopo la lista il giocatore o un compagno di rotazione è diventato OUT."""
    try:
        with open(LISTE / ("ingresso_fuori_%s.csv" % sigla), encoding="utf-8") as f:
            prima = {x.strip() for x in f.read().split("\n")[1:] if x.strip()}
    except OSError:
        return False, ""
    nuovi = {pid for pid, s in infortuni().items() if s == "out"} - prima
    if not nuovi:
        return False, ""
    if c["pid"] in nuovi:
        return True, "%s è OUT" % c["giocatore"]
    for pid, nome, _, _ in (rotazioni(now).get(c["squadra"]) or {}).get("rot", []):
        if str(pid) in nuovi:
            return True, "%s (compagno) è OUT" % nome
    return False, ""


def ricalcolo_txt(L, now):
    if not L.get("primo"):
        return "nessun ricalcolo previsto"
    t = L["primo"] - 3600
    if t <= now:
        return "nessun altro ricalcolo prima delle partite"
    if notte(t) and not LISTA_NOTTURNA:
        return "il ricalcolo delle %s non arriverà (notte)" % roma(t).strftime("%H:%M")
    return "ricalcolo alle %s" % roma(t).strftime("%H:%M")


def prob_gradino(c, g):
    d = c.get("p_tutte") or {str(x): p for x, p in zip(c["gradini"], c["prob"])}
    return d.get(str(g))


def registra(st, sigla, n, coppie, t_msg, now, book=BOOKMAKER):
    """coppie = [(gradino, quota oppure None)] oppure None = scala suggerita senza quote (non c'è).
    Ritorna il testo di risposta per la riga."""
    L = st["liste"][sigla]
    c = riga_n(L, n)
    if c is None:
        return "%d) non c'è nella lista (righe %d-%d)." % (n, L["righe"][0]["n"], L["righe"][-1]["n"])
    if t_msg >= c["inizio"]:
        return "%d) %s: partita già iniziata, quote NON salvate." % (n, c["giocatore"])
    if coppie is None:
        coppie = [(g, None) for g in c["gradini"]]
    sup, motivo = superata(sigla, c, now)
    rows, pezzi = [], []
    for g, q in coppie:
        p = prob_gradino(c, g)
        vant = round(p * q - 1, 4) if (q and p is not None) else None
        rows.append({"data": L["data"], "lista": "lista_%s.csv" % sigla, "numero_riga": n, "tipo": c["tipo"],
                     "giocatore": c["giocatore"], "pid": c["pid"], "partita": c["partita"],
                     "inizio_partita_utc": utc_iso(c["inizio"]), "bookmaker": book, "statistica": c["stat"],
                     "soglia": g, "quota": q or "", "orario_risposta_utc": utc_iso(t_msg),
                     "prob_modello": "" if p is None else p,
                     "vantaggio_lordo": "" if vant is None else vant, "lista_superata": "sì" if sup else "no",
                     "valore_reale": "", "esito": "", "momento": L.get("momento", momento_di(sigla)),
                     "mercato": "gradino"})
        if not q:
            pezzi.append("%d+ –" % g)
            continue
        if p is None:
            pezzi.append("%d+ %s (modello non calcola questo gradino)" % (g, it(q)))
            continue
        txt = "%d+ %s (mod %.0f%%" % (g, it(q), 100 * p)
        txt += ")" if sup else " → %s)" % pct(vant)
        pezzi.append(txt)
    aggiungi_csv(rows)
    testo = "%d) %s %s%s: %s" % (n, c["giocatore"], c["stat"],
                                 "" if book == BOOKMAKER else " " + NOME_BOOK.get(book, book), " · ".join(pezzi))
    if sup:
        testo += "\n⚠️ Lista superata (%s), %s. Salvato senza vantaggio." % (motivo, ricalcolo_txt(L, now))
    return testo


def prob_ou(c, linea):
    """(p_over, p_under, p_rimborso) del modello per una linea Over/Under. Linea con mezzo punto: rimborso 0."""
    sopra_th = int(math.floor(linea)) + 1           # Over vince con almeno questo valore
    sotto_th = int(math.ceil(linea))                # Under vince sotto questo valore
    p_o = prob_gradino(c, sopra_th)
    p_ge = p_o if sotto_th == sopra_th else prob_gradino(c, sotto_th)
    if p_o is None or p_ge is None:
        return None, None, None
    p_u = 1 - p_ge
    return p_o, p_u, max(0.0, 1 - p_o - p_u)


def registra_ou(st, sigla, n, linee, t_msg, now, book):
    """linee = [(linea, quota_over o None, quota_under o None)]. Una riga del file per linea."""
    L = st["liste"][sigla]
    c = riga_n(L, n)
    if c is None:
        return "%d) non c'è nella lista (righe %d-%d)." % (n, L["righe"][0]["n"], L["righe"][-1]["n"])
    if t_msg >= c["inizio"]:
        return "%d) %s: partita già iniziata, quote NON salvate." % (n, c["giocatore"])
    sup, motivo = superata(sigla, c, now)
    rows, pezzi = [], []
    for linea, qo, qu in linee:
        p_o, p_u, p_r = prob_ou(c, linea)
        v_o = round(p_o * qo + p_r - 1, 4) if (qo and p_o is not None) else None
        v_u = round(p_u * qu + p_r - 1, 4) if (qu and p_u is not None) else None
        marg = round(1 / qo + 1 / qu - 1, 4) if (qo and qu) else None
        rows.append({"data": L["data"], "lista": "lista_%s.csv" % sigla, "numero_riga": n, "tipo": c["tipo"],
                     "giocatore": c["giocatore"], "pid": c["pid"], "partita": c["partita"],
                     "inizio_partita_utc": utc_iso(c["inizio"]), "bookmaker": book, "statistica": c["stat"],
                     "soglia": int(math.floor(linea)) + 1, "quota": qo or "", "orario_risposta_utc": utc_iso(t_msg),
                     "prob_modello": "" if p_o is None else round(p_o, 3),
                     "vantaggio_lordo": "" if v_o is None else v_o, "lista_superata": "sì" if sup else "no",
                     "valore_reale": "", "esito": "", "momento": L.get("momento", momento_di(sigla)),
                     "mercato": "ou", "linea": linea, "quota_under": qu or "",
                     "prob_under": "" if p_u is None else round(p_u, 3), "vantaggio_under": "" if v_u is None else v_u,
                     "esito_under": "", "margine": "" if marg is None else marg})
        lati = []
        for nome, q, p, v in (("Over", qo, p_o, v_o), ("Under", qu, p_u, v_u)):
            if not q:
                continue
            if p is None:
                lati.append("%s %s" % (nome, it(q)))
            elif sup:
                lati.append("%s %s (mod %.0f%%)" % (nome, it(q), 100 * p))
            else:
                lati.append("%s %s (mod %.0f%% → %s)" % (nome, it(q), 100 * p, pct(v)))
        txt = "%s: %s" % (it(linea, 1), " · ".join(lati))
        if marg is not None:
            txt += " · margine %s%%" % it(100 * marg, 1)
        if p_o is None:
            txt += " (linea fuori dal modello)"
        pezzi.append(txt)
    aggiungi_csv(rows)
    testo = "%d) %s %s %s %s" % (n, c["giocatore"], c["stat"], NOME_BOOK.get(book, book), "\n   ".join(pezzi))
    if sup:
        testo += "\n⚠️ Lista superata (%s), %s. Salvato senza vantaggio." % (motivo, ricalcolo_txt(L, now))
    return testo


def comando(st, testo, now):
    cmd = testo.split()[0].lower().split("@")[0]
    if cmd in ("/start", "/aiuto", "/help"):
        return ESEMPIO
    if cmd == "/lista":
        s = st.get("attiva")
        if not s or s not in st["liste"]:
            return "Nessuna lista attiva per ora."
        invia(testo_lista(s, st["liste"][s]), tastiera(s, st["liste"][s]))
        return None
    if cmd == "/stato":
        rows = leggi_csv()
        chiavi = {(r["lista"], r["numero_riga"]) for r in rows if r["quota"]}
        return "Quote salvate: %d (righe giocatore-statistica con almeno una quota: %d). Lista attiva: %s." % (
            sum(1 for r in rows if r["quota"]), len(chiavi), st.get("attiva") or "nessuna")
    return "Comando sconosciuto.\n\n" + ESEMPIO


def gestisci_testo(st, testo, t_msg, now):
    testo = testo.strip()
    if testo.startswith("/"):
        return comando(st, testo, now)
    if not lista_per(st, t_msg):
        return "Non c'è ancora una lista a cui riferire le quote."
    risposte, errori = [], []
    for riga in [x.strip() for x in testo.split("\n") if x.strip()]:
        m = RE_RIGA.match(riga)
        if not m:
            errori.append(riga)
            continue
        n, resto = int(m.group(1)), m.group(2).strip().lower()
        sigla = lista_per(st, t_msg, n)
        tok = resto.split()
        book = BOOKMAKER
        if tok and tok[0] in LIBRI:
            book = LIBRI[tok.pop(0)]
        resto = " ".join(tok)
        if resto in NC or resto.replace(" ", "") == "---":
            risposte.append(registra(st, sigla, n, None, t_msg, now, book))
            continue
        if any("@" in x for x in tok):
            linee = [leggi_ou(x) for x in tok]
            if not linee or None in linee or len({l[0] for l in linee}) != len(linee):
                errori.append(riga)
                continue
            risposte.append(registra_ou(st, sigla, n, sorted(linee), t_msg, now, book))
            continue
        coppie = leggi_coppie(st["liste"][sigla], n, tok)
        if coppie is None:
            errori.append(riga)
            continue
        risposte.append(registra(st, sigla, n, coppie, t_msg, now, book))
    if errori:
        risposte.append("Non ho capito (niente salvato): %s\n\n%s" % (" | ".join(errori), ESEMPIO))
    return "\n".join(risposte)


def leggi_messaggi(st, now):
    ups = tg("getUpdates", offset=st["offset"], timeout=0, allowed_updates=["message", "callback_query"])
    if not ups:
        return
    da_salvare()
    for u in ups:
        st["offset"] = u["update_id"] + 1
        try:
            if "callback_query" in u:
                cq = u["callback_query"]
                if str((cq.get("from") or {}).get("id")) != CHAT_ID:
                    continue
                tg("answerCallbackQuery", callback_query_id=cq["id"])
                parti = str(cq.get("data", "")).split("|")
                if len(parti) == 3 and parti[0] == "nc" and parti[1] in st["liste"]:
                    invia(registra(st, parti[1], int(parti[2]), None, now, now) + " (non c'è)")
                continue
            msg = u.get("message") or {}
            if str((msg.get("chat") or {}).get("id")) != CHAT_ID or not msg.get("text"):
                continue
            r = gestisci_testo(st, msg["text"], float(msg.get("date") or now), now)
            if r:
                invia(r)
        except Exception:
            log("errore su un messaggio:\n" + traceback.format_exc()[-600:])


def configurazione(st):
    """Senza TELEGRAM_CHAT_ID: risponde a chi scrive con il suo chat id, e basta."""
    ups = tg("getUpdates", offset=st["offset"], timeout=0, allowed_updates=["message"])
    for u in ups or []:
        st["offset"] = u["update_id"] + 1
        chat = ((u.get("message") or {}).get("chat") or {}).get("id")
        if chat:
            invia("Il tuo chat id è: %s\nMettilo nei Secrets del repo come TELEGRAM_CHAT_ID." % chat, chat=chat)
            log("chat id comunicato a chi ha scritto")


# ------------------------------------------------------------------ 4. esiti
def aggiorna_esiti(now):
    rows = leggi_csv()
    da_fare = [r for r in rows if not r["esito"] and (da_iso(r["inizio_partita_utc"]) or now) < now - 3 * 3600]
    if not da_fare:
        return
    idx = {}
    for g in box_stagione(now):
        v = valori_box(g)
        if v is not None:
            idx[(g.get("d"), "%s-%s" % (g.get("a"), g.get("h")))] = v
    cambiate = 0
    for r in da_fare:
        gioc = idx.get((r["data"], r["partita"]))
        if gioc is None:
            continue
        vals = gioc.get(r["pid"])
        x = None if vals is None else vals.get(r["statistica"])
        ou = r.get("mercato") == "ou"
        if x is None:  # non è sceso in campo: rimborsata
            r["valore_reale"], r["esito"] = "", "rimborsata"
            if ou:
                r["esito_under"] = "rimborsata"
        elif ou:
            linea = fnum(r["linea"])
            r["valore_reale"] = int(x)
            r["esito"] = "vinta" if x > linea else ("rimborsata" if x == linea else "persa")
            r["esito_under"] = "vinta" if x < linea else ("rimborsata" if x == linea else "persa")
        else:
            r["valore_reale"] = int(x)
            r["esito"] = "vinta" if x >= fnum(r["soglia"]) else "persa"
        cambiate += 1
    if cambiate:
        scrivi_csv(rows)
        log("esiti completati: %d righe" % cambiate)


# ------------------------------------------------------------------ 5. riepilogo del mattino
def ultime(rows):
    """Per ogni (lista, riga, bookmaker) vale solo l'ultima risposta (tutti i suoi gradini)."""
    ultimo = {}
    for r in rows:
        k = (r["lista"], r["numero_riga"], r["bookmaker"])
        ultimo[k] = max(ultimo.get(k, ""), r["orario_risposta_utc"])
    return [r for r in rows if r["orario_risposta_utc"] == ultimo[(r["lista"], r["numero_riga"], r["bookmaker"])]]


def lati(rows):
    """Ogni quota giocabile come riga a sé: i gradini così come sono, l'Over/Under diviso in due lati."""
    out = []
    for r in rows:
        if r["quota"]:
            out.append(r)
        if r.get("mercato") == "ou" and r.get("quota_under"):
            u = dict(r)
            u.update(quota=r["quota_under"], esito=r.get("esito_under", ""), prob_modello=r.get("prob_under", ""),
                     vantaggio_lordo=r.get("vantaggio_under", ""), lato="under")
            out.append(u)
    return out


def stessa_scommessa(r):
    """Chiave comune a gradino e Over: (serata, giocatore, statistica, gradino). Over 24,5 = gradino 25+."""
    return (r["data"], r["pid"], r["statistica"], int(fnum(r["soglia"])))


def margini(rows):
    """Righe di testo sul ricarico dei book quando c'è solo l'Over (nessun book italiano quota l'Under sui giocatori).
    1) Confronto sulla stessa scommessa: per ogni gradino/Over quotato da almeno 2 book, quanto la probabilità implicita
       di ogni book supera quella del prezzo migliore (0% = è lui il migliore). Media per book, con quante volte è il migliore.
    2) Ricarico realizzato: probabilità implicita media delle quote contro la frequenza reale degli Over/gradini entrati
       (solo esiti vinta/persa). Serve un campione grande: con poche quote è soprattutto rumore."""
    quote = {}
    for r in rows:
        if r["quota"]:
            quote.setdefault(stessa_scommessa(r), {}).setdefault(r["bookmaker"], []).append(1 / fnum(r["quota"]))
    conf = {}
    for k, per_book in quote.items():
        if len(per_book) < 2:
            continue
        imp = {bk: sum(v) / len(v) for bk, v in per_book.items()}
        migliore = min(imp.values())
        for bk, p in imp.items():
            x = conf.setdefault(bk, [0, 0, 0.0])
            x[0] += 1
            x[1] += p <= migliore + 1e-9
            x[2] += p / migliore - 1
    out = []
    if conf:
        out.append("Stessa scommessa su più book (quanto è più caro del migliore):")
        for bk, (n, best, extra) in sorted(conf.items(), key=lambda kv: kv[1][2] / kv[1][0]):
            out.append("• %s: +%s%% in media su %d confronti, il migliore %d volte" % (
                NOME_BOOK.get(bk, bk), it(100 * extra / n, 1), n, best))
    else:
        out.append("Stessa scommessa su più book: ancora nessun confronto (serve la stessa linea su almeno 2 book).")
    out.append("Ricarico realizzato (probabilità implicita media → quote entrate davvero):")
    for bk in sorted({r["bookmaker"] for r in rows}):
        rr = [r for r in rows if r["bookmaker"] == bk and r["quota"] and r["esito"] in ("vinta", "persa")]
        if not rr:
            continue
        imp = sum(1 / fnum(r["quota"]) for r in rr) / len(rr)
        ver = sum(r["esito"] == "vinta" for r in rr) / len(rr)
        out.append("• %s: %s%% → %s%% su %d quote" % (NOME_BOOK.get(bk, bk), it(100 * imp, 0), it(100 * ver, 0), len(rr)))
    return out


def rendimento(rr):
    rr = [r for r in rr if r["quota"] and r["esito"] in ("vinta", "persa")]
    if not rr:
        return "nessuna"
    g = sum(fnum(r["quota"]) - 1 if r["esito"] == "vinta" else -1.0 for r in rr)
    return "%s u su %d (%s)" % (("+" if g >= 0 else "") + it(g), len(rr), pct(g / len(rr)))


def sopra(r):
    v = fnum(r["vantaggio_lordo"])
    return r["lista_superata"] == "no" and v is not None and v >= SOGLIA_VANTAGGIO


def calibrazione(rows, tipo):
    gruppi = {}
    for r in rows:
        if r["tipo"] != tipo or r["esito"] not in ("vinta", "persa"):
            continue
        if fnum(r["prob_modello"]) is None:
            continue
        fascia = int(fnum(r["prob_modello"]) * 10) * 10
        e, n = gruppi.get(fascia, (0, 0))
        gruppi[fascia] = (e + (r["esito"] == "vinta"), n + 1)
    if not gruppi:
        return "nessun dato"
    return " · ".join("%d-%d%%: %d su %d" % (f, f + 10, e, n) for f, (e, n) in sorted(gruppi.items()))


def confronto_momenti(rows):
    """Gradini quotati sia nella lista della sera sia in quella della notte (stesso giocatore, statistica, gradino)."""
    q = {}
    for r in lati(rows):
        if r.get("momento") not in ("sera", "notte"):
            continue
        if r.get("mercato") == "ou":
            et = "%s %s" % ("U" if r.get("lato") == "under" else "O", it(fnum(r["linea"]), 1))
        else:
            et = "%s+" % r["soglia"]
        q.setdefault((r["giocatore"], r["statistica"], NOME_BOOK.get(r["bookmaker"], r["bookmaker"]), et),
                     {})[r["momento"]] = fnum(r["quota"])
    out = []
    for (g, s, bk, et), d in sorted(q.items()):
        if "sera" in d and "notte" in d:
            out.append("%s %s %s %s: %s → %s" % (g, s, bk, et, it(d["sera"]), it(d["notte"])))
    return out


def riepilogo(st, now):
    loc = roma(now)
    if loc.hour < 8:
        return
    d = (loc.date() - datetime.timedelta(days=1)).isoformat()
    if d in st["riepiloghi"]:
        return
    tutte = ultime(leggi_csv())
    sera = [r for r in tutte if r["data"] == d]
    if not sera:
        st["riepiloghi"].append(d)
        return
    if any(not r["esito"] for r in sera) and loc.hour < 12:
        return  # aspetta i box score fino a mezzogiorno
    out = ["☀️ Riepilogo serata %s" % datetime.date.fromisoformat(d).strftime("%d/%m"), ""]
    per_riga = {}
    for r in sera:
        per_riga.setdefault((r["lista"], int(r["numero_riga"])), []).append(r)
    for (lista, n), rr in sorted(per_riga.items()):
        r0 = rr[0]
        vr = r0["valore_reale"]
        stato = "in attesa" if not r0["esito"] else ("non ha giocato" if vr == "" else vr)
        pz = []
        seg = lambda e: {"vinta": "✅", "persa": "❌", "rimborsata": "↩️"}.get(e, "⏳")
        for r in sorted(rr, key=lambda x: (x["bookmaker"] != BOOKMAKER, x["bookmaker"], fnum(x["soglia"]))):
            bk = "" if r["bookmaker"] == BOOKMAKER else NOME_BOOK.get(r["bookmaker"], r["bookmaker"]) + " "
            if r.get("mercato") == "ou":
                parti = []
                if r["quota"]:
                    parti.append("O %s %s" % (it(fnum(r["quota"])), seg(r["esito"])))
                if r.get("quota_under"):
                    parti.append("U %s %s" % (it(fnum(r["quota_under"])), seg(r.get("esito_under"))))
                if parti:
                    pz.append("%s%s: %s" % (bk, it(fnum(r["linea"]), 1), " ".join(parti)))
                continue
            if not r["quota"]:
                continue
            pz.append("%s%s+ %s %s" % (bk, r["soglia"], it(fnum(r["quota"])), seg(r["esito"])))
        out.append("%d) %s %s %s: %s" % (n, r0["giocatore"], r0["statistica"], stato, " · ".join(pz) or "nessuna quota"))
    confronto = confronto_momenti(sera)
    if confronto:
        out += ["", "Stessa riga in tutte e due le liste (quota sera → notte):"] + confronto
    with_q = lambda rr: {(r["lista"], r["numero_riga"]) for r in rr if r["quota"]}
    out += [""] + margini(tutte)
    out += ["", "Rendimento finto (1 unità a quota):"]
    for bk in sorted({r["bookmaker"] for r in tutte}):
        out.append("• %s – stasera %s · totale %s" % (
            NOME_BOOK.get(bk, bk), rendimento(lati([r for r in sera if r["bookmaker"] == bk])),
            rendimento(lati([r for r in tutte if r["bookmaker"] == bk]))))
    for mom in ("sera", "notte"):
        s_m = lati([r for r in sera if r.get("momento") == mom])
        t_m = lati([r for r in tutte if r.get("momento") == mom])
        if not t_m:
            continue
        out += ["• lista %s, tutte – stasera %s · totale %s" % (mom, rendimento(s_m), rendimento(t_m)),
                "• lista %s, vantaggio ≥ %s – stasera %s · totale %s" % (
                    mom, pct(SOGLIA_VANTAGGIO), rendimento([r for r in s_m if sopra(r)]), rendimento([r for r in t_m if sopra(r)]))]
    out += [
            "", "Raccolte in totale: %d righe giocatore-statistica, %d quote" % (
                len(with_q(tutte)), sum(1 for r in tutte if r["quota"])),
            "", "Calibrazione (probabilità del modello → quote entrate):",
            "• priorità: %s" % calibrazione(lati(tutte), "priorita"),
            "• casuali: %s" % calibrazione(lati(tutte), "casuale")]
    if invia("\n".join(out)):
        st["riepiloghi"].append(d)
        da_salvare()
        log("riepilogo %s inviato" % d)


# ------------------------------------------------------------------
def main():
    now = time.time()
    if not TOKEN:
        log("manca il secret TELEGRAM_TOKEN: bot fermo")
        return
    PROPS.mkdir(parents=True, exist_ok=True)
    LISTE.mkdir(parents=True, exist_ok=True)
    st = carica_stato()
    try:
        if not CHAT_ID:
            configurazione(st)
            return
        prepara_csv()
        leggi_messaggi(st, now)
        salva_stato(st)  # subito: se il giro viene interrotto dopo, le risposte lette non si rileggono
        controlla_nuove_liste(st, now)
        aggiorna_esiti(now)
        riepilogo(st, now)
    finally:
        salva_stato(st)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("ERRORE:\n" + traceback.format_exc()[-1500:])
