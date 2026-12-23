# -*- coding: utf-8 -*-
"""Registro unico delle giocate (specifica 23/12/2026): stesse colonne nei due repo, il resoconto le unisce.

Questo repo (Alex-mobile) scrive data/eurolega/giocate_tutte.csv.
Il repo tennis scrive il suo giocate_tutte.csv: qui lo si legge da GitHub (repo pubblico: nessun token;
se diventasse privato basta il secret TENNIS_TOKEN con un token di sola lettura).
Solo libreria standard.
"""
import csv
import io
import os
import time
import urllib.request

COLONNE = ["data", "mercato", "evento", "selezione", "book", "quota_avviso", "quota_presa", "importo", "modalita",
           "ora_giocata_utc", "p_modello", "valore", "quota_riferimento", "esito", "profitto"]
ALIAS = {"partita": "evento", "partita_evento": "evento", "modalità": "modalita", "valore_ev": "valore", "ev": "valore",
         "quota_riferimento_finale": "quota_riferimento", "quota_chiusura": "quota_riferimento", "probabilita_modello": "p_modello",
         "probabilità_modello": "p_modello", "quota": "quota_presa"}
ORDINE = ["EL_CASA", "EL_CASA_NEUTRO", "TN_APERTURA", "TN_UNDER", "TN_LIVE", "NBA_TOT_ASS", "NBA_PROPS", "NAZ_CASA"]

TENNIS_REPO = os.environ.get("TENNIS_REPO", "lisandlouise/ALEX---tennis")
TENNIS_BRANCH = os.environ.get("TENNIS_BRANCH", "main")
# il file puo' stare in uno di questi percorsi; per fissarlo: variabile TENNIS_PATH
TENNIS_PERCORSI = [p for p in [os.environ.get("TENNIS_PATH", "").strip()] if p] or \
    ["giocate_tutte.csv", "data/giocate_tutte.csv", "data/registro/giocate_tutte.csv", "data/giocate/giocate_tutte.csv"]
TENNIS_TOKEN = os.environ.get("TENNIS_TOKEN", "").strip()


def num(s):
    try:
        return float(str(s).replace(",", "."))
    except (TypeError, ValueError):
        return None


def normalizza(d):
    out = {c: "" for c in COLONNE}
    for k, v in d.items():
        k = (k or "").strip().lower()
        k = ALIAS.get(k, k)
        if k in out:
            out[k] = (v or "").strip() if isinstance(v, str) else v
    m = out["modalita"].upper()
    out["modalita"] = {"PROVA": "FINTA", "TEST": "FINTA"}.get(m, m)
    out["mercato"] = out["mercato"].upper()
    return out


def leggi_csv_testo(testo):
    return [normalizza(r) for r in csv.DictReader(io.StringIO(testo.lstrip("\ufeff")))]


def leggi_file(path):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return leggi_csv_testo(f.read())
    except OSError:
        return []


def scrivi(path, righe):
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNE, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in sorted(righe, key=lambda r: (r["data"], r["ora_giocata_utc"], r["evento"])):
            w.writerow(r)
    os.replace(tmp, path)


def da_el(rows):
    """Giocate Eurolega (solo quelle giocate dall'utente, vere o finte) nelle colonne comuni."""
    out = []
    for r in rows.values():
        if r.get("stato") != "giocata":
            continue
        out.append(normalizza({
            "data": r["data"], "mercato": "EL_CASA_NEUTRO" if r.get("campo_neutro") == "si" else "EL_CASA", "evento": "%s – %s" % (r["casa"], r["ospite"]), "selezione": "casa",
            "book": r.get("book_preso", ""), "quota_avviso": r.get("quota_avviso", ""), "quota_presa": r.get("quota_presa", ""),
            "importo": r.get("importo", ""), "modalita": "REALE" if r["modalita"] == "REALE" else "FINTA",
            "ora_giocata_utc": r.get("ora_giocata_utc", ""), "p_modello": r.get("p_modello", ""), "valore": r.get("ev", ""),
            "quota_riferimento": r.get("quota_ultima", ""), "esito": r.get("esito", ""), "profitto": r.get("profitto", "")}))
    return out


