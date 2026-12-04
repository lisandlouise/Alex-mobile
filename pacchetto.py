#!/usr/bin/env python3
"""Raccoglie i file OddsPapi di novembre in un unico zip scaricabile: data/oddspapi/pacchetto_oddspapi.zip
Contiene storico/*.json.gz, indice.csv, mercati_nba.json e un LEGGIMI. Nessuna chiamata di rete. Esce sempre con 0."""
import csv, glob, os, pathlib, traceback, zipfile

OUT = pathlib.Path("data/oddspapi/pacchetto_oddspapi.zip")
LEGGIMI = """Pacchetto OddsPapi (NBA, novembre-dicembre 2026)

indice.csv : una riga per partita (fixtureId, data, inizio_utc, casa, ospite, diretta_id, esito, righe_prima, bookmaker).
             La colonna 'bookmaker' dice quali bookmaker sono stati scaricati per quella partita
             (il primo giro aveva pinnacle,bet365.it,sisal.it; i giri successivi pinnacle,bet365.it,goldbet.it).
             esito 'ok' = file presente; '404' = partita fuori dalla finestra di OddsPapi.
storico/<data>_<fixtureId>.json.gz : JSON compresso con gzip:
  {fixtureId, casa, ospite, inizio_utc,
   quote: {bookmaker: {codiceMercato: {m: famiglia (ML, OU, AH, H1_ML, ...), linea, e: {codiceEsito: [[orario ISO UTC, quota, limite], ...]}}}}}
  Solo righe PRIMA dell'inizio della partita e con flag attivo; ordinate per orario.
  Nella moneyline gli esiti 111 e 112 sono casa e ospite (da verificare con i prezzi).
mercati_nba.json : catalogo OddsPapi dei mercati (codice -> nome, linea, periodo).
Orari tutti in UTC.
"""


def main():
    files = sorted(glob.glob("data/oddspapi/storico/*.json.gz"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_STORED) as z:
        for f in files:
            z.write(f, "storico/" + os.path.basename(f))
        for extra in ("data/oddspapi/indice.csv", "data/oddspapi/mercati_nba.json"):
            if pathlib.Path(extra).exists():
                z.write(extra, os.path.basename(extra))
        z.writestr("LEGGIMI.txt", LEGGIMI)
    idx = []
    try:
        idx = list(csv.DictReader(open("data/oddspapi/indice.csv", encoding="utf-8")))
    except Exception:
        pass
    by = {}
    for r in idx:
        k = (r.get("bookmaker"), r.get("esito"))
        by[k] = by.get(k, 0) + 1
    print("file storico: %d; zip %.1f MB" % (len(files), OUT.stat().st_size / 1e6))
    print("indice per bookmaker/esito: %s" % by)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
