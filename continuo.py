#!/usr/bin/env python3
"""Coordinatore della raccolta continua (24/12: props e pinnapi NBA spenti, vedi gli interruttori PROPS_ATTIVI e PINNAPI_NBA; i testi qui sotto descrivono il quadro completo): resta attivo per ~5h40 e richiama a intervalli i collector.
  Pinnacle (pinnapi)      ogni 15 min di sera/notte (UTC 15-04), ogni ora altrimenti  [tetto 40 richieste/giorno nello script; ogni 15 min solo nelle 2 ore prima di una partita, altrimenti ogni 2 ore]
  Quote Diretta (update)  ogni 10 min nelle ore delle partite (UTC 16-05), ogni ora altrimenti
  Infortuni ESPN          ogni 20 min (UTC 12-04), ogni ora altrimenti
  Box score ESPN recenti  ogni 3 ore
  Registro giocate finte  ogni 30 min (registra dopo le 08:00 italiane, completa le righe a partita finita)
  Registro 'totale con assenze' ogni 5 min la sera (registra le soglie 40/70, quote a -60 e -15 minuti, completa a partita finita)
  Registro 'evento_pinnacle' ogni 5 min la sera (UTC 15-05), ogni 30 min altrimenti: eventi di movimento Pinnacle >= 3 punti in 30 minuti, quote dei book nelle fotografie vicine, chiusura e risultato
  Lista props punti       ogni 5 min controlla; gira alle 18:00 italiane e 1 ora prima della prima partita
  Bot Telegram props      ogni 5 min la sera (UTC 12-05), ogni 15 min altrimenti: invia la lista, legge le quote, esiti e riepilogo;
                          se ha scritto qualcosa (lascia il file data/props/bot_da_salvare) si salva data/props subito
Salva nel repository: Pinnacle/ESPN ogni 30 min, Diretta ogni 2 ore, tutto a fine corsa. Salvataggio senza rebase: un conflitto non blocca piu' nulla (vedi save()).
Non ferma mai il ciclo per un errore. Solo libreria standard."""
import collections, datetime, os, pathlib, subprocess, sys, time, traceback

PY = sys.executable
MAX_MIN = float(os.environ.get("MAX_MIN", "335"))
START = time.time()
TICK = float(os.environ.get("TICK", "20"))


def utc_h():
    return datetime.datetime.now(datetime.timezone.utc).hour


DIARIO = collections.deque(maxlen=300)
DIARIO_FILE = pathlib.Path("data/inventario/log_coordinatore.txt")


def log(m):
    riga = "[%s] %s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), m)
    print(riga, flush=True)
    DIARIO.append(riga)


def scrivi_diario():
    try:
        DIARIO_FILE.parent.mkdir(parents=True, exist_ok=True)
        DIARIO_FILE.write_text("\n".join(DIARIO) + "\n", encoding="utf-8")
    except Exception:
        pass


# data/campionati ha UN SOLO scrittore alla volta. Mentre gira il workflow "Campionati nazionali (quote)" lo scrive lui:
# il coordinatore non aggiorna ne' salva quella cartella. A scarico finito, portare a True per riprendere l'aggiornamento della stagione in corso.
CAMPIONATI_NEL_COORDINATORE = False

# INTERRUTTORI (24/12/2026): processi NBA non piu' utili, spenti senza cancellare dati ne' file. Per riaccendere: portare a True.
PROPS_ATTIVI = False      # lista props punti (props_task.py) e bot Telegram props (bot/bot_props.py): niente piu' liste ne' messaggi
PINNAPI_NBA = False       # raccolta Pinnacle NBA (collect_pinnapi.py) e registro eventi_pinnacle (registro_eventi.py); le 100 richieste/giorno vanno al tennis

