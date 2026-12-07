#!/usr/bin/env python3
"""Crea data/espn/pacchetto_analisi.zip per la chat di analisi (nessuna chiamata di rete).

Contenuto: partite_squadra.csv, assenze/AAAA-MM.csv, box_giocatori.csv (box score ridotto), stato_box.json, LEGGIMI.txt
Va eseguito DOPO ricostruisci_assenze.py.
"""
import csv, datetime, glob, io, json, os, zipfile
from ricostruisci_assenze import ROOT, OUT, leggi_partite, filtra_nba, minuti

ZIP = os.path.join(ROOT, "pacchetto_analisi.zip")
COLONNE = ["data", "event", "squadra", "avversario", "casa", "pid", "nome", "titolare", "non_gioca", "motivo_dnp",
           "minuti", "punti", "rimbalzi", "assist", "triple_fatte", "triple_tentate", "tiri_tentati",
           "tiri_liberi_tentati", "palle_perse", "plus_minus", "tipo_partita"]
LEGGIMI = """PACCHETTO ANALISI ESPN - generato {ora} UTC

box_giocatori.csv   Box score per giocatore (solo partite fra squadre NBA; colonna tipo_partita: 1 preseason, 2 regolare, 3 playoff, 5 play-in), una riga per giocatore e partita (anche chi non gioca, con non_gioca=1: include chi e' in lista ma ha 0 minuti).
                    casa=1 se la squadra gioca in casa. minuti, punti, rimbalzi, assist, triple (fatte/tentate), tiri_tentati
                    (dal campo, triple comprese), tiri_liberi_tentati, palle_perse, plus_minus. Celle vuote = ESPN non da' il dato.
partite_squadra.csv Una riga per squadra e partita. valutata=0 nelle prime 5 partite di stagione e in tutta la preseason (assenze non calcolate).
                    tipo_partita: 1 preseason, 2 stagione regolare, 3 playoff, 5 play-in (campo ESPN).
                    assenti_rotazione / min_medi_persi = assenti di rotazione totali e minuti medi che portavano.
                    nuove_assenze / minuti_persi_nuovi = assenti oggi che avevano giocato la partita precedente della squadra.
                    assenze_in_corso / minuti_persi_noti = gli altri (assenti da piu' di una partita).
assenze/AAAA-MM.csv Una riga per giocatore di rotazione assente. nuova_assenza=1 se giocava la partita precedente.
                    partite_consecutive_assente, ultima_partita_giocata, motivo_box (scritto da ESPN in quella partita),
                    motivo_noto (ultimo motivo scritto durante l'assenza), tipo_motivo.
stato_box.json      Giorni di box score scaricati (array 'fatti'). Mancano pochi giorni con partite rinviate.

REGOLE
- motivo_dnp (box) c'e' solo per chi non ha giocato. 'COACH'S DECISION' e' l'etichetta predefinita di ESPN per quasi tutti i
  non-giocatori: non e' una scelta tecnica verificata. Per questo tipo_motivo=scelta_tecnica nelle assenze di rotazione e' poco affidabile.
- tipo_partita: 1 preseason, 2 stagione regolare, 3 playoff, 5 play-in.
- Nelle partite di preseason del 2021 ci sono pochi box score incompleti (squadre con meno di 150 minuti totali): la preseason va comunque ignorata.
- La preseason non entra nel calcolo delle assenze (minuti non rappresentativi); amichevoli con squadre estere e All-Star sono escluse.
- Rotazione = primi 8 per minuti medi (minimo 15) nelle ultime 10 partite GIOCATE con la squadra nella stessa stagione.
- Sono assenze DEDOTTE dai box score, non infortuni ufficiali. Il motivo di ESPN c'e' solo in circa il 30% dei casi.
- tipo_motivo: infortunio, malattia, riposo, sospeso, scelta_tecnica, personale, non_con_squadra, non_vestito, altro,
  ignoto, uscito, scambiato.
- 'uscito' (solo stagioni concluse): non rigioca piu' con nessuna squadra (taglio, ritiro, stagione finita) e ESPN non
  scrive un infortunio: si tengono solo le prime 3 partite di assenza. 'scambiato': rigioca piu' avanti con un'altra squadra.
- Nella stagione in corso non si sa se un giocatore rigiochera', quindi 'uscito' non viene assegnato.
- Un'assenza lunga con motivo infortunio resta per tutta la durata.
- Gli infortuni ufficiali ESPN con orario esistono solo dal 4/12/2026 (data/espn/infortuni).
"""


