"""Build the Word files of the long draft of 18 December 2026: the 10 November text with the guide-style figures and
tables (paper/figures_guides, scripts 120 and 128), the 10,000-permutation scan, the 1756 Larsa section, the Late Bronze Age
tests (scripts 124, 125) and the SI additions of paper/article/draft_guides/si_18dec.md. Tables are read from data/derived.
Main = 01_front_intro + 02_results_turning + 03_results_long + 05_discussion + 04_methods (+ references);
SI = si_header + old SI S1-S6 + si_new_sections (tables filled from the result CSVs) + codebook appendix.
Paths: FIGDIR = new figures, FIGS = project figures folder, REPRO = analysis work folder."""
import os, re, subprocess, pandas as pd, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.abspath(f'{H}/../..')
REPRO = os.environ.get('SH_WORK', '/home/user/repro'); FIGDIR = f'{P}/figures_guides'
FIGS = '/mnt/project-files/ShapingHistory/figures'; OUT = os.environ.get('SH_OUT', '/mnt/project-files/ShapingHistory/paper/draft_long_18dec')
os.makedirs(OUT, exist_ok=True)
BIB = [f'{P}/Library300326.bib', f'{P}/deeplomatics.bib', f'{P}/sections/05_new_refs.bib', f'{P}/article/article_refs.bib',
       f'{P}/centralization/codebook_theory.bib', f'{P}/centralization/lit_centralization.bib', f'{P}/centralization/lit_extra.bib',
       f'{H}/article_refs_10nov.bib', f'{P}/article/draft_guides/refs_guides.bib']
BIB = [b for b in BIB + [f'{H}/refs_long18dec.bib'] if os.path.exists(b)]
def _clean_bib(p):   # Zotero exports carry 'type = {Journal {{Article}}}', which citeproc prints; drop that field in a copy
    q = f'/tmp/_clean_{os.path.basename(p)}'
    open(q, 'w').write(re.sub(r'\n\s*type = \{[^\n]*\},?(?=\n)', '', open(p, encoding='utf-8').read())); return q
BIB = [_clean_bib(b) for b in BIB]
DER = os.path.abspath(f'{P}/../data/derived'); T = f'{DER}/turning'; C = f'{DER}/centralization'

def paths(s):
    s = s.replace('FIGDIR/', FIGDIR + '/').replace('FIGS/', FIGS + '/').replace('REPRO/', REPRO + '/')
    return s.replace('../../figures/', FIGS + '/')

def md(df, cap):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype.kind == 'f': df[c] = df[c].map(lambda v: '' if pd.isna(v) else (f'{v:.3f}' if abs(v) < 10 else f'{v:.0f}'))
    head = '| ' + ' | '.join(map(str, df.columns)) + ' |\n|' + '---|' * len(df.columns) + '\n'
    rows = ''.join('| ' + ' | '.join(str(x) for x in r) + ' |\n' for r in df.itertuples(index=False))
    return f'{head}{rows}\n: {cap}\n\n'

