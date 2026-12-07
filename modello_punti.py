"""Modello NBA per i props a gradini: probabilità per ogni gradino intero (punti 5+ ... 45+, rimbalzi e assist 1+ ... 20+).

Uso:
  python modello_punti.py allena  --box box_giocatori.csv --squadre partite_squadra.csv --mercato mercato_storico.csv --out modello.pkl [--stat punti|rimbalzi|assist]
  python modello_punti.py prevedi --box box_giocatori.csv --modello modello.pkl --oggi partite_oggi.csv --fuori fuori_oggi.csv --out lista_props.csv

File di ingresso:
  box_giocatori.csv   come nel pacchetto ESPN (data, event, squadra, avversario, casa, pid, nome, titolare, non_gioca, minuti, punti,
                      tiri_tentati, tiri_liberi_tentati, triple_tentate, tipo_partita, ...)
  partite_squadra.csv come nel pacchetto ESPN (data, squadra, minuti_persi_nuovi, minuti_persi_noti)
  mercato_storico.csv data (data USA), squadra (sigla ESPN), totale (linea Over/Under di chiusura), handicap (linea dal punto di vista
                      della squadra: negativo se favorita). Facoltativo: senza, il modello si allena senza queste due colonne.
  partite_oggi.csv    una riga per squadra in campo oggi: data, squadra, avversario, casa (1/0), totale, handicap,
                      minuti_persi_nuovi, minuti_persi_noti (calcolati dal report infortuni come nel pacchetto assenze).
  fuori_oggi.csv      pid dei giocatori dati OUT oggi (una colonna 'pid'); vengono esclusi dalla lista.
Uscita:
  lista_props.csv     giocatore, squadra, avversario, statistica, valore atteso ('attesi'), probabilità p_<gradino> per ogni
                      gradino; quota giusta (quota_giusta_<gradino>) solo per i gradini 'classici' 10/15/20/25/30/35.
La statistica è scritta nel modello (default 'punti' per i modelli vecchi): prevedi la legge da lì.
"""
import argparse, pickle
import numpy as np, pandas as pd
from scipy.stats import nbinom
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.isotonic import IsotonicRegression

SOGLIE = [10, 15, 20, 25, 30, 35]
SOGLIE_STAT = {'punti': list(range(5, 46)), 'rimbalzi': list(range(1, 21)), 'assist': list(range(1, 21))}  # ogni gradino intero
F_STAT = ['stat_ewm', 'stat_l10', 'spm', 'opp_rel_stat']   # in più per rimbalzi e assist
F_BASE = ['minuti_ewm', 'min_l10', 'ppm', 'fga_pm', 'punti_ewm', 'pts_l10', 'start_last', 'rest', 'casa',
          'minuti_persi_nuovi', 'minuti_persi_noti', 'opp_rel']
F_MERCATO = ['totale', 'handicap']


def stagione(d):
    return np.where(d.dt.month >= 8, d.dt.year, d.dt.year - 1)


def carica_box(path):
    b = pd.read_csv(path)
    b = b[b.tipo_partita == 2].copy()
    b['data'] = pd.to_datetime(b.data)
    b['season'] = stagione(b.data)
    b['played'] = (b.non_gioca == 0) & (b.minuti.fillna(0) > 0)
    return b.sort_values(['pid', 'data'])


def difesa_avversari(b, col='punti', nome='opp_rel'):
    """`col` concessi da ogni squadra (media esponenziale delle partite PRECEDENTI), relativi alla media di lega."""
    tp = (b[b.played].groupby(['data', 'squadra', 'avversario', 'season'])[col].sum()
          .reset_index().sort_values('data'))
    tp['opp_allowed'] = tp.groupby(['avversario', 'season'])[col].transform(
        lambda s: s.shift().ewm(halflife=10, min_periods=5).mean())
    lega = tp.groupby('season')[col].mean()
    tp[nome] = tp.opp_allowed / tp.season.map(lega)
    ultimo = (tp.sort_values('data').groupby(['avversario', 'season'])[col]
              .apply(lambda s: s.ewm(halflife=10, min_periods=5).mean().iloc[-1]).reset_index(name='allowed_now'))
    ultimo[nome + '_now'] = ultimo.allowed_now / ultimo.season.map(lega)
    return tp[['data', 'avversario', nome]], ultimo[['avversario', 'season', nome + '_now']]


