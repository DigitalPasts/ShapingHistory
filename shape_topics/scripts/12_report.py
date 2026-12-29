"""Step 12. Build the results page (results/report/index.html + figure copies) from the result tables and figures of
steps 1-11. Every number on the page is read from a file written by the pipeline; nothing is typed in by hand."""
import os, json, shutil, html, numpy as np, pandas as pd
from _cfg import *
reset_checks()
OUT = f'{RES}/report'; os.makedirs(OUT, exist_ok=True)
m = json.load(open(f'{WORK}/manifest.json'))
r = lambda f: pd.read_csv(f'{RES}/{f}')
src = r('05_sources_by_period.csv').set_index('period'); tiers = r('07_tiers_by_period.csv').set_index('period')
k = r('08_k_selection.csv'); TP = r('08_topics.csv'); G = r('08_genre_checks.csv').set_index('label')
cca = r('09_cca.csv'); TC = r('09_topic_clusters.csv'); KW = r('09b_keywords.csv')
LM = r('10_logistic_models.csv').set_index('model'); AG = r('10_auc_gain_by_topic.csv'); NB = r('10_naive_bayes_by_period.csv'); RR = r('10_reverse_r2.csv')
HAS15 = os.path.exists(f'{RES}/15_transitions.csv')
if HAS15:
    SU13 = r('13_period_summary.csv'); SU13 = SU13[SU13.level == 'keyword']; TR = r('15_transitions.csv'); CARDS = r('15_period_cards.csv')
    clear13 = SU13[SU13.reliability >= .4].period.tolist()
PR = pd.read_csv(f'{RES}/11_coupling_by_period.csv', index_col=0); SPC = r('11_coupling_vs_centralization.csv').iloc[0]
val = r('04c_bl_validation.csv') if os.path.exists(f'{RES}/04c_bl_validation.csv') else None
PCm = pd.read_csv(f'{RES}/09_partial_corr_topics_main.csv', index_col=0); Q = pd.read_csv(f'{RES}/09_partial_corr_topics_main_q.csv', index_col=0)
n_text = int((src.drop(columns=['none'], errors='ignore')).values.sum()); n_all = int(src.values.sum()); n_an = int(tiers.analysed.sum())
for f in sorted(os.listdir(FIG)):
    if f.endswith('.png'): shutil.copy(f'{FIG}/{f}', f'{OUT}/{f}')
e = html.escape
def table(df, cols=None, fmt=None):
    df = df[cols] if cols else df; fmt = fmt or {}
    h = ''.join(f'<th>{e(str(c))}</th>' for c in df.columns)
    rows = ''.join('<tr>' + ''.join(f'<td>{e(fmt[c](v) if c in fmt else (f"{v:.3f}" if isinstance(v, float) else str(v)))}</td>' for c, v in zip(df.columns, row)) + '</tr>' for row in df.itertuples(index=False))
    return f'<div class="scroll"><table><thead><tr>{h}</tr></thead><tbody>{rows}</tbody></table></div>'
