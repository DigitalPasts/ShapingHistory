# Shape and text topics (experiment started 28 Dec 2026)

Question: do measurable features of a tablet's silhouette (12 VAE dimensions, 12 silhouette measures) go with what its
text is about, beyond what period, place, genre, length and damage already explain? Which topics travel with which shapes,
and how does this sit in time, around the turning points and against the political (centralization) scores?

This is a separate attempt from the paper. It reuses only the data package of 22 Dec 2026 (silhouette features, catalogue,
companion databases, dates, centralization codebook, turning points).

## Pipeline (`run_all.sh`)

| Step | Script | Output (WORK = data folder, not in git; `results/` and `figures/` are in git) |
|---|---|---|
| 1 | `01_corpus.py` | all 92,876 tablets with VAE vectors + catalogue, geometry, damage, dates -> `corpus.parquet` |
| 2a | `02a_harvest_ebl.py` | eBL public API: fragments of the corpus (42,796 eBL numbers) and all 22.5k dictionary entries (CDA) |
| 2b | `02b_oracc_tokens.py` | Oracc JSON (oracc-parser Zenodo 10.5281/zenodo.20625379): words, lemmas, guide words |
| 2c | `02c_cdli_atf.py` | CDLI ATF dump (cdli-gh/data `cdliatf_unblocked.atf`): lines and English translations |
| 2d | `02d_epsd2_gold.py` | Oracc/ePSD2 lemmatizations kept in the BabyLemmatizer model data; lemma -> guide word tables |
| 2e | `02e_ebl_tokens.py` | eBL words with their dictionary lemma |
| 2f | `02f_oare_tokens.py` | Old Assyrian transliterations from OARE (specialised DB; private) |
| 3 | `03_dictionaries.py` | eBL dictionary (CDA meanings, guide words) and Leipzig Akkadian Dictionary (domains), linked |
| 4a/4b | `04a_bl_inputs.py`, `04b_run_bl.sh` | BabyLemmatizer 2.2 (Sahala) on every text without existing lemmas |
| 5 | `05_tokens.py` | one source per tablet: eBL lemmas > Oracc lemmas > ePSD2 lemmas > BabyLemmatizer on OARE > eBL > Oracc > CDLI |
| 6 | `06_lexicon.py` | each lemma -> English concept and one of 26 semantic domains (LAD > `06_gloss_overrides.csv` > WordNet) |
| 7 | `07_text_features.py` | per tablet: concept bag, domain shares, name/number shares; fallback tier from translations |
| 8 | `08_topics.py` | NMF topics (K by stability) and their check against CDLI genre/subgenre, BDTNS, Archibab, OARE types |
| 9 | `09_shape_text_association.py` | partial correlations shape x topics/domains with permutation nulls; CCA; topic clusters by shape profile |
| 10 | `10_predictive_models.py` | logistic regression (controls vs controls + shape), naive Bayes within period, reverse ridge |
| 11 | `11_chronology_politics.py` | period-by-period and dated-within-period views with turning points; coupling vs centralization |

Every step stops on a failed check (`_cfg.check`, logged to `WORK/checks_<step>.jsonl`), writes its data, and draws a
check figure. `WORK/manifest.json` records row counts and the md5 of downloaded inputs. Unit tests: `pytest tests`.

## Environments
- Analysis: Python 3.11, pandas, numpy, scipy, scikit-learn, statsmodels, matplotlib, pyarrow, requests, nltk (+ WordNet 3.0 data).
- BabyLemmatizer: Python 3.9 venv with OpenNMT-py 3.2.0 and numpy<2; github.com/asahala/BabyLemmatizer with the six pretrained
  models from Hugging Face (asahala/BabyLemmatizer-Sumerian, -Neo-Assyrian, -Middle-Assyrian, -Babylonian-1st, -Babylonian-2nd).
  CPU run with `-batch_size 256` passed to OpenNMT (env `BL_EXTRA`; one-line patch in `model_api.py`, outputs unchanged).
- Paths: `ST_PKG` (data package), `ST_DL` (downloads), `ST_WORK`, `ST_BL`, `ST_ONMT`.

## Licences and privacy
OARE transliterations, Archibab tables and LAD data are not redistributed: they stay in WORK. `results/` holds only
aggregated tables (topic word lists, coefficients, counts).
