#!/usr/bin/env python3
"""Calendario reale delle esecuzioni dei workflow di raccolta: quante partenze schedulate GitHub ha davvero fatto.
Scrive data/inventario/esecuzioni.md (riepilogo in testa). Solo lettura (gh). Esce sempre con 0."""
import collections, datetime, json, os, pathlib, statistics, subprocess, traceback

OUT = pathlib.Path("data/inventario/esecuzioni.md")
WF = [("raccolta-continua.yml", "Raccolta continua (coordinatore)"), ("collect-diretta-nba.yml", "Diretta quote (manuale)"), ("collect-pinnapi.yml", "Pinnacle (manuale)"), ("collect-espn.yml", "ESPN (manuale/storico)")]
FRESCHEZZA = [("data/pinnapi", "Pinnacle", 180), ("data/espn/infortuni", "Infortuni ESPN", 1440), ("data/espn/box_recenti", "Box score recenti ESPN", 720),
              ("data/espn/box", "Box score storico ESPN (backfill)", None), ("data/diretta_nba/live", "Fotografie Diretta di tutti i book", 360),
              ("data/diretta_nba/2026-27.json", "Archivio stagione corrente Diretta", 360), ("data/registro", "Registro giocate finte (e totale con assenze)", None),
              ("data/props/liste", "Liste props punti", None)]
ATTESI = {"README.md", "collect_pinnapi.py", "collect_espn.py", "oddspapi_storico.py", "inventario.py", "esecuzioni.py", "continuo.py", "registro.py", "registro_totale.py", "props_dati.py", "props_task.py", "modello_punti.py", "pacchetto_analisi.py", "ricostruisci_assenze.py",
          "scripts/collect_diretta_nba.py", ".github/workflows/raccolta-continua.yml", ".github/workflows/collect-diretta-nba.yml",
          ".github/workflows/collect-pinnapi.yml", ".github/workflows/collect-espn.yml", ".github/workflows/oddspapi-storico.yml",
          ".github/workflows/inventario.yml", ".github/workflows/esecuzioni.yml", ".github/workflows/registro-prova.yml", ".github/workflows/assenze.yml", ".github/workflows/props-allena.yml", ".gitattributes"}
L = []


def log(m=""):
    print(m, flush=True); L.append(m)


def runs(wf):
    try:
        out = subprocess.run(["gh", "run", "list", "--workflow", wf, "--limit", "200", "--json", "createdAt,startedAt,updatedAt,event,conclusion,status"],
                             capture_output=True, text=True, timeout=120).stdout
        return json.loads(out)
    except Exception:
        return []


def t(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))


