"""Build the Word files of the guide-based rebuild (17 Dec 2026): version A main, version B main, and one shared SI.
Main = <A|B>_main.md + methods.md + references; Table 1 is filled from paper/figures_guides/Table1_events.csv (script 120).
SI = new header and contents list + the 10 Nov SI sections, reordered to follow the main text, with new short titles,
renumbered sections, tables and figures, a PeriodO section (S2) and the 10 Nov main-text map and proportions text (S11, S12).
Every table is read from data/derived (scripts 86, 99b, 100, 101, 105, 110); nothing is recomputed here.
Env: SH_OUT (output folder)."""
import os, re, subprocess, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); ART = os.path.abspath(f'{H}/..'); P = os.path.abspath(f'{ART}/..')
REPO = os.path.abspath(f'{P}/..'); DER = f'{REPO}/data/derived'; T = f'{DER}/turning'; C = f'{DER}/centralization'
OLD = f'{ART}/draft_10nov'; FIGDIR = f'{P}/figures_guides'; FIGS = '/mnt/project-files/ShapingHistory/figures'
FIG10 = '/mnt/project-files/ShapingHistory/figures/draft_10nov'
OUT = os.environ.get('SH_OUT', '/mnt/project-files/ShapingHistory/paper/draft_guides_17dec'); os.makedirs(OUT, exist_ok=True)
BIB = [f'{P}/Library300326.bib', f'{P}/deeplomatics.bib', f'{P}/sections/05_new_refs.bib', f'{ART}/article_refs.bib',
       f'{P}/centralization/codebook_theory.bib', f'{P}/centralization/lit_centralization.bib', f'{P}/centralization/lit_extra.bib',
       f'{OLD}/article_refs_10nov.bib', f'{H}/refs_guides.bib']
BIB = [b for b in BIB if os.path.exists(b)]

def paths(s):
    s = s.replace('FIGDIR/', FIGDIR + '/').replace('FIG10/', FIG10 + '/').replace('FIGS/', FIGS + '/')
    s = s.replace('REPRO/figs_paper/', FIG10 + '/')
    return s.replace('../../figures/', FIGS + '/')

def md(df, cap, fmt=None):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype.kind == 'f': df[c] = df[c].map(lambda v: '' if pd.isna(v) else (f'{v:.3f}' if abs(v) < 10 else f'{v:.0f}'))
    head = '| ' + ' | '.join(map(str, df.columns)) + ' |\n|' + '---|' * len(df.columns) + '\n'
    rows = ''.join('| ' + ' | '.join(str(x) for x in r) + ' |\n' for r in df.itertuples(index=False))
    return f'{head}{rows}\n: {cap}\n\n'

# ---------- Table 1 ----------
def table1():
    t = pd.read_csv(f'{FIGDIR}/Table1_events.csv').sort_values('year', ascending=False)
    def cell(e, q, mq):
        s = f'{e:.2f} ({q:.3f})' if q >= 0.001 else f'{e:.2f} (<0.001)'
        return s + (' m' if pd.notna(mq) and mq < 0.05 else '')
    out = pd.DataFrame({
        'Event': t.event, 'Type': t.type, 'n before / after': t.n_before.astype(str) + ' / ' + t.n_after.astype(str),
        'VAE excess (q)': [cell(*r) for r in zip(t.vae_excess, t.vae_q, t.vae_museum_q)],
        'DINOv2 excess (q)': [cell(*r) for r in zip(t.dino_excess, t.dino_q, t.dino_museum_q)],
        'Power, VAE / DINOv2': [f'{a:.0%} / {b:.0%}' for a, b in zip(t['vae_power_at_Puzris-Dagan'], t['dino_power_at_Puzris-Dagan'])]})
    cap = ('**Table 1. Ten political turning points and one test.** Events fixed before the test, in date order, typed by what '
           'they did to the institution that wrote the tablets. n, dated archival tablets in the 20 years before and from the '
           'event (VAE run) at the same sites and document types. Excess, change in form beyond its median under the null, in '
           'robust SD units; q, Benjamini-Hochberg across the ten events; m, significant (q < 0.05) when the '
           'comparison is also stratified by holding museum. Power, the chance that the test detects a change of the size observed at the foundation of '
           'Puzriš-Dagan. Bold rows change under every test. Script 100 (test) and 105 (power); *SI Appendix*, S7.')
    s = md(out, cap)
    for ev in ['Urukagina', 'Puzriš-Dagan']:
        s = re.sub(rf'^\| ({ev}[^|]*)\|', lambda m: f'| **{m.group(1).strip()}** |', s, flags=re.M)
    return s

