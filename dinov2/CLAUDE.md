# Instructions for Claude: DINOv2 training

You are helping a colleague of ShG run the DINOv2 part of a study. Read `README.md` in this folder first: it has the data, the stages, the settings and the
scores. This file has the rules and the working order.

## Rules
1. **The test set is closed.** Never load, encode, score or look up tablets whose `split` is `test` or `test_only`, and never pass `--final-test`, until ShG has said in writing that the test set is open. Don't fetch the missing labels from CDLI or anywhere else.
2. **Run only what is listed:** published model (224, 448, faces only), one trial, 3 adaptation runs, 6 fine-tuning runs. Anything more needs ShG's yes, passed on by the user. Small checks with `--limit` and a separate `--out` folder are fine.
3. **Stop after the trial and after the last stage**, and give the user a short report to send to ShG.
4. **Don't change** the split, the classes, the classifiers in `score.py`, or how pictures are drawn in `tablets.py`. They match the VAE's. If you find a bug there, report it before fixing it.
5. **Never add** mirroring, stretching, colour changes or blur: proportions and sides are the subject of the study.
6. **Don't commit** `cache/`, `runs/` or model weights (they are in `.gitignore`). Results go into `results/` on a new branch, by pull request.
7. Report what happened, including failed runs and any setting that was changed. Don't pick the best seed; give all three.

## Working order
1. **Look at the machine:** GPU and memory (`nvidia-smi`), disk space (10 GB), CPU cores. Tell the user if there is no GPU.
2. **Set up** as in the README, then `cd code && python tablets.py`. It stops with a message if a file is missing or the split has changed.
3. **Check the code on a few tablets** before any long run, in a separate folder:
   `python adapt.py --epochs 1 --limit 256 --batch 32 --out /tmp/check` and `python finetune.py --task genre --epochs 1 --limit 256 --batch 32 --out /tmp/check`.
   The code was tested on a CPU with a few tablets, **not yet on a GPU**, so watch the first GPU run closely.
4. **`bash run.sh published`.** Run long stages in the background with a log, e.g. `nohup bash run.sh published > published.log 2>&1 &`.
5. **`bash run.sh trial`.** Look at `runs/adapted_s0_trial/log.csv`:
   - `train_loss` and `val_loss` should fall;
   - `feature_spread` must stay well above 0. If it drops towards 0, every tablet is getting the same numbers (collapse).

   Compare its scores with `published_224`. If something is wrong, you may try up to two other settings (`--lr`, `--epochs`) with their own `--tag`, always seed 0, and report all of them.
6. **Report and wait.** Give: machine, seconds per epoch, scores of `published_224`, `published_448` and the trial, proposed `--epochs` and `--lr`, and the time all remaining runs would take.
7. After ShG's yes: **`EXTRA="..." bash run.sh adapt`**, then `python score.py compare`. If decision 2 says stop, tell the user, and go on to step 8 only after they agree.
8. **`bash run.sh finetune`** (without the adaptation's `EXTRA`).
9. **Hand over:** `python score.py compare`, write `results/NOTES.md`, open a pull request with `results/`, and remind the user which files go to ShG directly (`features.npz` and `best.pt` of every run).

## Good to know
- `run.sh` reads `PYTHON`, `WORKERS`, `LIMIT`, `EXTRA` and `DINO_CACHE` from the environment.
- Out of memory: lower `--batch`. This changes the training, so use the same value for all runs of a stage and write it down.
- `score.py` runs on the CPU only. The boosted trees on 1,536 numbers take longest.
- The scores to compare are balanced accuracies on the validation set; for genre, `balanced_accuracy_inside_periods`.
- The seed fixes the order of the tablets and the new layers. GPU runs can still differ slightly from each other.
