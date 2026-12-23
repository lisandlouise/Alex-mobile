#!/usr/bin/env python3
"""Coordinatore della raccolta continua: resta attivo per ~5h40 e richiama a intervalli i collector.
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
Salva nel repository: Pinnacle/ESPN ogni 30 min, Diretta ogni 2 ore, tutto a fine corsa.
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
BOT_FLAG = pathlib.Path("data/props/bot_da_salvare")
BOT_EL_FLAG = pathlib.Path("data/eurolega/bot_da_salvare")
SAVES = [
    ("rapido", ["data/pinnapi", "data/espn", "data/diretta_nba/live", "data/diretta_eurolega/live", "data/eurolega", "data/registro", "data/props", "data/inventario/log_coordinatore.txt"], 1800),
    ("diretta", ["data/diretta_nba", "data/diretta_eurolega", "data/campionati", "data/eurolega_api"], 7200),
]


def sh(cmd, timeout=300):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 1, str(e)


def save(paths, label):
    scrivi_diario()
    sh(["git", "config", "user.name", "github-actions[bot]"])
    sh(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"])
    present = [p for p in paths if pathlib.Path(p).exists()]
    if present:
        sh(["git", "add"] + present)
    if sh(["git", "diff", "--cached", "--quiet"])[0] != 0:
        rc, out = sh(["git", "commit", "-m", "Raccolta continua: %s" % label])
        if rc != 0:
            log("commit non riuscito: %s" % out[-200:])
            return
    # commit locali non ancora spediti si riprovano ad ogni salvataggio
    for i in range(3):
        rc, out = sh(["git", "pull", "--rebase", "--autostash", "origin", "main"], 300)
        if rc == 0:
            rc, out = sh(["git", "push", "origin", "HEAD:main"], 300)
            if rc == 0:
                log("salvato: %s" % label)
                return
        sh(["git", "rebase", "--abort"])
        time.sleep(5 * (i + 1))
    log("salvataggio %s non riuscito, riprovo al prossimo giro: %s" % (label, out[-200:]))


def main():
    log("avvio, durata massima %.0f minuti" % MAX_MIN)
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
    save(["data/pinnapi", "data/espn", "data/diretta_nba", "data/diretta_eurolega", "data/campionati", "data/eurolega_api", "data/eurolega", "data/registro", "data/props"], "finale")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("ERRORE:\n" + traceback.format_exc())