def tables():
    t = {}
    D = pd.read_csv(f'{DER}/dating/tablet_dates_consolidated_public.csv.gz'); g = D[D.bce.notna()]
    s = g.groupby('date_source').agg(tablets=('id', 'size'), to_the_year=('year_known', lambda v: int(v.astype(bool).sum()))).sort_values('tablets', ascending=False).reset_index()
    t['si_dates_sources'] = md(s, 'Table S7.1. Source of the final date of each tablet dated in years BCE.')
    for suf, lab in [('', 'VAE'), ('_dinov2', 'DINOv2')]:
        if not os.path.exists(f'{T}/tp_protocol_events{suf}.csv'): continue
        E = pd.read_csv(f'{T}/tp_protocol_events{suf}.csv')
        e = E[['event', 'type', 'control', 'n_before', 'n_after', 'strata', 'vae_shift', 'vae_shift_null_median', 'vae_shift_excess', 'p_vae_shift', 'q_vae_shift', 'vae_disp', 'q_vae_disp']].rename(columns={
            'vae_shift': 'change', 'vae_shift_null_median': 'null median', 'vae_shift_excess': 'excess', 'p_vae_shift': 'p', 'q_vae_shift': 'q', 'vae_disp': 'log dispersion ratio', 'q_vae_disp': 'q (dispersion)'})
        t.setdefault('si_tp_events', ''); t['si_tp_events'] += md(e, f'Table S8.1{"a" if suf == "" else "b"}. Turning-point protocol, {lab} features: change in form (length of the 12 stratum-weighted median shifts, robust SD units), its null median, excess, permutation p and BH q; dispersion after vs before.')
        F = pd.read_csv(f'{T}/tp_protocol_features{suf}.csv')
        f = F[F.feature.isin(['loghw', 'corner_fill', 'rect', 'taper', 'thick_side', 'thick_end']) & F.control.str.startswith('site x type,') & F['shift'].notna()]
        f = f[['event', 'feature', 'n_measured', 'shift', 'p_shift', 'q_shift', 'log_disp', 'q_disp']]
        t.setdefault('si_tp_features', ''); t['si_tp_features'] += md(f, f'Table S8.2{"a" if suf == "" else "b"}. Simple measures at each event ({lab} run; strata of site and type): median shift in robust SD units and dispersion ratio. loghw = log height/width; corner_fill, rect (rectangularity), taper, thick_side, thick_end as defined in S6.4.')
        if os.path.exists(f'{T}/tp_power{suf}.csv'):
            pw = pd.read_csv(f'{T}/tp_power{suf}.csv')[['event', 'n_before', 'n_after', 'strata', 'null_95', 'observed', 'mds_sulgi39_direction', 'mds_random_direction', 'power_at_Sulgi39_excess', 'power_at_Ibbi-Suen3_excess']]
            t.setdefault('si_tp_power', ''); t['si_tp_power'] += md(pw, f'Table S8.3{"a" if suf == "" else "b"}. Power of each test ({lab}): 95th percentile of the null, observed change, smallest change detectable with 80% power (in the direction of the Puzriš-Dagan change, and averaged over random directions), and power at the excess observed at Šulgi 39 and at Ibbi-Suen 3.')
            pp = pd.read_csv(f'{T}/tp_power_pooled{suf}.csv')
            t.setdefault('si_tp_pooled', ''); t['si_tp_pooled'] += md(pp, f'Table S8.4{"a" if suf == "" else "b"}. Pooled tests by type of event ({lab}).')
    import glob
    fs = sorted(glob.glob(f'{T}/cp_scan_points_10kg_*.csv'))
    sp = pd.concat([pd.read_csv(f) for f in fs]); sp['group'] = sp['group'].fillna('all sites and types') if 'group' in sp else 'all sites and types'
    sp = sp[['stretch', 'group', 'year', 'n_before', 'n_after', 'strata', 'excess', 'q', 'near_event']].round(3).fillna('')
    t['si_scan_points'] = md(sp, '**Table S9.1. Change points of the blind scan** (10,000 permutations a year), for all sites and types together and within site and type groups of at least 200 dated tablets.')
    k = pd.read_csv(f'{T}/tp_kassite_events.csv')[['event', 'control', 'n_before', 'n_after', 'vae_shift', 'vae_shift_null_median', 'vae_shift_excess', 'p_vae_shift', 'q_vae_shift', 'vae_disp', 'q_vae_disp', 'note']].rename(columns={'vae_shift': 'change', 'vae_shift_null_median': 'null median', 'vae_shift_excess': 'excess', 'p_vae_shift': 'p', 'q_vae_shift': 'q', 'vae_disp': 'log dispersion ratio', 'q_vae_disp': 'q (dispersion)'}).round(3).fillna('')
    t['si_kassite'] = md(k, '**Table S8.5. Kassite successions at Nippur** (VAE features; archival tablets of Nippur; 2,000 permutations). Columns as in Table S8.1a; q across the eight events. Dates from Brinkman 1976 and Sassmannshausen 2001 (S7). Script 124.')
    d6 = pd.read_csv(f'{T}/scan_1756_dossiers.csv')[['subset', 'strata_by', 'dropped', 'n_before', 'n_after', 'strata', 'shift', 'excess', 'p']]
    t['si_scan_1756'] = md(d6, '**Table S9.2. The change point of 1756 BCE under every specification** (10,000 permutations). dropped, tablets removed: the harvest reports of Hammurabi 32 (TEBA 1 to 11 and parallels), the harvest registers and yield tables of Hammurabi 35 to 36, and all tablets labelled as the Šamaš-ḫazir archive. Script 125.')
    t['si_periodo'] = md(pd.read_csv(f'{DER}/periodo/si_table_periodo.csv').fillna('-'), '**Table S1.4. Corpus periods linked to four PeriodO authorities.** = exact, ~ close, > broader, < narrower (the listed parts together cover the period), & overlapping; PeriodO identifiers in brackets. Tablets, photographed tablets of the period. Script 110, PeriodO dataset version 307.')
    t['si_ebl'] = md(pd.read_csv(f'{DER}/periodo/ebl_agreement.csv').round(3).fillna(''), '**Table S1.5. CDLI period against eBL script period, tablet by tablet.** Photographed tablets with an eBL record; agree, share on which the two schemes agree after the name mapping in the text; eBL instead, the two most frequent eBL periods where they disagree. Script 132.')
    pt = pd.read_csv(f'{C}/stats_period_table.csv').rename(columns={'Unnamed: 0': 'period'})
    t['si_period_table'] = md(pt, 'Table S10.1. Uniformity of archival tablets and polity indices by period. MAD = median absolute deviation of log height/width (pooled, and within museum); VAEd = median distance from the period median in the 12 VAE dimensions.')
    t['si_spearman'] = md(pd.read_csv(f'{C}/stats_spearman.csv'), 'Table S10.2. Spearman correlation of uniformity with each index (14 periods), permutation p (50,000), and the median and 2.5-97.5% range across 2,000 redraws of the score table.')
    t['si_wild'] = md(pd.read_csv(f'{C}/stats_wild_cluster.csv'), 'Table S10.3. Tablet-level regressions of deviation from the period median (dev_period) and from the period-by-museum median (dev_pm) on each index, museum fixed effects; p from the wild cluster restricted bootstrap (14 clusters).')
    t['si_arch_across'] = md(pd.read_csv(f'{T}/archive_across.csv'), 'Table S11.1. Predicting the archive of a tablet from its shape (leave-one-out nearest median) against permuted labels.')
    t['si_arch_mantel'] = md(pd.read_csv(f'{T}/archive_mantel.csv'), 'Table S11.2. Mantel tests: distances between archive medians against distances in metadata (Spearman, 2,000 permutations).')
    w = pd.read_csv(f'{T}/archive_within.csv')
    keep = [c for c in ['period', 'archive', 'n', 'k', 'silhouette', 'variable', 'levels', 'nmi', 'nmi_null', 'q'] if c in w.columns]
    t['si_arch_within'] = md(w[keep], 'Table S11.3. Within archives: normalised mutual information between shape groups (k-means) and each field, its permutation mean, and BH q.')
    e = pd.read_csv(f'{T}/tp_protocol_events_signs.csv')
    e = e[['event', 'control', 'n_before', 'n_after', 'strata', 'vae_shift', 'vae_shift_excess', 'q_vae_shift']].rename(columns={'vae_shift': 'shift', 'vae_shift_excess': 'excess', 'q_vae_shift': 'q'})
    t['si_signs_profile'] = md(e.round(3).fillna(''), '**Table S13.1. Sign-use profile before and after each event.** Same windows, strata and permutations as the shape protocol (S8), with the 12 principal components of the reading profile in place of the VAE numbers; Larsa 1756 is the scan change point, not an event. Cyrus and Darius I: too few transliterated tablets. Scripts 134, 100.')
    i = pd.read_csv(f'{T}/sign_indices_events.csv')
    i = i[i['index'].notna()][['event', 'index', 'n_before', 'n_after', 'median_before', 'median_after', 'shift_sd', 'q']]
    t['si_signs_idx'] = md(i.round(3).fillna(''), '**Table S13.2. Indices of the syllabary.** inventory40, distinct readings in 40 signs; logo_share, logograms (meaningful for Akkadian only); usual_homophone, share of the usual sign in homophone sets (Akkadian only); nondefault_share, syllabic values with homophone index 2 or more; cvc_share, CVC syllabograms. Shift in robust SD, stratified permutation (2,000), BH q over events. Script 135.')
    c = pd.read_csv(f'{T}/text_coverage_events.csv').groupby(['event', 'side'], sort=False)[['tablets', 'cdli_atf', 'bdtns', 'oracc', 'archibab', 'ebl', 'any_text']].sum().reset_index()
    t['si_signs_cov'] = md(c, '**Table S13.3. Transliterated tablets in each window.** Archival tablets at sites present on both sides; any_text counts CDLI, BDTNS, Oracc and Archibab (eBL records mostly lack transliterations). Script 133.')
    hs = pd.read_csv(f'{T}/homophone_sets.csv')
    t['si_signs_homoph'] = md(hs, '**Table S13.4. Homophone sets.** For each Akkadian period, the twelve syllables most often written with more than one sign; usual, the most frequent sign; variants with counts; share of the usual sign. Script 134.')
    sc = []
    for st in ['UrIII', 'OldBabylonian', 'Neo-Assyrian']:
        y = pd.read_csv(f'{T}/cp_scan_years_signs_{st}.csv')
        sc.append(dict(stretch=st, years_scanned=len(y), years_q_below_005=int((y.q < 0.05).sum()), change_points=', '.join(str(int(v)) for v in y[y.change_point.astype(bool)].year)))
    t['si_signs_scan'] = md(pd.DataFrame(sc), '**Table S13.5. Blind scan of the sign profile.** Years scanned (at least 30 transliterated tablets on each side), years passing the correction (q < 0.05), and change points. 2,000 permutations a year. Script 101 with SH_REP=signs.')
    a = pd.read_csv(f'{T}/scan_1756_archibab_types.csv')
    t['si_1756_types'] = md(a.sort_values('before', ascending=False).head(15), '**Table S9.3. Archibab document types at Larsa and of unknown origin, Hammurabi 27-36 (before) and Hammurabi 37 - Samsu-iluna 3 (after).** All dated Archibab texts except letters, photographed or not. Script 138.')
    u = pd.read_csv(f'{T}/scan_1756_subsets.csv')[['subset', 'strata_by', 'n_before', 'n_after', 'excess', 'p']].round(4)
    t['si_1756_subsets'] = md(u.fillna(''), '**Table S9.4. The 1756 BCE change without particular blocks of tablets.** Script 137.')
    import glob as _g
    ev = pd.concat([pd.read_csv(x) for x in [f'{T}/record_type_events_main.csv', f'{T}/record_type_events_kassite.csv'] if os.path.exists(x)])
    ev = ev[ev.control.notna()] if 'control' in ev else ev
    ev['typed, before / after'] = ev.cover_before.map(lambda v: f'{v:.0%}' if pd.notna(v) else '') + ' / ' + ev.cover_after.map(lambda v: f'{v:.0%}' if pd.notna(v) else '')
    ev['type mix TVD (p)'] = [f'{a:.2f} ({b:.3f})' if pd.notna(a) else '' for a, b in zip(ev.mix_tvd, ev.p_mix)]
    ev['n before / after'] = [f'{int(a)} / {int(b)}' if pd.notna(a) else 'untestable' for a, b in zip(ev.n_before, ev.n_after)]
    ev['excess (p)'] = [f'{a:.2f} ({b:.4f})' if pd.notna(a) else '' for a, b in zip(ev.vae_shift_excess, ev.p_vae_shift)]
    keep = ev[['event', 'typed, before / after', 'type mix TVD (p)', 'control', 'n before / after', 'strata', 'excess (p)']].copy()
    keep.loc[keep.event.duplicated(), ['event', 'typed, before / after', 'type mix TVD (p)']] = ''
    t['si_rt_events'] = md(keep.fillna(''), '**Table S9.5. Turning points tested within record types.** typed, share of the event\'s tablets with a record type; type mix TVD, total variation distance between the type mixes before and after (0, same mix; 1, no type in common), p from 2,000 permutations within sites; then the shape test on the typed tablets with strata of site and CDLI genre (as in the paper) or of site and record type, each with and without museum: excess of the VAE shift over its permutation median, p from 2,000 permutations. Larsa 1756 is the scan change point. Script 140.')
    mx = pd.concat([pd.read_csv(x) for x in [f'{T}/record_type_mix_main.csv', f'{T}/record_type_mix_kassite.csv'] if os.path.exists(x)])
    mx['n'] = mx.before + mx.after
    top = mx.sort_values(['event', 'n'], ascending=[True, False]).groupby('event', sort=False).head(5)
    order = list(dict.fromkeys(ev.event))
    top['o'] = top.event.map({e: i for i, e in enumerate(order)}); top = top.sort_values(['o', 'n'], ascending=[True, False])
    top = top[['event', 'rtype', 'before', 'after', 'share_before', 'share_after']].rename(columns={'rtype': 'record type'})
    top.loc[top.event.duplicated(), 'event'] = ''
    t['si_rt_mix'] = md(top, '**Table S9.6. The five most common record types on each side of every event.** Shares of the typed tablets. Ur III: BDTNS types (capitalised) and keyword types; Old Babylonian: Archibab types (French, as in Archibab); Neo-Assyrian: Oracc genres; Kassite: sections of Sassmannshausen 2001; Urukagina: keyword types. Script 140.')
    em = pd.read_csv(f'{P}/../data/derived/periodo/ebl_modifier_dates.csv')
    em = em[['ebl_period', 'modifier', 'tablets', 'cdli_early_ob', 'dated', 'median_bce', 'q25_bce', 'q75_bce', 'uncertain']].rename(columns={'cdli_early_ob': 'CDLI Early OB', 'q25_bce': 'upper quartile BCE', 'q75_bce': 'lower quartile BCE'})
    t['si_ebl_mod'] = md(em.fillna(''), '**Table S1.6. eBL Early and Late qualifiers against the dates of the tablets.** eBL script period and qualifier (None, no qualifier); tablets; for Old Babylonian, how many CDLI calls Early Old Babylonian; tablets with a date (year or reign) and their median and quartiles; tablets eBL flags as uncertain. Scripts 131, 132.')
    return t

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
           'Puzriš-Dagan. Bold rows change under every test. Scripts 100 (test) and 105 (power); *SI Appendix*, S8.')
    s = md(out, cap)
    for ev in ['Urukagina', 'Puzriš-Dagan']:
        s = re.sub(rf'^\| ({ev}[^|]*)\|', lambda m: f'| **{m.group(1).strip()}** |', s, flags=re.M)
    return s

