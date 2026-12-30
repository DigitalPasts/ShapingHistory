# DINOv2: report after the trial (30 December 2026)

**Result:** adaptation runs properly on the GPU, but after one epoch it is no better than the published model.

| Validation, balanced accuracy (better classifier) | published_224 | published_448 | Trial (224) |
|---|---|---|---|
| Period | 48.5% | 49.9% | 46.6% |
| Period, administrative only | 47.0% | 46.7% | 45.1% |
| Genre | 30.5% | 31.6% | 30.6% |
| Genre inside periods | 37.0% | 39.0% | 38.5% |
| Average of period and genre | 39.5% | 40.7% | 38.6% |

- **Uncertainty:** the standard error is about 1.6 points for period and 0.9 for genre, because the smallest classes have only 10 to 14 validation tablets. The differences between these three models are too small to be conclusive.
- **Training:** train loss 8.18, validation loss 8.23, feature spread 0.63, so no collapse. The loss is only just below 8.32, the value for uniform guessing over the 4,096 prototypes, so the model has learned little so far. One epoch can't show whether the loss keeps falling.
- **Obverse and reverse only (448):** period 37.0%, genre 26.4%, genre inside periods 32.7%.
- **Decision 1:** 448 pixels.

**Machine:** RTX 4090 (24 GB), i9-13900K, 64 GB RAM, Windows 11, PyTorch 2.16. Batch 64 fits.

**Time:** 355 seconds per adaptation epoch. Estimate for all remaining runs: about 4 hours.
- Adaptation, 3 runs of 5 epochs: just under 2 hours with scoring.
- Fine-tuning, 6 runs: at most about 2¼ hours with scoring, extrapolated from a short timing run on 6,400 tablets.

**Proposed settings:** your starting values, `--epochs 5 --lr 1e-4`. The trial gives no reason to prefer others, but doesn't show that these will help either.

## Questions for you

1. Do you approve 3 adaptation runs with these settings? Or would you first like a single 5-epoch trial with seed 0 (about 35 minutes)?
2. If 448 pixels also beats the adapted model, which one goes into the comparison with the VAE?

## Problems and deviations

- `tablets.py` fails on Windows at `os.replace`, because `bits.tmp.npy` is still open. I renamed the file by hand; all training and validation images match the originals. Adding `del out` before that line should fix it. No code was changed.
- Logistic regression on 1,536 numbers reached its 500-iteration limit for both tasks in every run. I left this as it is, to match the VAE.
- The 224 and 448 versions ran side by side, and most scoring used 12 CPU threads. The model and training settings are unchanged.

The full scores are in this folder: `validation_scores.csv`, and one subfolder per run.