def foto_diretta(now):
    """Le fotografie Diretta: sono arrivate vicino all'inizio? Coincidono con il valore finale salvato?"""
    import glob, json
    log("")
    log("## Fotografie Diretta (e` il test di affidabilita`)")
    n_f = n_r = 0
    ultimo = None
    libri = []
    for f in sorted(glob.glob("data/diretta_nba/live/*.jsonl")):
        n_f += 1
        for line in open(f, encoding="utf-8"):
            try:
                r = json.loads(line)
            except Exception:
                continue
            n_r += 1
            libri.append(len(r.get("b") or {}))
            ultimo = max(ultimo or 0, r.get("t", 0))
    log("- file 'live': %d, rilevazioni %d, book per rilevazione (media) %s, ultima rilevazione %s" % (
        n_f, n_r, ("%.1f" % (sum(libri) / len(libri))) if libri else "n/d",
        datetime.datetime.fromtimestamp(ultimo, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if ultimo else "nessuna"))
    files = sorted(glob.glob("data/diretta_nba/20*.json"))
    if not files:
        return
    try:
        games = list(json.load(open(files[-1], encoding="utf-8")).get("games", {}).values())
    except Exception as e:
        log("- archivio non leggibile: %s" % e)
        return
    ts_now = now.timestamp()
    rec = [g for g in games if g.get("ts") and ts_now - 72 * 3600 <= g["ts"] <= ts_now]
    log("- partite iniziate nelle ultime 72 ore: %d" % len(rec))
    righe, vicini = [], []
    for g in sorted(rec, key=lambda g: g["ts"]):
        sn = [x for x in (g.get("snaps") or []) if x and x[0] <= g["ts"] and x[1] is not None]
        ult = (g["ts"] - sn[-1][0]) / 60.0 if sn else None
        ml = ((g.get("odds") or {}).get("ml")) or {}
        fin = (ml.get("h") or {}).get("v")
        righe.append("  %s-%s: fotografie %d, ultima a %s minuti dall'inizio, valore finale casa %s, ultima fotografia casa %s" % (
            g.get("hn"), g.get("an"), len(sn), "n/d" if ult is None else "%.0f" % ult, fin, sn[-1][1] if sn else "n/d"))
        if sn and ult is not None and ult <= 90 and fin:
            vicini.append((fin - sn[-1][1], ult))
    for r in righe[-14:]:
        log(r)
    log("- partite con ultima fotografia a 90 minuti o meno dall'inizio: %d su %d" % (len(vicini), len(rec)))
    if vicini:
        uguali = sum(1 for d, _ in vicini if abs(d) <= 0.011)
        log("  valore finale uguale alla fotografia (+-0.01): %d; piu' alto: %d; piu' basso: %d; differenza assoluta media %.3f" % (
            uguali, sum(1 for d, _ in vicini if d > 0.011), sum(1 for d, _ in vicini if d < -0.011),
            sum(abs(d) for d, _ in vicini) / len(vicini)))
    futuri = [g for g in games if g.get("st") == 1 and g.get("ts") and ts_now < g["ts"] <= ts_now + 24 * 3600]
    log("- partite nelle prossime 24 ore: %d; con almeno una fotografia: %d" % (len(futuri), sum(1 for g in futuri if any(x and x[1] is not None for x in (g.get("snaps") or [])))))


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    log("# Esecuzioni reali dei workflow - %s UTC" % now.strftime("%Y-%m-%d %H:%M"))
    for wf, label in WF:
        rs = runs(wf)
        sch = sorted([r for r in rs if r.get("event") == "schedule"], key=lambda r: r["createdAt"])
        log("")
        log("## %s (%s)" % (label, wf))
        if not rs:
            log("- nessuna esecuzione trovata")
            continue
        last24 = [r for r in sch if now - t(r["createdAt"]) <= datetime.timedelta(hours=24)]
        log("- esecuzioni totali lette: %d; schedulate: %d; manuali: %d" % (len(rs), len(sch), sum(1 for r in rs if r.get("event") == "workflow_dispatch")))
        log("- schedulate nelle ultime 24 ore: %d" % len(last24))
        if len(sch) >= 2:
            gaps = [(t(b["createdAt"]) - t(a["createdAt"])).total_seconds() / 60.0 for a, b in zip(sch, sch[1:])]
            log("- minuti tra una partenza schedulata e la successiva: mediana %.0f, massimo %.0f" % (statistics.median(gaps), max(gaps)))
        log("- esiti schedulate: %s" % dict(collections.Counter(r.get("conclusion") or r.get("status") for r in sch)))
        byh = collections.Counter(t(r["createdAt"]).strftime("%H") for r in last24)
        log("- partenze per ora UTC nelle ultime 24 ore: %s" % " ".join("%s:%d" % (h, byh[h]) for h in sorted(byh)))
        log("- ultime 12 schedulate (UTC, esito, minuti di durata):")
        for r in sch[-12:]:
            try:
                dur = (t(r["updatedAt"]) - t(r["startedAt"])).total_seconds() / 60.0
            except Exception:
                dur = -1
            log("  %s %s %.0f" % (r["createdAt"][:16], r.get("conclusion") or r.get("status"), dur))
    log("")
    log("## Freschezza dei dati (ultimo commit)")
    for path, label, soglia in FRESCHEZZA:
        try:
            out = subprocess.run(["git", "log", "-1", "--format=%cI", "--", path], capture_output=True, text=True, timeout=60).stdout.strip()
        except Exception:
            out = ""
        if not out:
            log("- %s (%s): nessun commit" % (label, path))
            continue
        age = (now - t(out)).total_seconds() / 60.0
        verdict = "" if soglia is None else (" OK" if age <= soglia else " DA CONTROLLARE (oltre %d min)" % soglia)
        log("- %s (%s): %s UTC, %.0f minuti fa%s" % (label, path, out[:16].replace("T", " "), age, verdict))
    foto_diretta(now)
    log("")
    log("## File non previsti (da valutare per la cancellazione)")
    try:
        files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, timeout=60).stdout.split("\n")
    except Exception:
        files = []
    strani = [f for f in files if f and f not in ATTESI and not f.startswith("data/")]
    log("- fuori da data/: %s" % (", ".join(strani) if strani else "nessuno"))
    cart = collections.Counter("/".join(f.split("/")[:2]) for f in files if f.startswith("data/"))
    log("- cartelle in data/ (file): " + ", ".join("%s %d" % (k, v) for k, v in sorted(cart.items())))
    dim = collections.Counter()
    for f in files:
        if f and f.startswith("data/") and os.path.exists(f):
            dim["/".join(f.split("/")[:3] if f.startswith("data/espn/") or f.startswith("data/diretta_nba/") else f.split("/")[:2])] += os.path.getsize(f)
    log("- dimensione per cartella (MB): " + ", ".join("%s %.1f" % (k, v / 1e6) for k, v in dim.most_common(12)))
    try:
        gitsz = subprocess.run(["git", "count-objects", "-vH"], capture_output=True, text=True, timeout=60).stdout.replace("\n", "; ")
        log("- cronologia git: " + gitsz[:300])
    except Exception:
        pass
    try:
        tot = sum(os.path.getsize(f) for f in files if f and os.path.exists(f))
        log("- file tracciati %d, dimensione totale %.1f MB" % (len([f for f in files if f]), tot / 1e6))
    except Exception:
        pass
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(L) + "\nERRORE:\n" + traceback.format_exc(), encoding="utf-8")