def caratteristiche_storiche(p, stat='punti'):
    """Per ogni partita giocata, caratteristiche calcolate SOLO sulle partite precedenti della stessa stagione."""
    g = p.groupby(['pid', 'season'])
    for c in ['minuti', 'punti', 'tiri_tentati', 'tiri_liberi_tentati']:
        p[f'{c}_ewm'] = g[c].transform(lambda s: s.shift().ewm(halflife=5, min_periods=3).mean())
    p['min_l10'] = g.minuti.transform(lambda s: s.shift().rolling(10, min_periods=5).mean())
    p['pts_l10'] = g.punti.transform(lambda s: s.shift().rolling(10, min_periods=5).mean())
    p['ppm'] = p.punti_ewm / p.minuti_ewm
    p['fga_pm'] = (p.tiri_tentati_ewm + 0.44 * p.tiri_liberi_tentati_ewm) / p.minuti_ewm
    p['start_last'] = g.titolare.shift()
    p['n_prev'] = g.cumcount()
    p['rest'] = (p.data - g.data.shift()).dt.days.clip(upper=7)
    if stat != 'punti':
        p['stat_ewm'] = g[stat].transform(lambda s: s.shift().ewm(halflife=5, min_periods=3).mean())
        p['stat_l10'] = g[stat].transform(lambda s: s.shift().rolling(10, min_periods=5).mean())
        p['spm'] = p.stat_ewm / p.minuti_ewm
    return p


def caratteristiche_ora(p, stat='punti'):
    """Stato attuale di ogni giocatore (dopo l'ultima partita giocata), per prevedere la prossima."""
    g = p.groupby(['pid', 'season'])
    def last_ewm(s):
        return s.ewm(halflife=5, min_periods=3).mean().iloc[-1]
    a = g.agg(nome=('nome', 'last'), squadra=('squadra', 'last'), ultima=('data', 'last'),
              n_prev=('punti', 'size'), start_last=('titolare', 'last')).reset_index()
    for c in ['minuti', 'punti', 'tiri_tentati', 'tiri_liberi_tentati']:
        a[f'{c}_ewm'] = g[c].apply(last_ewm).values
    a['min_l10'] = g.minuti.apply(lambda s: s.tail(10).mean() if len(s) >= 5 else np.nan).values
    a['pts_l10'] = g.punti.apply(lambda s: s.tail(10).mean() if len(s) >= 5 else np.nan).values
    a['ppm'] = a.punti_ewm / a.minuti_ewm
    a['fga_pm'] = (a.tiri_tentati_ewm + 0.44 * a.tiri_liberi_tentati_ewm) / a.minuti_ewm
    if stat != 'punti':
        a['stat_ewm'] = g[stat].apply(last_ewm).values
        a['stat_l10'] = g[stat].apply(lambda s: s.tail(10).mean() if len(s) >= 5 else np.nan).values
        a['spm'] = a.stat_ewm / a.minuti_ewm
    return a


def prob_soglia(th, mu, c, k):
    var = np.maximum(np.exp(c) * mu ** k, mu * 1.01)
    n_ = mu ** 2 / (var - mu)
    return nbinom.sf(th - 1, n_, n_ / (n_ + mu))


