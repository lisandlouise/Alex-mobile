#!/usr/bin/env python3
"""Tabellini Eurolega dall'API ufficiale (live.euroleague.net, la stessa usata dai pacchetti py-euroleague / euroleague-api).

Per ogni partita e giocatore: minuti, punti, titolare, ha giocato si'/no. Stagioni 2015-16 -> oggi (codici E2015 ... E2026).
Solo libreria standard (non serve installare nulla). Le partite vengono scritte nello stesso formato dei box score ESPN
usati da ricostruisci_assenze.py, cosi' le assenze di rotazione si ricostruiscono con lo stesso metodo (vedi
ricostruisci_assenze_eurolega.py).

Uscite in data/eurolega_api/:
  box/AAAA.jsonl     una riga per partita (AAAA = anno di inizio stagione), con tutti i giocatori delle due squadre
  giocatori.json     codice giocatore -> nome
  partite.csv        una riga per partita: stagione, codice, data, ora, fase, squadre, punteggio, giocatori con minuti
  prova/             risposte grezze dei primi controlli (per verificare il formato)
  riepilogo.md       controlli: partite per stagione, date non lette, partite senza minuti

Modi:
  prova     scarica 2 partite di 3 stagioni e mostra la struttura (da lanciare per primo)
  storico   scarica le stagioni indicate (riprende da dove si e' fermato)
  aggiorna  solo la stagione in corso
  export    ricrea partite.csv e riepilogo.md dai file gia' scaricati
"""
import argparse, csv, datetime, json, os, pathlib, random, re, sys, time, traceback, urllib.error, urllib.request

BASE = "https://live.euroleague.net/api"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
DATA = pathlib.Path(os.environ.get("EL_API_DIR", "data/eurolega_api"))
STAGIONI = list(range(2015, 2027))
PAUSA = 0.3
VUOTI_MAX = 10
T0 = time.time()
CT = {"ok": 0, "fail": 0}
LOG = []


def log(m):
    print(m, flush=True)
    LOG.append(str(m))