def groupstat():
    """Share of Ur III group change points within three years of a listed event, against chance (Poisson-binomial)."""
    import glob
    fs = sorted(glob.glob(f'{T}/cp_scan_points_10kg_ur3.csv'))
    if not fs: return '*[group statistic pending]*'
    return open(f'{T}/cp_groupstat_10kg.txt').read().strip() if os.path.exists(f'{T}/cp_groupstat_10kg.txt') else '*[group statistic pending]*'

def pandoc(src, dst, extra=()):
    cmd = ['pandoc', src, '-o', dst, '--citeproc', '--resource-path', f'{H}:{FIGS}:{FIGDIR}'] + sum([['--bibliography', b] for b in BIB], []) + list(extra)
    r = subprocess.run(cmd, capture_output=True, text=True)
    warn = [l for l in r.stderr.splitlines() if 'Citeproc' in l or 'not found' in l]
    print(dst, 'ok' if r.returncode == 0 else r.stderr[:500]); print('\n'.join(sorted(set(warn))[:80]))

ref = ['--reference-doc', f'{H}/reference.docx'] if os.path.exists(f'{H}/reference.docx') else []
main = ''.join(open(f'{H}/{f}').read() for f in ['01_front_intro.md', '02_results_turning.md', '03_results_long.md', '05_discussion.md', '04_methods.md'])
main = main.replace('TABLE1', table1()).replace('{{GROUPSTAT}}', groupstat())
main += '\n\n# References\n\n::: {#refs}\n:::\n'
open(f'{H}/_main.md', 'w').write(paths(main)); pandoc(f'{H}/_main.md', f'{OUT}/ShapingHistory_main_long_18dec.docx', ref)