TASKS = [
    # nome, comando, durata massima (s), intervallo (s) in funzione dell'ora UTC
    ("totale", [PY, "registro_totale.py"], 240, lambda h: 300 if (h >= 12 or h <= 5) else 1800),
    ("eventi", [PY, "registro_eventi.py"], 120, lambda h: 300 if (h >= 15 or h <= 5) else 1800),
    ("props", [PY, "props_task.py"], 1200, lambda h: 300 if (h >= 12 or h <= 5) else 3600),
    ("bot_props", [PY, "bot/bot_props.py"], 120, lambda h: 300 if (h >= 12 or h <= 5) else 900),
    ("pinnapi", [PY, "collect_pinnapi.py"], 240, lambda h: 900 if (h >= 15 or h <= 4) else 3600),
    ("diretta", [PY, "scripts/collect_diretta_nba.py", "--mode", "update", "--max-minutes", "8"], 720, lambda h: 240 if (h >= 17 or h <= 2) else 600 if (h >= 16 or h <= 5) else 3600),
    ("espn_infortuni", [PY, "collect_espn.py", "--mode", "injuries"], 240, lambda h: 1200 if (h >= 12 or h <= 4) else 3600),
    ("espn_box", [PY, "collect_espn.py", "--mode", "boxscores", "--days", "3", "--max-minutes", "20"], 1500, lambda h: 3600 if (h >= 12 or h <= 5) else 10800),
    ("registro", [PY, "registro.py"], 300, lambda h: 1800),
    ("eurolega", [PY, "scripts/collect_diretta_eurolega.py", "--mode", "aggiorna", "--max-minutes", "4"], 480, lambda h: 240 if 14 <= h <= 21 else 600),
    ("reg_eurolega", [PY, "registro_eurolega.py"], 120, lambda h: 900),
    ("bot_eurolega", [PY, "bot/bot_eurolega.py"], 120, lambda h: 300 if 11 <= h <= 22 else 1800),
    ("campionati", [PY, "scripts/collect_diretta_campionati.py", "--mode", "aggiorna"], 600, lambda h: 21600),
    ("api_eurolega", [PY, "scripts/collect_euroleague_api.py", "--mode", "aggiorna"], 720, lambda h: 21600),
    ("assenze_eurolega", [PY, "ricostruisci_assenze_eurolega.py"], 300, lambda h: 21600),
]
if not CAMPIONATI_NEL_COORDINATORE:
    TASKS = [t for t in TASKS if t[0] != "campionati"]
if not PROPS_ATTIVI:
    TASKS = [t for t in TASKS if t[0] not in ("props", "bot_props")]
if not PINNAPI_NBA:
    TASKS = [t for t in TASKS if t[0] not in ("pinnapi", "eventi")]
BOT_FLAG = pathlib.Path("data/props/bot_da_salvare")
BOT_EL_FLAG = pathlib.Path("data/eurolega/bot_da_salvare")
SAVES = [
    ("rapido", ["data/pinnapi", "data/espn", "data/diretta_nba/live", "data/diretta_eurolega/live", "data/eurolega", "data/registro", "data/props", "data/inventario/log_coordinatore.txt"], 1800),
    ("diretta", ["data/diretta_nba", "data/diretta_eurolega", "data/eurolega_api"] + (["data/campionati"] if CAMPIONATI_NEL_COORDINATORE else []), 7200),
]
# cartelle di cui il coordinatore e' l'unico scrittore: in caso di conflitto vince la sua versione
PROPRIE = ["data/pinnapi", "data/espn", "data/diretta_nba", "data/diretta_eurolega", "data/eurolega", "data/registro", "data/props", "data/inventario"]
# cartelle che possono scrivere anche i workflow manuali: in caso di conflitto vince la versione gia' nel repository
CONDIVISE = ["data/eurolega_api", "data/campionati"]


def sh(cmd, timeout=300):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 1, str(e)


def git(args, timeout=300):
    return sh(["git"] + args, timeout)


def sotto(f, cartelle):
    return any(f == c or f.startswith(c.rstrip("/") + "/") for c in cartelle)


def ripara_git():
    """Se un rebase o un merge e' rimasto a meta' (conflitto), lo annulla: non deve mai bloccare i salvataggi successivi."""
    gd = pathlib.Path(".git")
    if (gd / "rebase-merge").exists() or (gd / "rebase-apply").exists():
        log("rebase rimasto a meta': annullato (%s)" % git(["rebase", "--abort"])[0])
    if (gd / "MERGE_HEAD").exists():
        log("merge rimasto a meta': annullato (%s)" % git(["merge", "--abort"])[0])


def _righe(out):
    return [l for l in out.split("\n") if l.strip()]


def _in_blocchi(cmd, files, n=200):
    rc = 0
    for i in range(0, len(files), n):
        rc |= git(cmd + ["--"] + files[i:i + n])[0]
    return rc


