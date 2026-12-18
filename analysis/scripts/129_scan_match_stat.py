"""Ur III change points of the 10,000-permutation scan (stretch and site x type groups) against listed events:
share within three years of an event, the chance share (scanned years that lie that close), one-sided binomial p.
Reads data/derived/turning/cp_scan_points_10kg_ur3.csv and cp_scan_years_10kg_ur3.csv (script 101); writes
cp_groupstat_10kg.txt (one sentence for the main text) and cp_groupstat_10kg.csv."""
import os, math, pandas as pd
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../data/derived/turning')
SUF = os.environ.get('SH_MATCH_SUFFIX', '')   # e.g. _bdtnsprov: the rerun with BDTNS provinces for tablets without a CDLI findspot
P = pd.read_csv(f'{T}/cp_scan_points_10kg_ur3{SUF}.csv'); Y = pd.read_csv(f'{T}/cp_scan_years_10kg_ur3{SUF}.csv')
import importlib.util, re
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '101_blind_changepoint_scan.py')).read()
EVENTS = eval(re.search(r'EVENTS = (\{.*?\})', src, re.S).group(1))
P = P[P.stretch == 'Ur III']; yrs = Y[Y.stretch == 'Ur III'].year
p0 = yrs.map(lambda y: any(abs(k - y) <= 3 for k in EVENTS)).mean()
hit = P.year.map(lambda y: any(abs(k - y) <= 3 for k in EVENTS)); n, k = len(P), int(hit.sum())
p = sum(math.comb(n, i) * p0**i * (1 - p0)**(n - i) for i in range(k, n + 1))
pd.DataFrame([dict(change_points=n, near_event=k, share=k / n, chance=p0, p_binomial=p)]).to_csv(f'{T}/cp_groupstat_10kg{SUF}.csv', index=False)
grp = P[P.group != 'all sites and types']
top = grp.loc[grp.excess.idxmax()]
txt = (f'Within single sites and types the scan finds {len(grp)} more Ur III change points, clustered in the same years; the largest single change '
       f'is in the {top.group.split()[0]} archive in {int(top.year)} BCE ({top.excess:.2f} SD beyond chance), in the first years of Šū-Suen, when the agency\'s documents were reorganised. '
       f'Across the stretch and the groups, {k / n:.0%} of the {n} Ur III change points lie within three years of a listed event, '
       f'against {p0:.0%} expected by chance, a difference that {n} change points cannot establish (binomial p = {p:.2f}).')
if p < 0.05: txt = txt.replace(f', a difference that {n} change points cannot establish (binomial p = {p:.2f})', f' (binomial p = {p:.3f})')
open(f'{T}/cp_groupstat_10kg{SUF}.txt', 'w').write(txt + '\n'); print(txt); print(grp[['group', 'year', 'excess', 'q']].to_string())