def _scarica(percorso):
    if TENNIS_TOKEN:
        url = "https://api.github.com/repos/%s/contents/%s?ref=%s" % (TENNIS_REPO, percorso, TENNIS_BRANCH)
        hdr = {"Authorization": "Bearer " + TENNIS_TOKEN, "Accept": "application/vnd.github.raw", "User-Agent": "alex-bot"}
    else:
        url = "https://raw.githubusercontent.com/%s/%s/%s" % (TENNIS_REPO, TENNIS_BRANCH, percorso)
        hdr = {"User-Agent": "alex-bot"}
    with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=25) as r:
        return r.read().decode("utf-8")


def tennis(cache_path, st, forza=False, max_eta=1800):
    """(righe, nota). Scarica il file tennis al massimo ogni 30 minuti, altrimenti usa la copia salvata."""
    adesso = time.time()
    if not forza and adesso - st.get("tennis_t", 0) < max_eta:
        return leggi_file(cache_path), ""
    ultimo_errore = ""
    prima = [st["tennis_percorso"]] if st.get("tennis_percorso") else []
    for p in prima + [x for x in TENNIS_PERCORSI if x not in prima]:
        try:
            testo = _scarica(p)
        except Exception as e:                       # 404, rete, token: si prova il percorso successivo
            ultimo_errore = "%s: %s" % (p, e)
            continue
        righe = leggi_csv_testo(testo)
        try:
            with open(cache_path, "w", encoding="utf-8", newline="") as f:
                f.write(testo)
        except OSError:
            pass
        st["tennis_t"], st["tennis_percorso"] = adesso, p
        return righe, ""
    st["tennis_t"] = adesso - max_eta + 600          # riprova fra 10 minuti
    righe = leggi_file(cache_path)
    return righe, "⚠️ tennis non raggiungibile (%s)%s" % (ultimo_errore[:90], "; uso la copia salvata" if righe else "; tennis escluso")


def chiusa(r):
    return r["esito"] in ("vinta", "persa", "annullata", "rimborsata")


def per_mercato(righe, modalita):
    """mercato -> dict con n (chiuse), aperte, importo, profitto, rend, quota media, CLV medio."""
    res = {}
    for r in righe:
        if r["modalita"] != modalita:
            continue
        m = res.setdefault(r["mercato"], {"n": 0, "aperte": 0, "importo": 0.0, "profitto": 0.0, "qp": [], "clv": []})
        if not chiusa(r):
            m["aperte"] += 1
            continue
        m["n"] += 1
        imp = num(r["importo"]) or 0
        if r["esito"] not in ("annullata", "rimborsata"):
            m["importo"] += imp
        m["profitto"] += num(r["profitto"]) or 0
        q, ref = num(r["quota_presa"]), num(r["quota_riferimento"])
        if q:
            m["qp"].append(q)
            if ref:
                m["clv"].append(q / ref - 1)
    for m in res.values():
        m["rend"] = m["profitto"] / m["importo"] if m["importo"] else None
        m["quota_media"] = sum(m["qp"]) / len(m["qp"]) if m["qp"] else None
        m["clv_medio"] = sum(m["clv"]) / len(m["clv"]) if m["clv"] else None
    return res


def ordina(mercati):
    return sorted(mercati, key=lambda m: (ORDINE.index(m) if m in ORDINE else 99, m))


def profitti_reali(righe):
    """[(chiave di ordine, profitto)] delle giocate vere chiuse di tutti i mercati."""
    return [(r["data"] + r["ora_giocata_utc"], num(r["profitto"]) or 0) for r in righe if r["modalita"] == "REALE" and chiusa(r)]


def esposizione_aperta(righe):
    return sum(num(r["importo"]) or 0 for r in righe if r["modalita"] == "REALE" and not chiusa(r))