def allena(a):
    stat = a.stat
    soglie = SOGLIE_STAT[stat]
    b = carica_box(a.box)
    p = caratteristiche_storiche(b[b.played].copy(), stat)
    ps = pd.read_csv(a.squadre, usecols=['data', 'squadra', 'minuti_persi_nuovi', 'minuti_persi_noti'])
    ps['data'] = pd.to_datetime(ps.data)
    p = p.merge(ps, on=['data', 'squadra'], how='left')
    p[['minuti_persi_nuovi', 'minuti_persi_noti']] = p[['minuti_persi_nuovi', 'minuti_persi_noti']].fillna(0)
    opp, _ = difesa_avversari(b)
    p = p.merge(opp, on=['data', 'avversario'], how='left')
    F = list(F_BASE)
    if stat != 'punti':
        opp_s, _ = difesa_avversari(b, stat, 'opp_rel_stat')
        p = p.merge(opp_s, on=['data', 'avversario'], how='left')
        F += F_STAT
    if a.mercato:
        mk = pd.read_csv(a.mercato)
        mk['data'] = pd.to_datetime(mk.data)
        p = p.merge(mk[['data', 'squadra', 'totale', 'handicap']], on=['data', 'squadra'], how='left')
        F += F_MERCATO
    p = p[(p.minuti_ewm >= 15) & p.ppm.notna() & (p.n_prev >= 5)].copy()
    ultima = p.season.max()
    # stagioni concluse: le ultime due per la calibrazione, le altre per l'allenamento
    concluse = sorted(s for s in p.season.unique() if s < ultima)
    cal = p.season == concluse[-1]
    tr = p.season.isin(concluse[:-1])
    m = HistGradientBoostingRegressor(loss='poisson', max_iter=400, learning_rate=0.05, max_leaf_nodes=31,
                                      min_samples_leaf=100, random_state=0)
    m.fit(p.loc[tr, F].astype(float), p[stat][tr])
    p['mu'] = m.predict(p[F].astype(float))
    r = p[tr | cal].copy()
    r['b'] = pd.qcut(r.mu, 20)
    v = r.groupby('b', observed=True).apply(lambda x: pd.Series({'mu': x.mu.mean(), 'var': ((x[stat] - x.mu) ** 2).mean()}))
    k, c = np.polyfit(np.log(v.mu), np.log(v['var']), 1)
    iso = {}
    for th in soglie:
        iso[th] = IsotonicRegression(out_of_bounds='clip', y_min=1e-4, y_max=1 - 1e-4).fit(
            prob_soglia(th, p.mu[cal].values, c, k), (p[stat][cal] >= th).astype(int))
    # rialleno su tutte le stagioni concluse per l'uso quotidiano
    tutto = p.season.isin(concluse)
    m.fit(p.loc[tutto, F].astype(float), p[stat][tutto])
    pickle.dump({'modello': m, 'F': F, 'c': c, 'k': k, 'iso': iso, 'stat': stat, 'soglie': soglie}, open(a.out, 'wb'))
    print(f'{stat}: allenato su {tutto.sum()} partite-giocatore, stagioni {concluse}; varianza = {np.exp(c):.2f} * mu^{k:.2f}')


def prevedi(a):
    M = pickle.load(open(a.modello, 'rb'))
    stat = M.get('stat', 'punti')
    soglie = M.get('soglie', SOGLIE)
    b = carica_box(a.box)
    stag = b.season.max()
    p = b[b.played & (b.season == stag)].copy()
    ora = caratteristiche_ora(p, stat)
    oggi = pd.read_csv(a.oggi)
    oggi['data'] = pd.to_datetime(oggi.data)
    _, opp_now = difesa_avversari(b)
    oggi = oggi.merge(opp_now[opp_now.season == stag][['avversario', 'opp_rel_now']], on='avversario', how='left')
    oggi = oggi.rename(columns={'opp_rel_now': 'opp_rel'})
    if stat != 'punti':
        _, opp_s = difesa_avversari(b, stat, 'opp_rel_stat')
        oggi = oggi.merge(opp_s[opp_s.season == stag][['avversario', 'opp_rel_stat_now']], on='avversario', how='left')
        oggi = oggi.rename(columns={'opp_rel_stat_now': 'opp_rel_stat'})
    x = ora.merge(oggi, on='squadra', how='inner')
    x['rest'] = (x.data - x.ultima).dt.days.clip(upper=7)
    if a.fuori:
        fuori = set(pd.read_csv(a.fuori).pid)
        x = x[~x.pid.isin(fuori)]
    x = x[(x.minuti_ewm >= 15) & x.ppm.notna() & (x.n_prev >= 5)].copy()
    for col in M['F']:
        if col not in x:
            x[col] = np.nan
    x['attesi'] = M['modello'].predict(x[M['F']].astype(float))
    x['stat'] = stat
    for th in soglie:
        q = M['iso'][th].predict(prob_soglia(th, x.attesi.values, M['c'], M['k']))
        x[f'p_{th}'] = q.round(3)
        if th in SOGLIE:
            x[f'quota_giusta_{th}'] = (1 / q).round(2)
    cols = ['nome', 'pid', 'squadra', 'avversario', 'casa', 'stat', 'attesi', 'minuti_persi_nuovi'] + \
           [f'p_{th}' for th in soglie] + [f'quota_giusta_{th}' for th in soglie if th in SOGLIE]
    x[cols].sort_values('attesi', ascending=False).round({'attesi': 1}).to_csv(a.out, index=False)
    print(f'{stat}: {len(x)} giocatori scritti in {a.out}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('azione', choices=['allena', 'prevedi'])
    ap.add_argument('--box'); ap.add_argument('--squadre'); ap.add_argument('--mercato')
    ap.add_argument('--modello'); ap.add_argument('--oggi'); ap.add_argument('--fuori')
    ap.add_argument('--out', required=True)
    ap.add_argument('--stat', default='punti', choices=list(SOGLIE_STAT))
    a = ap.parse_args()
    allena(a) if a.azione == 'allena' else prevedi(a)