# ---------- SI tables ----------
def si_tables():
    t = {}
    D = pd.read_csv(f'{DER}/dating/tablet_dates_consolidated_public.csv.gz'); g = D[D.bce.notna()]
    s = g.groupby('date_source').agg(tablets=('id', 'size'), to_the_year=('year_known', lambda v: int(v.astype(bool).sum()))).sort_values('tablets', ascending=False).reset_index()
    t['si_dates_sources'] = md(s, '**Table S7.1. Source of the final date of each tablet dated in years BCE.**')
    for suf, lab in [('', 'VAE'), ('_dinov2', 'DINOv2')]:
        E = pd.read_csv(f'{T}/tp_protocol_events{suf}.csv')
        e = E[['event', 'type', 'control', 'n_before', 'n_after', 'strata', 'vae_shift', 'vae_shift_null_median', 'vae_shift_excess', 'p_vae_shift', 'q_vae_shift', 'vae_disp', 'q_vae_disp']].rename(columns={
            'vae_shift': 'change', 'vae_shift_null_median': 'null median', 'vae_shift_excess': 'excess', 'p_vae_shift': 'p', 'q_vae_shift': 'q', 'vae_disp': 'log dispersion ratio', 'q_vae_disp': 'q (dispersion)'})
        t.setdefault('si_tp_events', ''); t['si_tp_events'] += md(e, f'**Table S8.1{"a" if suf == "" else "b"}. Turning-point test, {lab} features.** Change in form (length of the twelve stratum-weighted median shifts, robust SD units), its null median, excess, permutation p and Benjamini-Hochberg q; dispersion after against before.')
        F = pd.read_csv(f'{T}/tp_protocol_features{suf}.csv')
        f = F[F.feature.isin(['loghw', 'corner_fill', 'rect', 'taper', 'thick_side', 'thick_end']) & F.control.str.startswith('site x type,') & F['shift'].notna()]
        f = f[['event', 'feature', 'n_measured', 'shift', 'p_shift', 'q_shift', 'log_disp', 'q_disp']]
        t.setdefault('si_tp_features', ''); t['si_tp_features'] += md(f, f'**Table S8.2{"a" if suf == "" else "b"}. Simple measures at each event ({lab} run; strata of site and type).** Median shift in robust SD units and dispersion ratio. loghw, log height to width; corner_fill, rect (rectangularity), taper, thick_side and thick_end as defined in S4.')
        pw = pd.read_csv(f'{T}/tp_power{suf}.csv')[['event', 'n_before', 'n_after', 'strata', 'null_95', 'observed', 'mds_sulgi39_direction', 'mds_random_direction', 'power_at_Sulgi39_excess', 'power_at_Ibbi-Suen3_excess']]
        t.setdefault('si_tp_power', ''); t['si_tp_power'] += md(pw, f'**Table S8.3{"a" if suf == "" else "b"}. Power of each test ({lab}).** 95th percentile of the null, observed change, smallest change detectable with 80% power (in the direction of the Puzriš-Dagan change, and averaged over random directions), and power at the excess observed at Šulgi 39 and at Ibbi-Suen 3.')
        t.setdefault('si_tp_pooled', ''); t['si_tp_pooled'] += md(pd.read_csv(f'{T}/tp_power_pooled{suf}.csv'), f'**Table S8.4{"a" if suf == "" else "b"}. Pooled tests by type of event ({lab}).**')
    import glob
    sp = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{T}/cp_scan_points_10kg_*.csv'))] or [pd.read_csv(f'{T}/cp_scan_points.csv')])[['stretch', 'group', 'year', 'n_before', 'n_after', 'strata', 'excess', 'q', 'near_event']].fillna('')
    t['si_scan_points'] = md(sp, '**Table S9.1.** Change points of the blind scan (10,000 permutations a year), for all sites and types together and within site and type groups of at least 200 dated tablets.')
    k = pd.read_csv(f'{T}/tp_kassite_events.csv')[['event', 'control', 'n_before', 'n_after', 'vae_shift', 'vae_shift_null_median', 'vae_shift_excess', 'p_vae_shift', 'q_vae_shift', 'vae_disp', 'q_vae_disp', 'note']].rename(columns={'vae_shift': 'change', 'vae_shift_null_median': 'null median', 'vae_shift_excess': 'excess', 'p_vae_shift': 'p', 'q_vae_shift': 'q', 'vae_disp': 'log dispersion ratio', 'q_vae_disp': 'q (dispersion)'}).fillna('')
    t['si_kassite'] = md(k, '**Table S8.5. Kassite successions at Nippur (VAE features; archival tablets of Nippur; 2,000 permutations).** Columns as in Table S8.1a; q across the eight events. Dates from Brinkman 1976 and Sassmannshausen 2001 (S6). Script 124.')
    d6 = pd.read_csv(f'{T}/scan_1756_dossiers.csv')[['subset', 'strata_by', 'dropped', 'n_before', 'n_after', 'strata', 'shift', 'excess', 'p']]
    t['si_scan_1756'] = md(d6, '**Table S9.2. The change point of 1756 BCE under every specification (10,000 permutations).** dropped, tablets removed: the harvest reports of Hammurabi 32 (TEBA 1 to 11 and parallels), the harvest registers and yield tables of Hammurabi 35 to 36, and all tablets labelled as the Šamaš-ḫazir archive. Script 125.')
    pt = pd.read_csv(f'{C}/stats_period_table.csv').rename(columns={'Unnamed: 0': 'period'})
    t['si_period_table'] = md(pt, '**Table S10.1. Uniformity of archival tablets and polity indices by period.** MAD, median absolute deviation of log height to width (pooled, and within museum); VAEd, median distance from the period median in the twelve VAE features.')
    t['si_spearman'] = md(pd.read_csv(f'{C}/stats_spearman.csv'), '**Table S10.2.** Spearman correlation of uniformity with each index** (fourteen periods), permutation p (50,000), and the median and 2.5 to 97.5% range across 2,000 redraws of the score table.')
    t['si_wild'] = md(pd.read_csv(f'{C}/stats_wild_cluster.csv'), '**Table S10.3.** Tablet-level regressions of deviation from the period median (dev_period) and from the period-by-museum median (dev_pm) on each index, museum fixed effects; p from the wild cluster restricted bootstrap (14 clusters).')
    t['si_arch_across'] = md(pd.read_csv(f'{T}/archive_across.csv'), '**Table S11.1.** Predicting the archive of a tablet from its shape (leave-one-out nearest median) against permuted labels.')
    t['si_arch_mantel'] = md(pd.read_csv(f'{T}/archive_mantel.csv'), '**Table S11.2.** Mantel tests: distances between archive medians against distances in metadata (Spearman, 2,000 permutations).')
    w = pd.read_csv(f'{T}/archive_within.csv')
    t['si_arch_within'] = md(w[['period', 'archive', 'n', 'k', 'silhouette', 'variable', 'levels', 'nmi', 'nmi_null', 'q']], '**Table S11.3.** Within archives: normalised mutual information between shape groups (k-means) and each field, its permutation mean, and Benjamini-Hochberg q.')
    pe = pd.read_csv(f'{DER}/periodo/si_table_periodo.csv')
    t['si_periodo'] = md(pe, '**Table P.1.** Corpus periods linked to PeriodO. Match types (SKOS): = exact, ~ close, > broader, < narrower (the listed parts together cover the period), & overlapping. PeriodO identifiers in brackets. Script 110, PeriodO dataset version 307 (22 Oct 2026).')
    return t

