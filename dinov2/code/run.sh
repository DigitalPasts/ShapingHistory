#!/bin/bash
# The DINOv2 runs of the protocol, one stage at a time. Finished steps are skipped, so a stage can be started again after a stop.
#   bash run.sh published    published model at 224 and 448 px, and obverse and reverse only
#   bash run.sh trial        one epoch of adaptation, to see whether it works and how long it takes      -> then report to ShG
#   bash run.sh adapt        3 adaptation runs      (EXTRA="--epochs 5 --lr 1e-4 ..." = the settings fixed after the trial)
#   bash run.sh finetune     6 runs with labels: period and genre, 3 each
set -euo pipefail
cd "$(dirname "$0")"; PY=${PYTHON:-python}; R=../runs; EXTRA=${EXTRA:-}; LIMIT=${LIMIT:+--limit $LIMIT}; W="--workers ${WORKERS:-8}"
[ -f "${DINO_CACHE:-../cache}/bits.npy" ] || "$PY" tablets.py
read_out() {   # name, model, more options of embed.py
  [ -f "$R/$1/features.npz" ] || "$PY" embed.py --model "$2" --out "$R/$1" $W $LIMIT "${@:3}"
  [ -f "$R/$1/validation_scores.csv" ] || "$PY" score.py score --run "$R/$1"
}
finished() { [ -f "$R/$1/done" ]; }
case "${1:-}" in
  published)
    read_out published_224 published --size 224; read_out published_448 published --size 448 --batch 32
    BEST=$("$PY" score.py compare | sed -n 's/^Decision 1.*: //p')
    read_out "published_${BEST}_faces" published --size "$BEST" --batch 32 --faces-only ;;
  trial)
    finished adapted_s0_trial || "$PY" adapt.py --seed 0 --epochs 1 --tag trial $W $LIMIT $EXTRA
    read_out adapted_s0_trial "$R/adapted_s0_trial" ;;
  adapt)
    for s in 0 1 2; do finished adapted_s$s || "$PY" adapt.py --seed $s $W $LIMIT $EXTRA; read_out adapted_s$s "$R/adapted_s$s"; done ;;
  finetune)
    for t in period genre; do for s in 0 1 2; do finished ${t}_s$s || "$PY" finetune.py --task $t --seed $s $W $LIMIT $EXTRA; read_out ${t}_s$s "$R/${t}_s$s"; done; done ;;
  *) sed -n '2,6p' "$0"; exit 1 ;;
esac
"$PY" score.py compare