old = open(f'{P}/article/supplementary_information.md').read()
body = old[old.index('# S1.'):old.index('# S7.')]
body = body.replace('# S2.', open(f'{H}/si_periodo.md').read() + '\n\n# S2.', 1)
tb = tables(); new = open(f'{H}/si_new_sections.md').read()
add = open(f'{P}/article/draft_guides/si_18dec.md').read()
def addpart(tag):
    i = add.index(f'<!-- {tag} -->') + len(f'<!-- {tag} -->'); j = add.find('<!--', i); return add[i:j if j > 0 else None]
new = new.replace('# S8. The turning-point protocol', addpart('S6') + '\n# S8. The turning-point protocol')
new = new.replace('# S9. The blind change-point scan', addpart('S7') + '\n# S9. The blind change-point scan')
new = new.replace('# S10. Polity scores', addpart('S8') + open(f'{H}/si_bdtns.md').read() + open(f'{H}/si_1756_archibab.md').read() + '\n# S10. Polity scores')
new = new.replace('# S13. Code, data and datasets', open(f'{H}/si_signs.md').read() + '\n# S14. Code, data and datasets')
new = new.replace('and 300 permutations per year', 'and 10,000 permutations per year')
new = re.sub(r'\*\*Is this known\?\*\*[^\n]*', '**Is this known?** No study we found describes a change in the format of Larsa administrative tablets in these years. Read against the document types of Archibab, the change is one in the kinds of record kept, from accounts to receipts and loans, and not in the form of any one kind (see the end of this section).', new)
new = re.sub(r'\{\{TABLE:(\w+)\}\}', lambda m: tb.get(m.group(1), f'*[table {m.group(1)} not available]*'), new)
cb = ''.join(open(f'{P}/centralization/{f}').read() + '\n\n' for f in ['si_codebook_0_intro.md', 'si_codebook_1_A.md', 'si_codebook_2_B.md', 'si_codebook_3_C.md', 'si_codebook_4_limits.md'])
cb = re.sub(r'^(#+) ', lambda m: '#' + m.group(1) + ' ', cb, flags=re.M)   # codebook headings one level down
body = re.sub(r'\{\{TABLE:(\w+)\}\}', lambda m: tb.get(m.group(1), m.group(0)), body)
si = open(f'{H}/si_header.md').read() + body + new + '\n\n# Appendix: Codebook for the polity scores\n\n' + cb + '\n\n# References\n\n::: {#refs}\n:::\n'
open(f'{H}/_si.md', 'w').write(paths(si)); pandoc(f'{H}/_si.md', f'{OUT}/ShapingHistory_SI_long_18dec.docx', ref)

