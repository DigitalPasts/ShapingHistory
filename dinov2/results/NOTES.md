# DINOv2: notes on adaptation seed 0 and the label runs (30 December 2026)

The earlier stages (published model, one-epoch trial) are in `trial_report.md`.
All scores are on the validation set. "Better classifier" means the better of logistic regression and boosted trees on all 1,536 numbers, chosen per run and score.

## Label runs, compared with published_224

**Result:** training with labels helps with period. For genre the gain is small and differs between seeds.

### Trained on period

| Score on period | published_224 | Seed 0 | Seed 1 | Seed 2 | Average |
|---|---|---|---|---|---|
| Balanced accuracy, better classifier | 48.5% | 48.4% | 52.8% | 52.4% | **51.2%** |
| Same, administrative tablets only | 47.0% | 46.3% | 51.3% | 49.4% | **49.0%** |
| Macro F1, better classifier | 43.5% | 48.9% | 53.7% | 53.9% | **52.2%** |
| Balanced accuracy, better classifier on 24 numbers | 44.4% | 55.7% | 60.6% | 57.7% | **58.0%** |
| Balanced accuracy, the model's own layer | | 53.4% | 55.4% | 55.5% | **54.8%** |

### Trained on genre

| Score on genre | published_224 | Seed 0 | Seed 1 | Seed 2 | Average |
|---|---|---|---|---|---|
| Balanced accuracy, better classifier | 30.5% | 30.8% | 34.1% | 33.5% | **32.8%** |
| **Inside each period**, better classifier | 37.0% | 34.8% | 39.6% | 39.0% | **37.8%** |
| Macro F1, better classifier | 27.5% | 26.5% | 30.7% | 30.3% | **29.1%** |
| Balanced accuracy, better classifier on 24 numbers | 28.4% | 31.9% | 35.7% | 36.8% | **34.8%** |
| Balanced accuracy, the model's own layer | | 29.5% | 34.1% | 31.2% | **31.6%** |

### The other task (better classifier)

| | published_224 | Seed 0 | Seed 1 | Seed 2 | Average |
|---|---|---|---|---|---|
| Trained on period, scored on genre | 30.5% | 33.2% | 35.0% | 34.3% | **34.2%** |
| Trained on period, scored on genre inside each period | 37.0% | 40.3% | 40.9% | 40.0% | **40.4%** |
| Trained on genre, scored on period | 48.5% | 38.2% | 46.9% | 48.8% | **44.6%** |

### How to read these

- **Uncertainty:** the standard error of one score on this validation set is about 1.6 points for period and 0.9 for genre, and the seeds differ by up to about 4 points. The 2.7-point period gain in the first row is therefore not certain by itself. Macro F1, the 24 numbers and the model's own layer are higher in all three seeds.
- **Balanced accuracy is not the whole picture:** the model's own layer and the 24 numbers do better on rare periods but get fewer tablets right overall. Accuracy on period is 55.1% for the own layer and 56.1% for logistic regression on 24 numbers, against 68.9% for boosted trees on 1,536 numbers (published_224: 65.5%).
- **Genre:** the runs trained on period score higher on genre than the runs trained on genre itself, also inside each period.
- **Historiography** is never recognised on 1,536 numbers, neither by published_224 nor by the runs trained on genre.
- The classifiers in `score.py` are fitted on training tablets that the fine-tuned network has already learned from. This may hold back their scores on 1,536 numbers; we have not tested it.

## Adaptation without labels, seed 0

Five epochs, learning rate 1e-4, batch 64. It scored below the 38.5% limit, so adaptation stopped after seed 0, as agreed.

| Balanced accuracy, better classifier | published_224 | adapted_s0 | published_448 | adapted_s0_448 |
|---|---|---|---|---|
| Period | 48.5% | 39.7% | 49.9% | 43.7% |
| Genre | 30.5% | 27.6% | 31.6% | 28.0% |
| Genre inside each period | 37.0% | 35.2% | 39.0% | 36.2% |
| **Average of period and genre** | **39.5%** | **33.7%** | **40.7%** | **35.9%** |

The losses fell normally (validation 8.17 to 8.05) and there was no collapse (feature spread 0.84). `adapted_s0_448` is the same model read at 448 pixels, so it has no log or settings of its own.

The published model at 448 pixels meets the VAE, as decided by ShG.

## Machine and times

RTX 4090 (24 GB), i9-13900K, 64 GB RAM, Windows 11, Python 3.12, PyTorch 2.16 (CUDA 13.2), timm 1.0.32, scikit-learn 1.10.

| | Time |
|---|---|
| Adaptation seed 0, 5 epochs | 27 minutes |
| One epoch with period labels / genre labels | about 93 / 82 seconds; the first epoch is slower |
| All six label runs with scoring | 1 hour 33 minutes |

| Run | Epochs | Best epoch | Best validation loss |
|---|---|---|---|
| period_s0 / s1 / s2 | 9 / 7 / 10 | 6 / 4 / 7 | 1.526 / 1.373 / 1.449 |
| genre_s0 / s1 / s2 | 10 / 8 / 6 | 7 / 5 / 3 | 2.049 / 1.850 / 1.908 |

## Changed or odd

- **Code:** one line. `tablets.py` now has `del out` before `os.replace`, so that unpacking works on Windows. The unpacked file is identical to the one used for all runs.
- **Settings:** the label runs used the fixed settings, without `EXTRA`. No run failed or was repeated.
- **Order:** each label run was scored on the CPU (12 threads) while the next one trained, with the same commands as `run.sh`. `run.sh finetune` was run at the end and found nothing missing.
- **Logistic regression** often stops at its limit of 500 iterations before it has settled. Left as it is, to match the VAE.
- **Test set:** closed. No test tablet was encoded or scored.
- `features.npz` and `best.pt` of every run are kept on the training machine.
