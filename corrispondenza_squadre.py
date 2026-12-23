#!/usr/bin/env python3
"""Tabella di corrispondenza dei nomi delle squadre: Diretta.it (Eurolega e campionati nazionali) <-> API ufficiale Eurolega.

Metodo (nessun confronto di nomi dove si puo' evitare):
  1. Eurolega Diretta.it <-> API: la stessa partita si riconosce da stagione + punteggio finale + data (+-1 giorno).
     Ogni partita riconosciuta 'vota' per la coppia (squadra Diretta.it di casa -> codice API di casa) e (ospite -> ospite).
     Il codice con piu' voti vince; si riporta la quota di voti (fiducia).
  2. Eurolega Diretta.it <-> campionati: Diretta.it usa lo stesso identificativo di squadra in tutte le competizioni, quindi si cerca
     lo stesso identificativo in data/campionati/partite.csv. Solo se l'identificativo manca si prova il nome (uguale, poi simile): in quel caso
     la riga e' marcata 'da_controllare'.

Entrate: data/diretta_eurolega/AAAA-AA.json, data/eurolega_api/box/*.jsonl, data/campionati/partite.csv
Uscite : data/eurolega_api/corrispondenza_squadre.csv e corrispondenza_squadre.md
"""
import csv, datetime, difflib, glob, json, os, re, unicodedata
from collections import Counter, defaultdict

DIR_D = "data/diretta_eurolega"
DIR_A = os.environ.get("EL_API_DIR", "data/eurolega_api")
CAMP = "data/campionati/partite.csv"


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def data_utc(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).date()