def http_json(url, attempts=3):
    last = None
    for i in range(attempts):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, */*"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read().decode("utf-8-sig", "replace")
            CT["ok"] += 1
            if not raw.strip():
                return None, "vuota"
            try:
                return json.loads(raw), raw[:200]
            except ValueError:
                return None, "non JSON: " + raw[:120].replace("\n", " ")
        except urllib.error.HTTPError as e:
            last = "HTTP %s" % e.code
            if e.code in (400, 404):
                break
            time.sleep(2 * (i + 1))
        except Exception as e:
            last = "%s: %s" % (type(e).__name__, e)
            time.sleep(2 * (i + 1))
    CT["fail"] += 1
    return None, last


def minuti(v):
    """'23:12' -> 23.2 (minuti con decimali); 'DNP', vuoto -> 0."""
    if v is None:
        return 0.0
    s = str(v).strip()
    if not s or s.upper() in ("DNP", "-", "--"):
        return 0.0
    m = re.fullmatch(r"(\d+):(\d{1,2})", s)
    if m:
        return int(m.group(1)) + int(m.group(2)) / 60.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def leggi_data(s):
    if not s:
        return None
    s = str(s).strip()
    for cand in (s, s[:10]):
        for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y", "%b %d, %Y", "%B %d, %Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y"):
            try:
                return datetime.datetime.strptime(cand, fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    return "%s-%s-%s" % m.groups() if m else None


def pick(d, *keys, default=None):
    if not isinstance(d, dict):
        return default
    low = {str(k).lower(): v for k, v in d.items()}
    for k in keys:
        if k.lower() in low and low[k.lower()] not in (None, ""):
            return low[k.lower()]
    return default


def tabellino(header, box, anno, code):
    """Costruisce la riga partita nel formato ESPN-compatibile. None se la partita non risulta giocata."""
    stats = box.get("Stats") if isinstance(box, dict) else None
    if not isinstance(stats, list) or len(stats) < 2:
        return None, "senza Stats"
    squadre = []
    tot_min = 0.0
    for i, t in enumerate(stats[:2]):
        giocatori = t.get("PlayersStats") or t.get("playersStats") or []
        righe, cod = [], ""
        for p in giocatori:
            pid = str(pick(p, "Player_ID", "PlayerID", "player_id", default="")).strip()
            if not pid:
                continue
            nome = str(pick(p, "Player", "PlayerName", default="")).strip()
            sq = str(pick(p, "Team", "TeamCode", default="")).strip()
            cod = cod or sq
            m = minuti(pick(p, "Minutes", "Min", default=""))
            tot_min += m
            tit = 1 if str(pick(p, "IsStarter", default="0")).strip().split(".")[0] in ("1", "true", "True") else 0
            pts = pick(p, "Points", default=0)
            try:
                pts = int(float(pts))
            except (TypeError, ValueError):
                pts = 0
            mm = "%d:%02d" % (int(m), int(round((m - int(m)) * 60))) if m > 0 else "0"
            righe.append([pid, tit, 0 if m > 0 else 1, "", mm, pts, tit, nome])
        squadre.append({"t": cod, "n": str(pick(t, "Team", "TeamName", default="")).strip(), "r": righe})
    if tot_min <= 0:
        return None, "nessun minuto (partita non giocata o non ancora pubblicata)"
    codeA = str(pick(header, "CodeTeamA", "HomeCode", default="")).strip() if header else ""
    codeB = str(pick(header, "CodeTeamB", "AwayCode", default="")).strip() if header else ""
    for sq, c in zip(squadre, (codeA, codeB)):
        if not sq["t"]:
            sq["t"] = c
    if not squadre[0]["t"] or not squadre[1]["t"] or squadre[0]["t"] == squadre[1]["t"]:
        return None, "codici squadra mancanti"
    data_raw = pick(header, "Date", "GameDate", default=None) or pick(box, "Date", default=None)
    d = leggi_data(data_raw)
    fase = str(pick(header, "Phase", default="") or pick(box, "Phase", default="")).strip()
    sA = pick(header, "ScoreA", "HomeScore", default=None)
    sB = pick(header, "ScoreB", "AwayScore", default=None)
    g = {"e": "E%d_%03d" % (anno, code), "d": d or "%d-10-01" % anno, "d_ok": 1 if d else 0, "d_raw": str(data_raw or ""),
         "t": str(pick(header, "Hour", "Time", default="") or ""), "st": 2 if fase.upper() in ("RS", "REGULAR SEASON", "") else 3,
         "fase": fase, "round": pick(header, "Round", default=None), "h": squadre[0]["t"],
         "hn": str(pick(header, "TeamA", "HomeTeam", default="") or squadre[0]["n"]).strip(),
         "an": str(pick(header, "TeamB", "AwayTeam", default="") or squadre[1]["n"]).strip(),
         "hs": sA, "as": sB, "L": ["MIN", "PTS", "TIT"], "T": squadre}
    return g, ""


def percorso(anno):
    return DATA / "box" / ("%d.jsonl" % anno)


def carica(anno):
    out = {}
    p = percorso(anno)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    g = json.loads(line)
                    out[g["e"]] = g
                except (ValueError, KeyError):
                    pass
    return out


def salva(anno, partite):
    p = percorso(anno)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    righe = sorted(partite.values(), key=lambda g: (g.get("d", ""), g["e"]))
    tmp.write_text("\n".join(json.dumps(g, ensure_ascii=False, separators=(",", ":")) for g in righe) + "\n", encoding="utf-8")
    tmp.replace(p)


def carica_nomi():
    p = DATA / "giocatori.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def scarica_partita(anno, code, salva_prova=False):
    sc = "E%d" % anno
    h, eh = http_json("%s/Header?gamecode=%d&seasoncode=%s" % (BASE, code, sc))
    time.sleep(PAUSA / 2)
    b, eb = http_json("%s/Boxscore?gamecode=%d&seasoncode=%s" % (BASE, code, sc))
    time.sleep(PAUSA)
    if salva_prova:
        pr = DATA / "prova"
        pr.mkdir(parents=True, exist_ok=True)
        (pr / ("header_%s_%d.json" % (sc, code))).write_text(json.dumps(h, ensure_ascii=False)[:6000] if h is not None else str(eh), encoding="utf-8")
        (pr / ("boxscore_%s_%d.json" % (sc, code))).write_text(json.dumps(b, ensure_ascii=False)[:9000] if b is not None else str(eb), encoding="utf-8")
    if b is None:
        return None, "Boxscore: %s" % eb
    return tabellino(h if isinstance(h, dict) else {}, b, anno, code)


def scarica_stagione(anno, max_secondi, prova=False):
    partite = carica(anno)
    nomi = carica_nomi()
    presenti = {int(e.split("_")[1]) for e in partite}
    massimo = max(presenti) if presenti else 0
    vuoti, nuove, code = 0, 0, 0
    motivi = {}
    while True:
        code += 1
        if code > 500:
            break
        if code in presenti:
            vuoti = 0
            continue
        if time.time() - T0 > max_secondi:
            log("Tempo massimo raggiunto in E%d (si riprende dal giro successivo)" % anno)
            break
        g, mot = scarica_partita(anno, code, salva_prova=(prova or (nuove < 2 and code <= 3)))
        if g is None:
            vuoti += 1
            motivi[mot] = motivi.get(mot, 0) + 1
            if code > massimo and vuoti >= VUOTI_MAX:
                break
            if vuoti >= 40:
                break
            continue
        vuoti = 0
        nuove += 1
        for t in g["T"]:
            for r in t["r"]:
                nomi[r[0]] = r[7]
        partite[g["e"]] = g
        if nuove % 40 == 0:
            salva(anno, partite)
            (DATA).mkdir(parents=True, exist_ok=True)
            (DATA / "giocatori.json").write_text(json.dumps(nomi, ensure_ascii=False), encoding="utf-8")
        if prova and nuove >= 2:
            break
    if nuove or partite:
        salva(anno, partite)
        DATA.mkdir(parents=True, exist_ok=True)
        (DATA / "giocatori.json").write_text(json.dumps(nomi, ensure_ascii=False), encoding="utf-8")
    log("E%d: %d partite nuove, %d in archivio. Scarti: %s" % (anno, nuove, len(partite), motivi if motivi else "nessuno"))
    return nuove, len(partite)


def export_csv():
    righe, conta = [], {}
    for p in sorted((DATA / "box").glob("*.jsonl")) if (DATA / "box").exists() else []:
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            g = json.loads(line)
            n_min = sum(1 for t in g["T"] for r in t["r"] if r[2] == 0)
            c = conta.setdefault(p.stem, {"partite": 0, "date_non_lette": 0, "giocatori_con_minuti": 0})
            c["partite"] += 1
            c["date_non_lette"] += 0 if g.get("d_ok") else 1
            c["giocatori_con_minuti"] += n_min
            righe.append([p.stem + "-" + str((int(p.stem) + 1) % 100).zfill(2), g["e"], g["d"], g.get("t", ""), g.get("fase", ""), g.get("round", ""),
                          g["T"][0]["t"], g["T"][1]["t"], g.get("hn", ""), g.get("an", ""), g.get("hs", ""), g.get("as", ""), n_min])
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / "partite.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["stagione", "partita", "data", "ora", "fase", "giornata", "codice_casa", "codice_ospite", "casa", "ospite",
                    "punteggio_casa", "punteggio_ospite", "giocatori_con_minuti"])
        w.writerows(righe)
    md = ["# Tabellini Eurolega (API ufficiale)", "", "| stagione (anno di inizio) | partite | date non lette | giocatori con minuti |", "|---|---|---|---|"]
    for k in sorted(conta):
        c = conta[k]
        md.append("| %s | %d | %d | %d |" % (k, c["partite"], c["date_non_lette"], c["giocatori_con_minuti"]))
    md += ["", "Una stagione regolare completa ha circa 306 partite (34 squadre-giornate x 18 squadre / 2) piu' i playoff; 2019-20 e' stata interrotta dal Covid."]
    (DATA / "riepilogo.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log("partite.csv: %d righe" % len(righe))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["prova", "storico", "aggiorna", "export"], default="prova")
    ap.add_argument("--seasons", default="", help="anni di inizio separati da virgola, es. 2015,2016")
    ap.add_argument("--max-minutes", type=int, default=240)
    args = ap.parse_args()
    anni = [int(x) for x in args.seasons.split(",") if x.strip()] or STAGIONI
    rc = 0
    try:
        if args.mode == "prova":
            for a in (2015, 2023, 2025):
                scarica_stagione(a, args.max_minutes * 60, prova=True)
            export_csv()
        elif args.mode == "storico":
            for a in sorted(anni, reverse=True):
                scarica_stagione(a, args.max_minutes * 60)
            export_csv()
        elif args.mode == "aggiorna":
            d = datetime.datetime.now(datetime.timezone.utc)
            a = d.year if d.month >= 8 else d.year - 1
            scarica_stagione(a, min(args.max_minutes, 8) * 60)
            export_csv()
        else:
            export_csv()
    except Exception:
        log("ERRORE imprevisto:\n" + traceback.format_exc())
        rc = 1
    log("Richieste riuscite %d, fallite %d" % (CT["ok"], CT["fail"]))
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a", encoding="utf-8") as f:
            f.write("### Tabellini Eurolega\n\n" + "\n".join("- " + l for l in LOG[-40:]) + "\n")
    if CT["ok"] == 0 and CT["fail"] > 0:
        log("ERRORE: nessuna richiesta all'API riuscita")
        rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
