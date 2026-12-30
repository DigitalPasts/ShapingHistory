# Training DINOv2 on the tablet silhouettes

This folder has everything needed to run the DINOv2 part of *Shaping History*: the silhouettes, the labels, the code and these instructions.
If you work with Claude Code, start it in this repository and say: *"Read dinov2/CLAUDE.md and dinov2/README.md, then set up and run the first stage."*

## The question
How much can be read about a tablet's **period** and **genre** from its shape alone, and how much is lost by using a model we can interpret?
A VAE (interpretable, trained separately by ShG's team) is compared with DINOv2 (stronger, not interpretable). Both see the same pictures,
the same split and the same two classifiers. For that comparison to hold, the choices below are fixed; please ask before changing one.

## Data (`data/`)

| File | Content |
|---|---|
| `silhouettes_part1of4.zip` to `part4of4.zip` | 67,194 silhouettes, one PNG per tablet, named by CDLI number; 512 x 512, white on black. Six views as a fat cross, 8 pixels apart |
| `tablets.csv.gz` | One row per tablet: `id` (CDLI number), `file`, `split`, `group`, `period_class`, `genre_class` |
| `views.csv.gz` | Position and size of each view in the PNG (x, y, width, height), needed to redraw a tablet with thicker or thinner edges |

| `split` | Tablets | With a genre | Use |
|---|---|---|---|
| `train` | 46,652 | 40,928 | Fit the models |
| `val` | 6,667 | 5,848 | Choose settings, compare |
| `test` | 13,324 | not given | **Closed.** Opened once, at the end, for both models |
| `test_only` | 481 | not given | Tablets without a period, or from very small periods; predictions at the end |
| `excluded_modern_fake` | 70 | | Not used |

- There are 19 period and 10 genre classes, each with at least 100 tablets. One split serves both tasks.
- Period and genre are the project's final labels: CDLI's, corrected from specialised databases. An empty genre means none, or more than one.
- **Test labels are left out on purpose.** Please don't fill them in from CDLI, and don't look at results on test tablets.
- `group` ties almost identical silhouettes together; a group is never spread over two sets.
- Use only these images, not the ones of 2024 on Zenodo and not the output of notebooks 3 to 4.1 in this repository. Those have another split, other labels and uneven photo layout.

## Setting up
You need Python 3.10 or later, about 10 GB of free disk space and, realistically, an NVIDIA GPU. The scripts also start on a Mac or a CPU, but slowly.

```bash
git clone https://github.com/DigitalPasts/ShapingHistory.git
cd ShapingHistory/dinov2
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # for a GPU, install the torch build that fits your CUDA version first (pytorch.org)
cd code
python tablets.py                      # checks the data and unpacks it once into dinov2/cache/ (2.2 GB)
```
The published DINOv2 weights (ViT-B/14, Apache 2.0) are downloaded from Hugging Face at first use (about 350 MB).

Quick check that everything runs, on a few tablets and in a separate folder:
`python finetune.py --task genre --epochs 1 --limit 64 --batch 16 --out /tmp/check`

## The runs
Run the stages in this order, from `dinov2/code/`. Finished steps are skipped, so a stage can be started again after a stop.

| Stage | Command | What it does |
|---|---|---|
| 1. Published model | `bash run.sh published` | Scores the published DINOv2 at 224 and 448 pixels; repeats the better size with obverse and reverse only (no thickness) |
| 2. Trial | `bash run.sh trial` | One epoch of further training without labels; shows whether it works and how long it takes |
| **Stop** | | **Send ShG the trial's scores, times and proposed settings, and wait for a yes** |
| 3. Adapted model | `bash run.sh adapt` | 3 runs (seeds 0, 1, 2) without labels, with the settings fixed after the trial |
| 4. With labels | `bash run.sh finetune` | 6 runs: fine-tuned on period and on genre, 3 seeds each |
| **Stop** | | **Send the results. ShG decides when the test set is opened** |

Settings agreed after the trial are passed like this: `EXTRA="--epochs 5 --lr 1e-4" bash run.sh adapt`.
If the GPU runs out of memory, add `--batch 32` in `EXTRA` and tell us, since it changes the training.

### Settings

| | Adapted, without labels (`adapt.py`) | With labels (`finetune.py`) |
|---|---|---|
| Starts from | Published ViT-B/14 | Published ViT-B/14 |
| What is trained | LoRA layers of rank 8 on the attention; the rest is frozen | The whole network and a new linear layer |
| Loss | DINO self-distillation on the class token, plus KoLeo x 0.1 | Cross-entropy, rare classes weighted up |
| Optimizer | AdamW, learning rate 1e-4 (new layers 5e-4), batch 64 | AdamW, learning rate 1e-5 (new layer 1e-3), batch 64 |
| Length | Fixed: 5 epochs | Up to 10 epochs; stops after 3 without a better validation loss |
| Status | **Starting values**, to be fixed after the trial | Fixed; correct only if the trial shows a problem |

- **Image:** 224 x 224, except the published model, which is also scored at 448.
- **Thickness:** in training, the edge views are made up to 20% thinner or thicker at random, because thickness measured on photographs is unreliable by about that much. Validation tablets are never changed.
- **No mirroring, stretching, colour change or blur.** Proportions and the two sides are the subject of the study.
- **Numbers per tablet:** 1,536: the class token (768) and the average of the patches (768).

`adapt.py` is our own light version for one GPU, not Meta's training code. It leaves out DINOv2's patch loss (iBOT).

### Two decisions made on the validation set
`python score.py compare` prints both.
1. **Size of the published model:** 224 or 448, whichever has the higher average of period and genre balanced accuracy.
2. **Is adapting worth it?** If the adapted model scores below the published one at the same size (224), stop adapting. The published model then takes its place in the comparison. If 448 pixels beats the adapted model, tell ShG; that case is not settled.

## Scores
`score.py` fits logistic regression and boosted trees on the training tablets and scores the validation tablets. For each task the better classifier counts.
- **Period:** balanced accuracy over 19 periods, and among administrative tablets only.
- **Genre:** balanced accuracy over 10 genres, and **inside each period**. The second is the one to quote, because knowing the period alone already says a lot about genre (Ur III tablets are 96% administrative).
- Also written: accuracy, macro F1, recall per class, confusion matrices, and the same scores after reduction to 24 numbers, as many as the VAE has.

Guessing gives 5% for period and 10% for genre. The boosted trees on 1,536 numbers are slow: they add 200 rounds of trees, and a round took about 5 seconds on two CPU cores in our test. That is roughly a quarter of an hour per fit, less with more cores.

## What to send back
1. **By pull request:** the folder `results/`, which `score.py compare` fills with scores, settings and training logs, and a few lines in `results/NOTES.md`: machine, times, anything changed, anything odd.
2. **As files to ShG, not in git:** from `runs/`, each `features.npz`, and `best.pt` of every run. They are needed to open the test set later.

## Files in `code/`
`tablets.py` data and pictures · `model.py` DINOv2 and LoRA · `embed.py` tablets to numbers · `score.py` classifiers and scores · `adapt.py` training without labels · `finetune.py` training with labels · `run.sh` the stages

## Sources
[Oquab et al. 2023, DINOv2](https://arxiv.org/abs/2304.07193) · [Khanna et al., ExPLoRA](https://arxiv.org/abs/2406.10973), the model for adapting DINOv2 with LoRA · 2024 paper of this project: [arXiv 2406.04039](https://arxiv.org/abs/2406.04039)