def main():
    api = defaultdict(list)  # (anno, hs, as) -> [(data, codice casa, codice ospite, nome casa, nome ospite)]
    nomi_api = defaultdict(Counter)
    for f in sorted(glob.glob(os.path.join(DIR_A, "box", "*.jsonl"))):
        anno = int(os.path.basename(f)[:4])
        for line in open(f, encoding="utf-8"):
            if not line.strip():
                continue
            g = json.loads(line)
            pts = [sum(int(r[5] or 0) for r in t["r"]) for t in g["T"]]
            hs = g.get("hs") if isinstance(g.get("hs"), int) else pts[0]
            as_ = g.get("as") if isinstance(g.get("as"), int) else pts[1]
            try:
                d = datetime.date.fromisoformat(g["d"])
            except ValueError:
                continue
            api[(anno, hs, as_)].append((d, g["T"][0]["t"], g["T"][1]["t"], g.get("hn", ""), g.get("an", "")))
            nomi_api[g["T"][0]["t"]][g.get("hn", "")] += 1
            nomi_api[g["T"][1]["t"]][g.get("an", "")] += 1
    voti = defaultdict(Counter)     # chiave squadra Diretta -> Counter codici API
    nomi_d = defaultdict(Counter)
    stagioni = defaultdict(set)
    n_part = n_match = n_ambigue = 0
    for f in sorted(glob.glob(os.path.join(DIR_D, "????-??.json"))):
        lab = os.path.basename(f)[:7]
        anno = int(lab[:4])
        arc = json.load(open(f, encoding="utf-8"))
        for g in arc.get("games", {}).values():
            if g.get("st") != 3 or g.get("hs") is None or g.get("as") is None or not g.get("ts"):
                continue
            n_part += 1
            kh = g.get("hid") or "nome:" + (g.get("hn") or "")
            ka = g.get("aid") or "nome:" + (g.get("an") or "")
            nomi_d[kh][g.get("hn")] += 1
            nomi_d[ka][g.get("an")] += 1
            stagioni[kh].add(lab); stagioni[ka].add(lab)
            d = data_utc(g["ts"])
            tutte = api.get((anno, g["hs"], g["as"]), [])
            cands = [c for c in tutte if c[0] == d] or [c for c in tutte if abs((c[0] - d).days) <= 1]
            if len(cands) == 1:
                n_match += 1
                voti[kh][cands[0][1]] += 1
                voti[ka][cands[0][2]] += 1
            elif len(cands) > 1:
                n_ambigue += 1
    # campionati: id squadra -> campionati e nomi
    camp_id = defaultdict(lambda: defaultdict(Counter))
    camp_nome = defaultdict(lambda: defaultdict(Counter))
    if os.path.exists(CAMP):
        for r in csv.DictReader(open(CAMP, encoding="utf-8")):
            for sid, nome in ((r["id_squadra_casa"], r["casa"]), (r["id_squadra_ospite"], r["ospite"])):
                if sid:
                    camp_id[sid][r["campionato"]][nome] += 1
                camp_nome[norm(nome)][r["campionato"]][nome] += 1
    tutti_nomi = sorted(camp_nome)
    righe, dubbi = [], 0
    for k in sorted(nomi_d, key=lambda x: nomi_d[x].most_common(1)[0][0] or ""):
        nome_d = nomi_d[k].most_common(1)[0][0]
        v = voti.get(k)
        codice, fid, tot = "", 0.0, 0
        if v:
            codice, c = v.most_common(1)[0]
            tot = sum(v.values())
            fid = c / tot
        nome_api = nomi_api[codice].most_common(1)[0][0] if codice in nomi_api else ""
        leghe = {}
        metodo = ""
        if not k.startswith("nome:") and k in camp_id:
            leghe = camp_id[k]
            metodo = "id"
        else:
            n = norm(nome_d)
            if n in camp_nome:
                leghe, metodo = camp_nome[n], "nome"
            else:
                m = difflib.get_close_matches(n, tutti_nomi, n=1, cutoff=0.86)
                if m:
                    leghe, metodo = camp_nome[m[0]], "nome_simile"
        da_ctrl = (not codice) or fid < 0.9 or tot < 5 or metodo in ("nome", "nome_simile") or not leghe
        dubbi += 1 if da_ctrl else 0
        righe.append([k, nome_d, "; ".join(sorted(nomi_d[k])), codice, nome_api, tot, round(fid, 2), len(stagioni[k]),
                      "; ".join(sorted(leghe)), "; ".join(sorted({n for c in leghe.values() for n in c})), metodo, 1 if da_ctrl else 0])
    os.makedirs(DIR_A, exist_ok=True)
    with open(os.path.join(DIR_A, "corrispondenza_squadre.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id_diretta", "nome_diretta_eurolega", "nomi_diretta_visti", "codice_api", "nome_api", "partite_riconosciute",
                    "fiducia_codice", "stagioni_eurolega", "campionati_trovati", "nomi_nei_campionati", "metodo_campionato", "da_controllare"])
        w.writerows(righe)
    with open(os.path.join(DIR_A, "corrispondenza_squadre.md"), "w", encoding="utf-8") as fh:
        fh.write("# Corrispondenza squadre Diretta.it <-> API Eurolega\n\n")
        fh.write("- Partite Eurolega finite su Diretta.it: %d; riconosciute nell'API (stagione + punteggio + data +-1 giorno): %d; ambigue (piu' candidati, non usate): %d\n" % (n_part, n_match, n_ambigue))
        fh.write("- Squadre: %d, da controllare a mano: %d (codice API assente o con fiducia < 90%%, meno di 5 partite, campionato trovato solo per nome, o campionato non trovato)\n\n" % (len(righe), dubbi))
        fh.write("| squadra Diretta.it | codice API | fiducia | campionati | metodo | controllare |\n|---|---|---|---|---|---|\n")
        for r in righe:
            fh.write("| %s | %s (%s) | %s | %s | %s | %s |\n" % (r[1], r[3], r[4], r[6], r[8] or "-", r[10] or "-", "SI" if r[11] else ""))
    print("Fatto: %d squadre, %d partite riconosciute su %d, %d da controllare." % (len(righe), n_match, n_part, dubbi))


if __name__ == "__main__":
    main()