# ---------- SI assembly ----------
old = open(f'{ART}/supplementary_information.md').read()
body = old[old.index('# S1.'):old.index('# S7.')]
def part(start, end=None):
    i = body.index(start); j = body.index(end, i) if end else len(body); return body[i:j]
o = {k: part(a, b) for k, a, b in [
    ('S1', '# S1.', '# S2.'), ('S2', '# S2.', '# S3.'), ('S3', '# S3.', '# S4.'), ('S4.1', '## S4.1', '## S4.2'),
    ('S4.2', '## S4.2', '## S4.3'), ('S4.3', '## S4.3', '# S5.'), ('S5', '# S5.', '# S6.'), ('S6.123', '## S6.1', '## S6.4'),
    ('S6.4', '## S6.4', None)]}
new = open(f'{OLD}/si_new_sections.md').read()
def npart(start, end=None):
    i = new.index(start); j = new.index(end, i) if end else len(new); return new[i:j]
n = {'S7': npart('# S7.', '# S8.'), 'S8': npart('# S8.', '# S9.'), 'S9': npart('# S9.', '# S10.'), 'S10': npart('# S10.', '# S11.'),
     'S11': npart('# S11.', '# S12.'), 'S12': npart('# S12.', '# S13.'), 'S13': npart('# S13.')}