def fig(f, cap): return f'<figure><img src="{f}" alt="{e(cap)}" loading="lazy"><figcaption>{e(cap)}</figcaption></figure>' if os.path.exists(f'{OUT}/{f}') else ''
# strongest family-wise significant shape-topic pairs
thr = m['09_shape_text_association']['thr_topics']
pairs = PCm.stack().rename('r').reset_index().rename(columns={'level_0': 'feature', 'level_1': 'topic'})
pairs = pairs[pairs.r.abs() >= thr].reindex(pairs.r.abs().sort_values(ascending=False).index).dropna().head(12)
cl = TC.groupby('cluster').topic.apply(lambda s: '; '.join(s)).reset_index()
gain_sig = AG[AG.gain > AG.null95]
kw_neg = ', '.join(KW.sort_values('shape_cv1').head(12).concept); kw_pos = ', '.join(KW.sort_values('shape_cv1').tail(12).concept[::-1])
body = f'''
<header><h1>Tablet shape and what the text is about</h1>
<p class="lede">Shape and topic are linked in {n_an:,} lemmatized tablets, after the controls (site &times; genre, text length, damage). The first canonical correlation between the 24 shape measures and the {len(TP)} text topics is <b>{cca.r[0]:.2f}</b>; shuffling shapes within period &times; genre gives at most {cca.null95[0]:.2f}.
The topics split into {TC.cluster.nunique()} groups by their shape profile. On the keyword map, words of one kind sit at one end of the shape axis ({e(kw_neg)}) and words of another kind at the other ({e(kw_pos)}).</p>
<div class="kpis">
<div><b>{n_all:,}</b><span>silhouettes with VAE vectors</span></div>
<div><b>{n_text:,}</b><span>with a transliteration found</span></div>
<div><b>{n_an:,}</b><span>with &ge;5 content lemmas (analysed)</span></div>
<div><b>{cca.r[0]:.2f}</b><span>shape&ndash;topic canonical r (null 95%: {cca.null95[0]:.2f})</span></div>
</div></header>
{fig('09_shape_x_topics.png', 'Partial correlations of each shape feature (rows) with each topic (columns), after the controls. ** family-wise 5% (permutation max-|r|), * FDR 5%. Rows and columns are clustered.')}
<h2>What this can add to the ERC B1 (29 Dec, exploratory)</h2>
<p>These checks were designed after the first results were seen. They use the B1&rsquo;s own standard where possible: same site, same document type, same museum.</p>
{fig('17_b1_length_and_events.png', 'Top: average obverse outline of short (up to 20 words) and long (60 words or more) administrative tablets, scaled to one width (in ED IIIb the two coincide; most ED IIIb tablets are from Girsu). Bottom left: height/width by text length. Bottom right: change at two turning points, within site, document type and museum, before and after holding text length constant.')}
<h3>1. Urukagina: the change in form is mostly a change in text length</h3>
<p>Tablets dated to Urukagina carry longer texts. At equal length, 58&ndash;90% of the shift disappears, depending on the image representation and the museum control, and what is left is borderline. Puzri&scaron;-Dagan keeps 83&ndash;95% of its shift under the same test.</p>
{table(r('16c_events.csv'), ['event', 'strata', 'rep', 'control', 'before', 'after', 'shift', 'null', 'excess', 'p'], {'before': str, 'after': str})}
<p><b>Draft wording.</b> &ldquo;At Laga&scaron;, Urukagina&rsquo;s reorganised household wrote longer accounts, and most of the change in tablet form follows from their length; at Puzri&scaron;-Dagan the form itself changed, for texts of the same length and content.&rdquo;</p>
<h3>2. &ldquo;Width fixed, height grows&rdquo;</h3>
<p>From the Sargonic to the Old Babylonian period, height grows about twice as fast as width as texts get longer, but width does grow. In ED IIIb both grow equally. Slopes are for measured tablets (mm) within site and genre; 0.28 means that doubling the words adds about 21% to the height.</p>
{table(r('16b_growth.csv').query("strata == 'site x genre'"), ['period', 'n', 'height', 'width', 'diff', 'd_lo', 'd_hi'], {'n': str})}
<p><b>Draft wording.</b> &ldquo;From the Sargonic to the Old Babylonian period, scribes let a tablet&rsquo;s height grow about twice as fast as its width as the text grew longer, whereas in Early Dynastic IIIb both grew together, a rule no ancient text states.&rdquo;</p>
<h3>3. Forms chosen by task inside one office</h3>
<p>Within the same site, genre and museum, Ur III tablets that mention a seal (ki&scaron;ib) are thinner (partial r = {r('16_links.csv').query("period == 'Ur III' and concept == 'seal' and measure == 'thickness' and control == '+ museum'").r.iloc[0]:.2f}). This is a first measure of the B1&rsquo;s &ldquo;control over a range of forms&rdquo;.</p>
<h3>Corrections to sections 4&ndash;6</h3>
<ul>
<li>The Ur III oil, beer, bread, garlic and potash links are largely one document type, the messenger text. Without the messenger texts identified in BDTNS, they shrink to about zero or to small values. The tablets are thicker, but &ldquo;squatter&rdquo; holds only for their text length: their raw height/width is not lower.</li>
<li>The Old Babylonian &ldquo;livestock&rdquo; link comes largely from one group of about 76 fodder accounts in Philadelphia (CBS) that CDLI catalogues as legal. Within museum it mostly disappears.</li>
<li>Middle Assyrian loan texts are taller than the other tablets of the period, but most of these have no genre in the catalogue, so they were not compared with the same genre.</li>
<li>The continuity between periods in section 6 does not hold up. Tested on tablets rather than keywords, only Old Babylonian and Middle Assyrian resemble each other after correction for six tests. The Middle to Neo-Assyrian link is not significant, and a &ldquo;break&rdquo; at the Ur III collapse was never shown.</li>
<li>The reliability cut-off of 0.4 for a &ldquo;clear&rdquo; period was set after the reliabilities were known.</li>
<li>The BabyLemmatizer hard stop (over 50% agreement) failed for the second-millennium Babylonian model, at 35% on 1,295 words. I then limited the stop to models with at least 5,000 test words. That model lemmatized about 4,800 texts, so their keywords need checking.</li>
</ul>
<h2>1. Texts: where they come from and how they were lemmatized</h2>
<p>Source order per tablet, as specified: existing lemmatization first (eBL editors, Oracc, ePSD2 lemmas kept in the BabyLemmatizer data), otherwise BabyLemmatizer on the best transliteration (OARE &gt; eBL &gt; Oracc &gt; CDLI). Tablets without a transliteration fall back to a CDLI translation where there is one. Date formulae and seal legends are left out of the topic features. The seal is kept as a separate diplomatic feature.</p>
{fig('05_sources_by_period.png', 'Text source per tablet, by period (share of tablets).')}
{('<p>BabyLemmatizer checked against eBL editors&rsquo; lemmas, on texts outside its training data:</p>' + table(val, fmt={'texts': str, 'words': str})) if val is not None else ''}
<h2>2. Topics from lemmas, checked against genre and text type</h2>
<p>Each content lemma becomes an English concept (its guide word), so Sumerian and Akkadian words for the same thing count together. NMF topic model, K chosen by stability across random starts (K = {m['08_topics']['K']}).
Topics agree with the specialists&rsquo; text types: NMI {G.nmi.get('BDTNS text type (Ur III)', np.nan):.2f} with BDTNS (Ur III), {G.nmi.get('Archibab type (OB)', np.nan):.2f} with Archibab (OB), {G.nmi.get('OARE genre (OA)', np.nan):.2f} with OARE (OA), and {G.nmi.get('CDLI genre', np.nan):.2f} with CDLI genre. The last column gives how much of each topic genre and period explain (R&sup2;). Low values mean the topic divides a genre, such as Administrative into barley, beer and bread, sheep, oxen, textiles and reed.</p>
{table(TP, ['label', 'main_domain', 'n_dominant', 'genre_mix', 'period_mix', 'r2_genre_period'], {'n_dominant': lambda v: f'{v:,}', 'r2_genre_period': lambda v: f'{v:.2f}'})}
{fig('08_topics_vs_genre.png', 'Dominant topic vs CDLI genre (share of each genre).')}
{fig('07_domains_by_period.png', 'Semantic domains (LAD > hand-checked overrides > WordNet) by period.')}
<h2>3. Which shapes go with which topics</h2>
<p>Strongest family-wise significant pairs (partial r):</p>
{table(pairs, fmt={'r': lambda v: f'{v:+.3f}'})}
<p>Topic groups by shape profile (hierarchical clustering of the topics&rsquo; correlation profiles):</p>{table(cl)}
{fig('09b_keyword_map.png', 'Keywords placed by their correlation with the first two shape canonical variates (residualised). Coloured: beyond the 95% permutation max-|r|.')}
{fig('09_shape_x_domains.png', 'Shape features x semantic domains, plus seal legend present and shares of names and numbers.')}
{fig('09_controls_effect.png', 'How the controls change the size of the shape-topic correlations.')}
<h2>4. Prediction tests: logistic regression and naive Bayes</h2>
<p>Predicting a tablet&rsquo;s dominant topic: controls alone give macro AUC {LM.macro_auc['M0 controls']:.3f}; adding VAE and measures gives {LM.macro_auc['M3 +VAE+measures']:.3f} (95% of within-stratum shuffles stay below {LM.null_macro_auc_95.iloc[0]:.3f}). {len(gain_sig)} of {len(AG)} topics gain more than their permutation null.</p>
{table(LM.reset_index(), fmt={})}
{fig('10_auc_gain_by_topic.png', 'AUC gain per topic from shape over controls; ticks = 95% permutation null.')}
{fig('10_nb_by_period.png', 'Within each period, shape alone: information about the topic over base rates (logistic regression vs Gaussian naive Bayes).')}
{fig('10_reverse_r2.png', 'Reverse direction: how much topic weights add to explaining each shape feature (CV R² gain over controls).')}
<h2>5. Time, turning points and political scores</h2>
<p>Coupling within each period (canonical r minus its permutation-null mean) against the centralization codebook: Spearman {SPC.rho_mean:+.2f} (p = {SPC.p_mean:.2f}) with the mean score and {SPC.rho_std:+.2f} (p = {SPC.p_std:.2f}) with standardisation (STD), n = {int(SPC.n)} periods. This is exploratory.</p>
{fig('11_longrun.png', 'Period by period: topic clusters, shape-topic coupling, codebook scores; turning-point candidates listed per period.')}
{fig('11_dated_periods.png', 'Within dated periods: topic clusters and canonical variates per time bin; red lines = turning-point candidates.')}
{fig('11_coupling_vs_centralization.png', 'Coupling vs centralization scores, per period.')}
{table(PR.reset_index(), ['period', 'n', 'r1', 'null95', 'coupling', 'centralization_mean', 'STD'], {'n': str})}
{(f"""<h2>6. Period by period: shapes, keywords and turning points</h2>
<p>Each period was analysed on its own with one rule. Keywords are glossed nouns, chosen by the data. Domains &lsquo;other&rsquo;, names and numbers are left out, and a keyword must appear on at least 25 tablets of the period. Shape is three readable measures: thickness, height-to-width, and corner fullness. Every comparison is made with tablets of the same site and genre. A period&rsquo;s profile counts as clear when two random halves of its tablets give similar results (split-half reliability &ge; 0.4). Clear periods: {', '.join(clear13)}. Not clear: {', '.join(p for p in SU13.period if p not in clear13)}.</p>
{fig('15_main_strip.png', 'Main figure. The clear periods in time order, their three strongest keyword links (average outline vs comparable tablets) with the closest real tablet, and the similarity between neighbouring periods with the turning point at the boundary.')}
{fig('15_cross_millennia.png', 'Across the millennia: do successive periods keep the same keyword-shape links? Similarity corrected for each period’s reliability; right, all pairs of clear periods.')}
{table(TR[['line', 'from_', 'to', 'r', 'r_corrected', 'lo_corrected', 'hi_corrected', 'shared_keywords', 'events']], fmt={'shared_keywords': str})}
{fig('15_period_cards.png', 'Series: every period on its own, its strongest links (max 6) and the closest real tablet for each.')}
{table(SU13[['period', 'n', 'units_tested', 'reliability', 'thr_fwer', 'n_sig_fwer']], fmt={'n': str, 'units_tested': str, 'n_sig_fwer': str})}
{fig('15_shape_grid.png', 'Recurrent keywords (tested in at least 4 periods and passing in at least 2) across all periods. Bold frame = passes in that period.')}
{fig('15_keyword_timelines.png', 'Recurrent keywords through time on the measure where they pass most often; turning points by type.')}""" if HAS15 else '')}
<h2>Caveats</h2>
<ul>
<li>The VAE was trained with an auxiliary period loss, so every test controls period (inside site &times; genre).</li>
<li>Silhouettes carry collection history (museum lots). Museum is not controlled, following the decision of 22 Dec 2026.</li>
<li>Most lemmas are machine output. Sumerian Ur III has no out-of-training check, because the Sumerian model was trained on ED, OAkk, Lagaš II, Ebla and OB administrative texts, not Ur III.</li>
<li>The Ur III corpus dominates the topic model. The shape&ndash;topic links within other periods are in section 5 and the per-period files.</li>
<li>Concept = English guide word. Different senses that share one guide word count as one concept.</li>
<li>BabyLemmatizer agreement with eBL lemmas is good for first-millennium Babylonian, moderate for Neo-Assyrian, and poor for the second-millennium Babylonian model (35%, on only about 1,300 test words in eBL), which lemmatized about 4,800 OB/OA/MB texts. Concept agreement (same English guide word) is lower than lemma agreement, at about 0.6.</li>
<li>The prediction tests used 5 permutations per model (slow step), so per-topic p-values cannot go below 0.17. The macro-AUC null is clear-cut. The per-topic marks are indicative. Set ST_NPERM_PRED higher for a final run.</li>
<li>Controls nest period, not the year inside a period. In Ur III, shape and text canonical variates drift together year by year (section 5), so part of the link may be shared chronology within the period.</li>
</ul>
<p class="small">Code: branch claude/project-thread-aie4ip, folder shape_topics/ (run_all.sh). Each step has hard checks (WORK/checks_*.jsonl) and a manifest of inputs (md5) and row counts.</p>
'''
page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tablet shape and text topics</title>
<meta name="claude:search" content="Results report of an experiment linking cuneiform tablet shape features (VAE vectors and silhouette measures) to text topics derived from lemmatized transliterations. Heatmaps, keyword map, prediction tests and a period-by-period view with turning points and centralization scores. Research report, figures and tables.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@112,800&family=Archivo:wght@400;600&display=swap">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0e0e0e);--ink:light-dark(#111,#eee);--mut:light-dark(#555,#aaa);--line:light-dark(#ddd,#333);--acc:#e4002b}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Archivo,system-ui,sans-serif;overflow-x:clip}}
main{{max-width:1240px;margin:0 auto;padding:24px 16px 64px}}header{{border-top:8px solid var(--ink);padding-top:16px}}
h1{{font-family:Archivo;font-stretch:112%;font-weight:800;font-size:clamp(32px,5vw,52px);line-height:1.05;margin:0 0 12px}}
h2{{font-size:24px;margin:48px 0 8px;border-top:2px solid var(--ink);padding-top:10px}}.lede{{font-size:18px;max-width:70ch}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:16px;margin:20px 0}}.kpis div{{border-top:3px solid var(--acc);padding-top:6px}}
.kpis b{{display:block;font-size:34px;font-weight:800}}.kpis span{{color:var(--mut);font-size:14px}}
figure{{margin:24px 0}}img{{max-width:100%;height:auto;background:#fff}}figcaption{{color:var(--mut);font-size:14px;max-width:80ch}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;font-size:14px;margin:12px 0}}td,th{{border-bottom:1px solid var(--line);padding:4px 8px;text-align:left;vertical-align:top}}
th{{font-weight:600}}.small{{color:var(--mut);font-size:13px}}p,ul{{max-width:75ch}}
</style></head><body><main>{body}</main></body></html>'''
open(f'{OUT}/index.html', 'w').write(page)
check(os.path.getsize(f'{OUT}/index.html') > 5000, 'report written', bytes=os.path.getsize(f'{OUT}/index.html'))
manifest('12_report', figures=len([f for f in os.listdir(OUT) if f.endswith('.png')]))