def num(x):
    try:
        return int(x)
    except (ValueError, TypeError):
        return ""


def coppia(x):
    """'4-10' -> (4, 10)"""
    try:
        a, b = str(x).split("-")
        return int(a), int(b)
    except (ValueError, TypeError):
        return "", ""


def scrivi_box(w, partite, nomi, da_data=""):
    """Scrive su `w` (csv.writer) una riga per giocatore e partita; restituisce il numero di righe."""
    n = 0
    for g in partite:
        if da_data and (g.get("d") or "") < da_data:
            continue
        L = g.get("L") or []
        ix = {k: L.index(k) for k in ("MIN", "PTS", "FG", "3PT", "FT", "REB", "AST", "TO", "+/-") if k in L}

        def v(vals, k):
            i = ix.get(k)
            return vals[i] if i is not None and i < len(vals) else ""
        squadre = g.get("T") or []
        abbr = [t.get("t") for t in squadre]
        for i, t in enumerate(squadre):
            sq = t.get("t")
            opp = abbr[1 - i] if len(abbr) == 2 else ""
            casa = 1 if sq == g.get("h") else 0
            for r in t.get("r", []):
                pid, tit, nog, mot, vals = r[0], r[1], r[2], r[3], r[4:]
                if not nog and minuti(v(vals, "MIN")) == 0:
                    nog = 1  # in lista ma senza minuti: non ha giocato
                if nog:
                    mins = pts = reb = ast = tf = tt = fga = fta = to = pm = ""
                else:
                    mot = ""  # ESPN scrive 'COACH'S DECISION' di default anche per chi ha giocato: lo ignoriamo
                    mins, pts, reb, ast, to, pm = minuti(v(vals, "MIN")), num(v(vals, "PTS")), num(v(vals, "REB")), num(v(vals, "AST")), num(v(vals, "TO")), num(str(v(vals, "+/-")).replace("+", ""))
                    tf, tt = coppia(v(vals, "3PT"))
                    fga = coppia(v(vals, "FG"))[1]
                    fta = coppia(v(vals, "FT"))[1]
                w.writerow([g.get("d"), g.get("e"), sq, opp, casa, pid, nomi.get(pid, ""), tit, nog, mot,
                            mins, pts, reb, ast, tf, tt, fga, fta, to, pm, g.get("st")])
                n += 1
    return n


def main():
    nomi = {}
    for fn in ("giocatori.json", "giocatori_recenti.json"):
        try:
            nomi.update(json.load(open(os.path.join(ROOT, fn), encoding="utf-8")))
        except (OSError, ValueError):
            pass
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLONNE)
    partite, _ = filtra_nba(leggi_partite())
    n = scrivi_box(w, partite, nomi)
    ora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("LEGGIMI.txt", LEGGIMI.format(ora=ora))
        z.writestr("box_giocatori.csv", buf.getvalue())
        z.write(os.path.join(OUT, "partite_squadra.csv"), "partite_squadra.csv")
        for f in sorted(glob.glob(os.path.join(OUT, "20*.csv"))):
            z.write(f, "assenze/" + os.path.basename(f))
        p = os.path.join(ROOT, "stato_box.json")
        if os.path.exists(p):
            z.write(p, "stato_box.json")
    print("Pacchetto: %d righe box, %.1f MB -> %s" % (n, os.path.getsize(ZIP) / 1e6, ZIP))


if __name__ == "__main__":
    main()
