"""Typeset version B (or A) of the guide-based rebuild in the PNAS LaTeX class (pnas-new.cls) to see the page layout.
Text comes from ../<V>_main.md and ../methods.md; Table 1 from paper/figures_guides/Table1_events.csv; figures are the
vector PDFs from scripts 120 and 121. References via pandoc citeproc with the PNAS CSL. Engine: tectonic (XeTeX).
Usage: python3 build_pnas.py B   -> SH_OUT/ShapingHistory_version<V>_PNAS_layout_17dec.pdf"""
import os, re, sys, subprocess, shutil, pandas as pd
V = sys.argv[1] if len(sys.argv) > 1 else 'B'
H = os.path.dirname(os.path.abspath(__file__)); G = os.path.abspath(f'{H}/..'); ART = os.path.abspath(f'{G}/..'); P = os.path.abspath(f'{ART}/..')
FIG = f'{P}/figures_guides'; CLS = '/mnt/project-files/ShapingHistory/paper'
OUT = os.environ.get('SH_OUT', '/mnt/project-files/ShapingHistory/paper/draft_guides_17dec')
TECTONIC = os.environ.get('TECTONIC', '/home/user/tools/tectonic')
B = os.path.join('/tmp', f'pnas_{V}'); os.makedirs(B, exist_ok=True)
for f in ['pnas-new.cls', 'pnasresearcharticle.sty', 'jabbrv.sty', 'jabbrv-ltwa-all.ldf', 'jabbrv-ltwa-en.ldf']: shutil.copy(f'{CLS}/{f}', B)
for f in os.listdir(FIG):
    if f.endswith('.pdf'): shutil.copy(f'{FIG}/{f}', B)
BIB = [f'{P}/Library300326.bib', f'{P}/deeplomatics.bib', f'{P}/sections/05_new_refs.bib', f'{ART}/article_refs.bib',
       f'{P}/centralization/codebook_theory.bib', f'{P}/centralization/lit_centralization.bib', f'{P}/centralization/lit_extra.bib',
       f'{ART}/draft_10nov/article_refs_10nov.bib', f'{G}/refs_guides.bib']
BIB = [b for b in BIB if os.path.exists(b)]

src = open(f'{G}/{V}_main.md').read()
title = re.search(r'^title: "(.*)"', src, re.M).group(1)
sig = re.search(r'\*\*Significance\.\*\* (.*)', src).group(1)
abst = re.search(r'\*\*Abstract\.\*\* (.*)', src).group(1)
kw = re.search(r'\*\*Keywords:\*\* (.*)', src).group(1).strip()
body = src[src.index('> "The use of tablets'):]
meth = open(f'{G}/methods.md').read()

t = pd.read_csv(f'{FIG}/Table1_events.csv').sort_values('year', ascending=False)
def cell(e, q, mq):
    s = f'{e:.2f} ({q:.3f})'.replace('-', '−'); return s + ('\\,m' if pd.notna(mq) and mq < 0.05 else '')
rows = []
for r in t.rename(columns={'vae_power_at_Puzris-Dagan': 'pv', 'dino_power_at_Puzris-Dagan': 'pd_'}).itertuples():
    b = r.event.startswith(('Urukagina', 'Puzriš'))
    cells = [r.event, r.type, f'{r.n_before:,} / {r.n_after:,}', cell(r.vae_excess, r.vae_q, r.vae_museum_q),
             cell(r.dino_excess, r.dino_q, r.dino_museum_q), f"{r.pv:.0%} / {r.pd_:.0%}".replace('%', '\\%')]
    rows.append(' & '.join((f'\\textbf{{{c}}}' if b else c) for c in cells) + ' \\\\')
tab = r'''```{=latex}
\begin{table*}[tbp]
\centering
\caption{\textbf{Ten political turning points and one test.} Events fixed before the test, in date order, typed by what they did to the institution that wrote the tablets. n, dated archival tablets in the 20 years before and from the event at the same sites and document types. Excess, change in form beyond its median under the null, in robust SD units, with Benjamini-Hochberg q across the ten events; m, significant (q $<$ 0.05) when the comparison is also stratified by holding museum. Power, the chance of detecting a change of the size observed at the foundation of Puzriš-Dagan. Bold rows change under every test.}
\label{tab:events}
\begin{tabular}{llrlll}
\toprule
Event & Type & n before / after & VAE excess (q) & DINOv2 excess (q) & Power, VAE / DINOv2 \\
\midrule
''' + '\n'.join(rows) + r'''
\bottomrule
\end{tabular}
\end{table*}
```
'''
body = body.replace('TABLE1', tab)
body = body.replace('# Conclusion and Discussion', '# Discussion')  # PNAS section name
ack = open(f'{H}/ack.tex').read()
md = body + '\n' + meth + '\n\n```{=latex}\n' + ack + '\n```\n\n# References {.unnumbered}\n\n::: {#refs}\n:::\n'
md = re.sub(r'\]\(FIGDIR/(\w+)\.png\)', r'](\1.pdf)', md)
md = md.replace('Table 1', 'Table~1') if False else md
open(f'{B}/body.md', 'w').write(md)
meta = {'title': title, 'significance': sig, 'abstract': abst, 'keywords': kw}
args = ['pandoc', f'{B}/body.md', '-f', 'markdown', '-t', 'latex', '--citeproc', '--csl', f'{H}/pnas.csl', '--template', f'{H}/template.tex', '-o', f'{B}/main.tex']
args += sum([['--bibliography', b] for b in BIB], []) + sum([['-V', f'{k}={v}'] for k, v in meta.items()], [])
r = subprocess.run(args, capture_output=True, text=True); print(r.stderr[-1500:])
tex = open(f'{B}/main.tex').read()
# full-width figures in a two-column layout
tex = tex.replace('\\begin{figure}', '\\begin{figure*}[tbp]').replace('\\end{figure}', '\\end{figure*}')
tex = re.sub(r'\\includegraphics(\[[^\]]*\])?\{', r'\\includegraphics[width=\\textwidth]{', tex)
# PNAS drop cap on the first word of the introduction
tex = re.sub(r'(\\section\{Introduction\}\\label\{introduction\}\n\n)(\w)(\w*)', lambda m: m.group(1) + '\\dropcap{' + m.group(2) + '}' + m.group(3), tex, count=1)
open(f'{B}/main.tex', 'w').write(tex)
r = subprocess.run([TECTONIC, '-X', 'compile', 'main.tex'], cwd=B, capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-3000:])
if os.path.exists(f'{B}/main.pdf'):
    dst = f'{OUT}/ShapingHistory_version{V}_PNAS_layout_17dec.pdf'; shutil.copy(f'{B}/main.pdf', dst); print('->', dst)