r10 = open(f'{OLD}/03_results_long.md').read()
geo = r10[r10.index('## Three millennia'):r10.index('Measured on 60,207')].replace('(Fig. 5)', '(Fig. S90)').replace('![**Tablet form across', '![**Fig. S90.** **Tablet form across')
prop = r10[r10.index('Measured on 60,207'):].replace('(Fig. 6)', '(Fig. S91)').replace('![**Tablet proportions across', '![**Fig. S91.** **Tablet proportions across')
prop = prop.replace('){#fig-shift} The tall tablet', '){#fig-shift}\n\nThe tall tablet')
po = open('/mnt/project-files/ShapingHistory/periodo/periodo_text_for_paper.md').read()
po = po[po.index('## SI Appendix'):]; po = po[po.index('\n') + 1:po.index('Table S*x* is')]

def retitle(txt, new_head):
    return re.sub(r'^#+ .*\n', new_head + '\n', txt, count=1)
def sub_heads(txt, num):
    k = [0]
    def f(m):
        k[0] += 1; return f'## S{num}.{k[0]} ' + re.sub(r'^S[\d.]+\s*', '', m.group(1))
    return re.sub(r'^## (.*)$', f, txt, flags=re.M)

SEC = []  # (number, title, text)
SEC.append((1, 'Corpus and catalogue', sub_heads(retitle(o['S1'], ''), 1)))
SEC.append((2, 'Periods in PeriodO', po + '\nTable P.1 lists every period of the corpus with its matches in the four authorities.\n\n{{TABLE:si_periodo}}\n'))
SEC.append((3, 'Silhouettes and damage', sub_heads(retitle(o['S2'], ''), 3)))
SEC.append((4, 'What the VAE features measure', retitle(o['S6.4'], '')))
SEC.append((5, 'The museum layer', sub_heads(retitle(o['S3'], ''), 5)))
add = open(f'{H}/si_18dec.md').read()
def addpart(tag):
    i = add.index(f'<!-- {tag} -->') + len(f'<!-- {tag} -->'); j = add.find('<!--', i); return add[i:j if j > 0 else None]