def save(paths, label):
    """Salva nel repository senza mai fare rebase/merge: allinea il ramo locale al repository (reset --mixed, i file di lavoro
    restano), aggiorna i file che qualcun altro ha cambiato e che qui non sono stati toccati, poi committa solo le cartelle
    del salvataggio. Conflitti: nelle cartelle PROPRIE vince il coordinatore, nelle CONDIVISE vince il repository."""
    scrivi_diario()
    git(["config", "user.name", "github-actions[bot]"])
    git(["config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"])
    ripara_git()
    ultimo = ""
    for tent in range(4):
        if tent:
            time.sleep(5 * tent)
        rc, out = git(["fetch", "origin", "main"])
        if rc != 0:
            ultimo = "fetch: " + out[-150:]
            continue
        rc, base = git(["merge-base", "HEAD", "origin/main"])
        base = base.strip() if rc == 0 and base.strip() else "origin/main"
        nostri = set(_righe(git(["diff", "--name-only", base])[1])) | set(_righe(git(["ls-files", "--others", "--exclude-standard"])[1]))
        remoti = set(_righe(git(["diff", "--name-only", base, "origin/main"])[1])) if base != "origin/main" else set()
        rc, out = git(["reset", "--mixed", "origin/main"])
        if rc != 0:
            ultimo = "reset: " + out[-150:]
            continue
        conflitti = nostri & remoti
        scartati = sorted(f for f in conflitti if sotto(f, CONDIVISE))
        if scartati:
            _in_blocchi(["checkout"], scartati)                       # vince il repository
        da_aggiornare = [f for f in _righe(git(["diff", "--name-only"])[1]) if f not in nostri]
        if da_aggiornare:
            _in_blocchi(["checkout"], da_aggiornare)                  # codice e dati cambiati altrove, non toccati qui
        da_salvare = sorted(f for f in nostri if f not in scartati and sotto(f, paths))
        if da_salvare:
            _in_blocchi(["add", "-A"], da_salvare)
        if git(["diff", "--cached", "--quiet"])[0] == 0:
            log("salvataggio %s: niente da salvare (%d file del repository aggiornati)" % (label, len(da_aggiornare)))
            return
        rc, out = git(["commit", "-m", "Raccolta continua: %s" % label])
        if rc != 0:
            ultimo = "commit: " + out[-150:]
            continue
        rc, out = git(["push", "origin", "HEAD:main"])
        if rc == 0:
            log("salvato: %s (%d file%s%s)" % (label, len(da_salvare), ", %d lasciati al repository" % len(scartati) if scartati else "",
                                                 ", %d aggiornati dal repository" % len(da_aggiornare) if da_aggiornare else ""))
            return
        ultimo = "push: " + out[-150:]
    log("salvataggio %s non riuscito, riprovo al prossimo giro: %s" % (label, ultimo))


def main():
    log("avvio, durata massima %.0f minuti" % MAX_MIN)
    ripara_git()
    due = {n: 0.0 for n, *_ in TASKS}
    saved = {n: START for n, *_ in SAVES}
    last_ok = {}
    while time.time() - START < MAX_MIN * 60:
        for name, cmd, tmo, every in TASKS:
            if time.time() < due[name]:
                continue
            if time.time() - START > MAX_MIN * 60 - 60:
                break
            t0 = time.time()
            try:
                rc, out = sh(cmd, tmo)
            except Exception:
                rc, out = 1, traceback.format_exc()
            tail = " | ".join([l for l in out.strip().split("\n") if l.strip()][-4:])[:400]
            log("%s: codice %s in %.0fs - %s" % (name, rc, time.time() - t0, tail))
            due[name] = time.time() + every(utc_h())
            if name == "bot_props" and BOT_FLAG.exists():
                try:
                    BOT_FLAG.unlink()
                except OSError:
                    pass
                save(["data/props"], "bot props")
            if name == "bot_eurolega" and BOT_EL_FLAG.exists():
                try:
                    BOT_EL_FLAG.unlink()
                except OSError:
                    pass
                save(["data/eurolega"], "bot eurolega")
        for name, paths, every in SAVES:
            if time.time() - saved[name] >= every:
                save(paths, name)
                saved[name] = time.time()
        time.sleep(TICK)
    log("fine del tempo: salvataggio finale")
    save(["data/pinnapi", "data/espn", "data/diretta_nba", "data/diretta_eurolega", "data/eurolega_api", "data/eurolega", "data/registro", "data/props", "data/inventario"]
         + (["data/campionati"] if CAMPIONATI_NEL_COORDINATORE else []), "finale")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("ERRORE:\n" + traceback.format_exc())
