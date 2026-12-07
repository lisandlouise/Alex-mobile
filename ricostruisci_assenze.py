#!/usr/bin/env python3
"""Ricostruisce le assenze storiche dai box score ESPN gia' scaricati (nessuna chiamata di rete). Versione 3.

ESPN non conserva lo storico degli infortuni, ma ogni box score dice chi ha giocato.
Per ogni squadra e partita, i giocatori di ROTAZIONE (primi 8 per minuti medi, con almeno 15 minuti medi,
calcolati sulle ultime 10 partite GIOCATE con quella squadra nella stessa stagione) che non hanno giocato
sono "assenti". Un giocatore resta assente finche' non rigioca (le assenze lunghe non spariscono) e smette
di contare per la vecchia squadra quando compare in un box di un'altra squadra (scambio).
TIPO 'uscito': in una stagione GIA' CONCLUSA, il giocatore non rigioca piu' con nessuna squadra (taglio, ritiro,
stagione finita): si tengono solo le prime 3 partite di assenza e poi non conta piu'. Se ESPN indica un
infortunio resta infortunio con tutta la durata (interruttore USCITO_ANCHE_SE_INFORTUNIO).
TIPO 'scambiato': non rigioca piu' con questa squadra ma gioca con un'altra piu' avanti nella stagione.
E' una DEDUZIONE dalle assenze, non un infortunio ufficiale.

Uscite in data/espn/assenze/:
  AAAA-MM.csv            una riga per giocatore di rotazione assente in quella partita
  partite_squadra.csv    una riga per squadra e partita: assenti totali, nuovi e in corso, con i minuti medi persi
  riepilogo.md           controlli e statistiche (leggere questo per primo)
"""
import csv, datetime, glob, json, os
from collections import Counter, defaultdict, deque

ROOT = os.environ.get("ESPN_DIR", "data/espn")
OUT = os.path.join(ROOT, "assenze")
FINESTRA, ROTAZIONE, MIN_STORIA, MIN_MEDI, MIN_GIOCATE = 10, 8, 5, 15.0, 3
MAX_PARTITE_USCITO = 3
USCITO_ANCHE_SE_INFORTUNIO = False

TIPI = [("COACH", "scelta_tecnica"), ("REST", "riposo"), ("SUSPEND", "sospeso"), ("PERSONAL", "personale"),
        ("NOT WITH TEAM", "non_con_squadra"), ("DID NOT DRESS", "non_vestito"),
        ("ILLNESS", "malattia"), ("COVID", "malattia"), ("HEALTH & SAFETY", "malattia"), ("PROTOCOL", "malattia")]
CORPO = ("ANKLE", "KNEE", "FOOT", "HAMSTRING", "CALF", "BACK", "HIP", "SHOULDER", "THUMB", "TOE", "ACHILLES", "WRIST",
         "HAND", "FINGER", "ELBOW", "GROIN", "QUAD", "THIGH", "NECK", "RIB", "HEAD", "CONCUSSION", "INJURY", "SPRAIN",
         "STRAIN", "SORE", "CONTUSION", "FRACTURE", "SURGERY", "TENDON", "RECONDITIONING", "MANAGEMENT", "LEG", "ARM",
         "SHIN", "EYE", "NOSE", "FACE", "ABDOM", "OBLIQUE", "FLU")


def tipo_motivo(m):
    if not m:
        return "ignoto"
    u = m.upper()
    for k, v in TIPI:
        if k in u:
            return v
    if any(k in u for k in CORPO):
        return "infortunio"
    return "altro"


def stagione(d):
    y, m = int(d[:4]), int(d[5:7])
    return y if m >= 8 else y - 1


def minuti(v):
    try:
        return int(str(v).split(":")[0])
    except (ValueError, TypeError):
        return 0