SEC.append((6, 'Dates from the databases', retitle(n['S7'], '') + '\n' + addpart('S6')))
SEC.append((7, 'Ten turning points', retitle(n['S8'], '') + '\n' + addpart('S7')))
SEC.append((8, 'The blind scan', retitle(n['S9'], '').replace('and 300 permutations per year', 'and 10,000 permutations per year') + '\n' + addpart('S8')))
SEC.append((9, 'Archives and collections', retitle(n['S11'], '') + '\n' + o['S4.1'] + '\n' + o['S4.2']))
SEC.append((10, 'Polity scores', retitle(n['S10'], '')))
SEC.append((11, 'Form mapped', retitle(geo, '') + '\n' + o['S4.3']))
SEC.append((12, 'Tablet proportions', prop + '\n' + retitle(o['S5'], '')))
SEC.append((13, 'Case studies', retitle(o['S6.123'], '')))
SEC.append((14, 'What did not hold', retitle(n['S12'], '')))
SEC.append((15, 'Code, data and datasets', retitle(n['S13'], '') + '\n- **Dataset S8** (tablet_periodo.csv.gz). The PeriodO identifier of the period of every tablet, with the crosswalk to the CDLI, British Museum, EAMENA and Pleiades authorities (period_periodo_crosswalk.csv and .ttl).\n'))

# old section numbers (as cited inside the old texts) -> new ones
SMAP = {'S1': 'S1', 'S2': 'S3', 'S2.1': 'S3.1', 'S2.2': 'S3.2', 'S3': 'S5', 'S3.1': 'S5.1', 'S3.2': 'S5.2', 'S4': 'S9', 'S4.1': 'S9',
        'S4.2': 'S9', 'S4.3': 'S11', 'S5': 'S12', 'S6': 'S13', 'S6.1': 'S13', 'S6.2': 'S13', 'S6.3': 'S13', 'S6.4': 'S4',
        'S7': 'S6', 'S8': 'S7', 'S9': 'S8', 'S10': 'S10', 'S11': 'S9', 'S12': 'S14', 'S13': 'S15'}
for i in range(1, 6): SMAP[f'S5.{i}'] = f'S12.{i}'
for i in range(1, 4): SMAP[f'S1.{i}'] = f'S1.{i}'
def remap_sections(txt):
    return re.sub(r'(?<!Table )(?<!Fig\. )(?<!Dataset )(?<!Figure )\b(S\d+(?:\.\d+)?)\b(?![\d])',
                  lambda m: SMAP.get(m.group(1), m.group(1)), txt)

tb = si_tables()
si_body = ''
for num, title, txt in SEC:
    txt = remap_sections(txt) if num not in (2,) else txt
    si_body += f'\n\n# S{num}. {title}\n\n' + txt.strip() + '\n'
si_body = si_body.replace('Ḫattuša is left out of Fig. 2', 'Ḫattuša is left out of Fig. S91')
si_body = si_body.replace('gives the 57% of the main text', 'gives the 57% reported in S11').replace('The DINOv2 classifier of the main text', 'The DINOv2 classifier of S11')
si_body = re.sub(r'\*\*Moved from the main text: (.)', lambda m: '**' + m.group(1).upper(), si_body)
si_body = si_body.replace('**Moved from the main text.** ', '').replace('**Ur III, moved from the main text.**', '**Ur III.**')
si_body = re.sub(r'\{\{TABLE:(\w+)\}\}', lambda m: tb.get(m.group(1), f'*[table {m.group(1)} not available]*'), si_body)
si_body = si_body.replace('(main-text Fig. 6)', '(main-text Fig. 4)').replace('the main-text Fig. 6', 'main-text Fig. 4')

# renumber SI tables and figures in order of definition ("**Table X." or "**Fig. X." opens every caption)
DEF = re.compile(r'\*\*(Table|Fig\.) (S\d+(?:\.\d+)?[ab]?|P\.1)\.')
tmap, fmap, cnt = {}, {}, {'Table': 0, 'Fig.': 0}
def renum(m):
    cnt[m.group(1)] += 1; new_id = f'S{cnt[m.group(1)]}'
    (tmap if m.group(1) == 'Table' else fmap)[m.group(2)] = new_id
    return f'**{m.group(1)} {new_id}§.'
