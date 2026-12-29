#!/bin/bash
# Whole pipeline, in order. Each step stops on a failed check (set -e). Long steps: 02a (eBL harvest, ~1 h),
# 04b (BabyLemmatizer on CPU, ~3 h). See README.md for inputs and environments.
set -e
cd "$(dirname "$0")/scripts"
PY=${ST_PY:-python}
$PY 01_corpus.py
$PY 02a_harvest_ebl.py words
$PY 02a_harvest_ebl.py fragments
$PY 02b_oracc_tokens.py
$PY 02c_cdli_atf.py
$PY 02d_epsd2_gold.py
$PY 02e_ebl_tokens.py
$PY 02f_oare_tokens.py
$PY 03_dictionaries.py
$PY 04a_bl_inputs.py main
$PY 04a_bl_inputs.py ebl
$PY 04c_bl_validation.py prepare
./04b_run_bl.sh
ST_BL_DIR=${ST_WORK:-/home/user/st_work}/bl/val ./04b_run_bl.sh
$PY 04c_bl_validation.py score
grep -q "ALL DONE" ${ST_WORK:-/home/user/st_work}/bl/in/run.log
$PY 05_tokens.py
$PY 06_lexicon.py
$PY 07_text_features.py
$PY 08_topics.py
$PY 09_shape_text_association.py
$PY 09b_keywords.py
$PY 10_predictive_models.py
$PY 11_chronology_politics.py
$PY 13_period_keywords.py
$PY 14_mask_canvases.py   # needs Zenodo 12787746 images_b_w_tablets.zip unzipped in $DL/masks and opencv-python-headless
$PY 15_period_figures.py
for p in links growth events sim; do $PY 16_b1_checks.py $p; done
for p in events growth; do $PY 16b_b1_followup.py $p; done
for p in events sites; do $PY 16c_b1_confirm.py $p; done
$PY 17_b1_figure.py
$PY 12_report.py
$PY -m pytest -q ../tests