def leggi_partite():
    viste, partite = set(), []
    for sub in ("box", "box_recenti"):
        for f in sorted(glob.glob(os.path.join(ROOT, sub, "*.jsonl"))):
            with open(f, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        g = json.loads(line)
                    except ValueError:
                        continue
                    if g.get("e") in viste:
                        continue
                    viste.add(g.get("e"))
                    partite.append(g)
    partite.sort(key=lambda g: (g.get("d", ""), g.get("e", "")))
    return partite


def filtra_nba(partite):
    """Tiene solo le partite fra squadre NBA (toglie amichevoli con squadre estere, All-Star, ecc.).
    Le squadre NBA sono quelle con almeno 100 partite nei dati; se i dati sono pochi non filtra."""
    cont = Counter()
    for g in partite:
        for t in g.get("T") or []:
            cont[t.get("t")] += 1
    nba = {k for k, c in cont.items() if c >= 100}
    if len(nba) < 20:
        return partite, 0
    ok = [g for g in partite if all(t.get("t") in nba for t in (g.get("T") or []))]
    return ok, len(partite) - len(ok)


def main():
    nomi = {}
    for fn in ("giocatori.json", "giocatori_recenti.json"):
        try:
            nomi.update(json.load(open(os.path.join(ROOT, fn), encoding="utf-8")))
        except (OSError, ValueError):
            pass
    partite, n_non_nba = filtra_nba(leggi_partite())
    tipi_gara = Counter(str(g.get("st")) for g in partite)
    os.makedirs(OUT, exist_ok=True)
    # passata 1: per ogni (stagione, giocatore) la lista (numero partita, squadra) in cui ha giocato davvero
    giocato = defaultdict(list)
    for n, g in enumerate(partite):
        labels = g.get("L") or []
        if "MIN" not in labels:
            continue
        im, st = labels.index("MIN"), stagione(g.get("d", "1970-01-01"))
        for t in g.get("T") or []:
            for r in t.get("r", []):
                vals = r[4:]
                if not r[2] and len(vals) > im and minuti(vals[im]) > 0:
                    giocato[(st, r[0])].append((n, t.get("t")))
    ultima_stag = max([stagione(g.get("d", "1970-01-01")) for g in partite] or [0])
    stato_stag, n_partite_sq = None, Counter()
    giocatori = {}  # pid -> dict(team, mins deque, streak, last_date, last_reason)
    righe_mese = defaultdict(list)
    righe_sq = []
    motivi, tipi_ct = Counter(), Counter()
    n_dnp = n_righe = n_senza_label = n_valutati = n_assenze = n_lunghe = n_nuove = n_uscito_tagliate = n_pre = 0
    distr = Counter()
    for n_gara, g in enumerate(partite):
        labels = g.get("L") or []
        try:
            im = labels.index("MIN")
        except ValueError:
            n_senza_label += 1
            continue
        d = g.get("d", "1970-01-01")
        st = stagione(d)
        tp = g.get("st")
        if tp in (1, "1"):  # amichevole di preseason: minuti non rappresentativi, fuori dalla storia e dalle assenze
            sq_ = [t.get("t") for t in g.get("T") or []]
            for i, sq in enumerate(sq_):
                righe_sq.append([d, g["e"], sq, sq_[1 - i] if len(sq_) == 2 else "", 1 if sq == g.get("h") else 0, 0, "", "", "", "", "", "", tp])
            n_pre += 1
            continue
        if st != stato_stag:  # nuova stagione: si riparte da zero
            stato_stag, n_partite_sq, giocatori = st, Counter(), {}
        squadre = g.get("T") or []
        abbr = [t.get("t") for t in squadre]
        for i, t in enumerate(squadre):
            sq = t.get("t")
            opp = abbr[1 - i] if len(abbr) == 2 else ""
            casa = 1 if sq == g.get("h") else 0
            gioc, dnp = {}, {}
            for r in t.get("r", []):
                pid, non_gioca, motivo = r[0], r[2], r[3]
                n_righe += 1
                vals = r[4:]
                m = minuti(vals[im]) if len(vals) > im else 0
                if non_gioca:
                    n_dnp += 1
                    motivi[motivo or "(vuoto)"] += 1
                    dnp[pid] = motivo
                    m = 0
                gioc[pid] = m
            # scambi: chi compare nel box di questa squadra ma era di un'altra cambia squadra e riparte
            for pid in gioc:
                s = giocatori.get(pid)
                if s is None:
                    giocatori[pid] = {"team": sq, "mins": deque(maxlen=FINESTRA), "streak": 0, "last_date": "", "last_reason": "", "last_idx": -9, "out": False}
                elif s["team"] != sq:
                    s.update(team=sq, mins=deque(maxlen=FINESTRA), streak=0, last_reason="", last_idx=-9, out=False)
            valutata = n_partite_sq[sq] >= MIN_STORIA
            persi = persi_nuovi = 0.0
            n_ass = n_new = 0
            if valutata:
                n_valutati += 1
                cand = []
                for pid, s_ in giocatori.items():
                    if s_["team"] == sq and not s_["out"] and len(s_["mins"]) >= MIN_GIOCATE:
                        cand.append((sum(s_["mins"]) / len(s_["mins"]), pid))
                cand.sort(reverse=True)
                for media, pid in cand[:ROTAZIONE]:
                    if media < MIN_MEDI:
                        break
                    if gioc.get(pid, 0) > 0:
                        continue
                    s_ = giocatori[pid]
                    mot = dnp.get(pid, "")
                    if mot:
                        s_["last_reason"] = mot
                    s_["streak"] += 1
                    ref = mot or s_["last_reason"]
                    tipo = tipo_motivo(ref)
                    if st < ultima_stag:  # solo stagioni concluse: si sa se rigioca
                        dopo = [tm for (k, tm) in giocato.get((st, pid), []) if k > n_gara]
                        if not dopo:
                            if tipo != "infortunio" or USCITO_ANCHE_SE_INFORTUNIO:
                                tipo = "uscito"
                        elif sq not in dopo:
                            tipo = "scambiato"
                    if tipo == "uscito" and s_["streak"] > MAX_PARTITE_USCITO:
                        s_["out"] = True
                        n_uscito_tagliate += 1
                        continue
                    nuova = 1 if s_["last_idx"] == n_partite_sq[sq] - 1 else 0
                    stato = "DNP" if pid in dnp else ("non_in_box" if pid not in gioc else "0_min")
                    n_ass += 1
                    persi += media
                    if nuova:
                        n_new += 1
                        persi_nuovi += media
                        n_nuove += 1
                    n_assenze += 1
                    n_lunghe += 1 if s_["streak"] > 10 else 0
                    tipi_ct[tipo] += 1
                    righe_mese[d[:7]].append([d, g["e"], sq, opp, casa, pid, nomi.get(pid, ""), round(media, 1), stato,
                                              mot, ref, tipo, s_["streak"], s_["last_date"], nuova])
                distr[n_ass] += 1
            if valutata:
                righe_sq.append([d, g["e"], sq, opp, casa, 1, n_ass, round(persi, 1), n_new, round(persi_nuovi, 1),
                                 n_ass - n_new, round(persi - persi_nuovi, 1), tp])
            else:
                righe_sq.append([d, g["e"], sq, opp, casa, 0, "", "", "", "", "", "", tp])
            # aggiorna la storia
            for pid, m in gioc.items():
                s = giocatori[pid]
                if m > 0:
                    s["mins"].append(m)
                    s["streak"], s["last_date"], s["last_reason"], s["last_idx"], s["out"] = 0, d, "", n_partite_sq[sq], False
            n_partite_sq[sq] += 1
    for mese, righe in righe_mese.items():
        with open(os.path.join(OUT, mese + ".csv"), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["data", "event", "squadra", "avversario", "casa", "pid", "nome", "min_medi", "stato", "motivo_box",
                        "motivo_noto", "tipo_motivo", "partite_consecutive_assente", "ultima_partita_giocata", "nuova_assenza"])
            w.writerows(righe)
    with open(os.path.join(OUT, "partite_squadra.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["data", "event", "squadra", "avversario", "casa", "valutata", "assenti_rotazione", "min_medi_persi",
                    "nuove_assenze", "minuti_persi_nuovi", "assenze_in_corso", "minuti_persi_noti", "tipo_partita"])
        w.writerows(righe_sq)
    with open(os.path.join(OUT, "riepilogo.md"), "w", encoding="utf-8") as fh:
        tot = max(1, n_valutati)
        fh.write("# Assenze dedotte dai box score ESPN (versione 3)\n\n")
        fh.write("Generato: %s UTC\n\n" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"))
        fh.write("- Partite lette: %d (senza colonna MIN, scartate: %d)\n" % (len(partite), n_senza_label))
        fh.write("- Squadra-partita valutate (>= %d partite di storia nella stagione): %d\n" % (MIN_STORIA, n_valutati))
        fh.write("- Partite escluse perche' con squadre non NBA (amichevoli estere, All-Star): %d. Partite di preseason fuori da storia e assenze: %d\n" % (n_non_nba, n_pre))
        fh.write("- Tipo di partita (campo ESPN 'st': 1 preseason, 2 stagione regolare, 3 playoff; None = non indicato): %s\n" % dict(tipi_gara))
        fh.write("- Righe giocatore lette: %d, segnate 'non gioca' da ESPN: %d\n" % (n_righe, n_dnp))
        fh.write("- Assenze di rotazione dedotte: %d, di cui oltre 10 partite consecutive: %d, di cui nuove (giocava la partita prima): %d\n" % (n_assenze, n_lunghe, n_nuove))
        fh.write("- Righe scartate perche' giocatore 'uscito' (oltre le prime %d partite di assenza): %d\n" % (MAX_PARTITE_USCITO, n_uscito_tagliate))
        fh.write("- Rotazione: primi %d per minuti medi, minimo %.0f, ultime %d partite GIOCATE, almeno %d partite con la squadra\n\n" % (ROTAZIONE, MIN_MEDI, FINESTRA, MIN_GIOCATE))
        fh.write("## Squadra-partita per numero di assenti di rotazione\n")
        for k in sorted(distr):
            fh.write("- %d assenti: %d (%.1f%%)\n" % (k, distr[k], 100.0 * distr[k] / tot))
        fh.write("\n## Tipo di motivo (assenze di rotazione; 'ignoto' = ESPN non scrive nulla)\n")
        for k, c in tipi_ct.most_common():
            fh.write("- %s: %d (%.1f%%)\n" % (k, c, 100.0 * c / max(1, n_assenze)))
        fh.write("\n## Motivi scritti da ESPN per chi non gioca (primi 25)\n")
        for mot, c in motivi.most_common(25):
            fh.write("- %s: %d\n" % (mot, c))
    print("Fatto: %d partite, %d assenze dedotte (%d oltre 10 partite, %d nuove). Vedi %s/riepilogo.md" % (len(partite), n_assenze, n_lunghe, n_nuove, OUT))


if __name__ == "__main__":
    main()