si_body = DEF.sub(renum, si_body)
for k in list(tmap):
    if k.endswith('a') and k[:-1] + 'b' in tmap: tmap.setdefault(k[:-1], tmap[k] + ' and ' + tmap[k[:-1] + 'b'])
si_body = re.sub(r'(?<=Table )(S\d+(?:\.\d+)?[ab]?)(?![\d§])', lambda m: tmap.get(m.group(1), m.group(1)), si_body)
si_body = re.sub(r'(?<=Tables )(S\d+(?:\.\d+)?)(?![\d§]), (S\d+(?:\.\d+)?)(?![\d§])', lambda m: tmap.get(m.group(1), m.group(1)) + ', ' + tmap.get(m.group(2), m.group(2)), si_body)
si_body = re.sub(r'(?<=Fig\. )(S\d+)(?![\d§])', lambda m: fmap.get(m.group(1), m.group(1)), si_body)
si_body = si_body.replace('Table P.1 lists', 'Table ' + tmap['P.1'] + ' lists').replace('§', '')

cb = ''.join(open(f'{P}/centralization/{f}').read() + '\n\n' for f in ['si_codebook_0_intro.md', 'si_codebook_1_A.md', 'si_codebook_2_B.md', 'si_codebook_3_C.md', 'si_codebook_4_limits.md'])
cb = re.sub(r'^(#+) ', lambda m: '#' + m.group(1) + ' ', cb, flags=re.M)
contents = '\n'.join(f'- S{num}. {title}' for num, title, _ in SEC) + '\n- Appendix. Codebook for the polity scores'
head = f'''---
title: "Supplementary Information (shared by versions A and B)"
subtitle: "Cuneiform tablets record institutions, not rulers (A) / Reform, not conquest (B)"
author: "Shai Gordin, Danielle Kapon Epshtain, Morris Alper, Michael Fire"
date: "Guide-based draft, 17 December 2026"
link-citations: true
---

**How this SI is organised.** One SI serves both versions of the main text, because they rest on the same evidence. Its sections follow the order of the main text: the corpus and its controls (S1 to S6), the turning points and the scan (S7, S8), archives and polity scores (S9, S10), then the analyses that the main text leaves out (S11 to S13), the results that did not hold (S14) and code and data (S15). The Appendix is the full codebook of the polity scores. Every number comes from a numbered script in the code release (script numbers in brackets). Section S2 is new in this draft; Sections S11 and S12 take in the map and proportions text that was in the main text on 10 November.

**Contents**

{contents}
'''
si = head + si_body + '\n\n# Appendix. Codebook for the polity scores\n\n' + cb + '\n\n# References\n\n::: {#refs}\n:::\n'

def pandoc(src, dst):
    cmd = ['pandoc', src, '-o', dst, '--citeproc', '--resource-path', f'{H}:{FIGS}:{FIGDIR}'] + sum([['--bibliography', b] for b in BIB], [])
    ref = f'{H}/reference.docx'
    if os.path.exists(ref): cmd += ['--reference-doc', ref]
    r = subprocess.run(cmd, capture_output=True, text=True)
    warn = sorted(set(l for l in r.stderr.splitlines() if 'Citeproc' in l or 'not found' in l or 'Could not' in l))
    print(dst, 'ok' if r.returncode == 0 else r.stderr[:500]); print('\n'.join(warn[:60]))

open(f'{H}/_si.md', 'w').write(paths(si)); pandoc(f'{H}/_si.md', f'{OUT}/ShapingHistory_SI_guides_17dec.docx')
meth = open(f'{H}/methods.md').read()
for v in ['A', 'B']:
    m = open(f'{H}/{v}_main.md').read().replace('TABLE1', table1()) + '\n' + meth + '\n\n# References\n\n::: {#refs}\n:::\n'
    open(f'{H}/_{v}.md', 'w').write(paths(m)); pandoc(f'{H}/_{v}.md', f'{OUT}/ShapingHistory_version{v}_main_17dec.docx')
print('tables', tmap, 'figs', fmap)
