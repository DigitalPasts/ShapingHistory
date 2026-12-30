"""Read period and genre from a model's numbers, with classifiers fitted on the training set and scored on the validation set.
Classifiers and scores are the ones used for the project's VAE, so the two models can be compared. No test tablet is read.

    python score.py score --run ../runs/published_224      writes validation_scores.csv, per-class scores and confusion matrices
    python score.py compare                                table of all runs, ../results/validation_scores.csv, and the two decisions
"""
import argparse
import glob
import json
import os
import shutil
import warnings
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, recall_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from tablets import ROOT, table

warnings.filterwarnings('ignore', category=FutureWarning)
VAE_NUMBERS = 24      # the chosen VAE has 24 numbers; DINOv2 is also scored after reduction to 24


def classifiers():
    return {'logistic regression': make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, class_weight='balanced')),
            'boosted trees': HistGradientBoostingClassifier(max_iter=200, learning_rate=.1, max_leaf_nodes=15, min_samples_leaf=30,
                                                            l2_regularization=1, class_weight='balanced', early_stopping=False, random_state=0)}


def measures(task, v, q, period, genre, t):
    r = dict(tablets=len(v), accuracy=accuracy_score(v, q), balanced_accuracy=balanced_accuracy_score(v, q), macro_f1=f1_score(v, q, average='macro'))
    if task == 'period':
        k = genre == 'Administrative'
        if k.any(): r['balanced_accuracy_administrative_only'] = balanced_accuracy_score(v[k], q[k])
    else:      # inside each period with at least two genres of 100 tablets (training and validation together: 80)
        n = t.groupby(['period_class', 'genre_class']).size(); n = n[n >= 80]; big = n.groupby('period_class').size(); inside = []
        for p in big[big > 1].index:
            k = (period == p) & np.isin(v, n[p].index)
            if k.any(): inside.append(np.mean([(q[k & (v == g)] == g).mean() for g in n[p].index if (k & (v == g)).any()]))
        r['balanced_accuracy_inside_periods'] = np.mean(inside)
    return r


def score(run):
    t = table().set_index('id'); t = t[t.split.isin(['train', 'val'])]
    z = np.load(run + '/features.npz'); ids, split, F = z['ids'], z['split'], z['features'].astype(np.float32)
    small = make_pipeline(StandardScaler(), PCA(VAE_NUMBERS, random_state=0)).fit(F[split == 'train']).transform(F)
    rows, per = [], []

    def add(task, name, numbers, v, q, idv):
        rows.append(dict(task=task, classifier=name, numbers=numbers, **measures(task, v, q, t.period_class.reindex(idv).to_numpy(object), t.genre_class.reindex(idv).to_numpy(object), t)))
        c = np.unique(v); per.append(pd.DataFrame(dict(task=task, classifier=name, numbers=numbers, label=c, recall=recall_score(v, q, labels=c, average=None))))
        if numbers == F.shape[1]: pd.crosstab(pd.Series(v, name='label'), pd.Series(q, name='predicted')).to_csv(f"{run}/confusion_{task}_{name.replace(' ', '_').replace(chr(39), '')}.csv")

    for task in ('period', 'genre'):
        y = t[task + '_class'].reindex(ids).to_numpy(object); has = pd.notna(y)
        A, B = has & (split == 'train'), has & (split == 'val')
        for X in (F, small):
            for name, clf in classifiers().items():
                q = clf.fit(X[A], y[A].astype(str)).predict(X[B]); add(task, name, X.shape[1], y[B].astype(str), q, ids[B])
                print(task, name, X.shape[1], round(rows[-1]['balanced_accuracy'], 3), flush=True)
        s = json.load(open(run + '/settings.json')) if os.path.exists(run + '/settings.json') else {}
        if s.get('task') == task: add(task, "the model's own layer", F.shape[1], y[B].astype(str), np.array(s['classes'])[z['logits'][B].argmax(1)], ids[B])
    pd.concat(per).round(4).to_csv(run + '/validation_per_class.csv', index=False)
    r = pd.DataFrame(rows).round(4); r.to_csv(run + '/validation_scores.csv', index=False); print(run, r.to_string(), sep='\n')


def mean_score(r):
    """Average of period and genre balanced accuracy, the better classifier for each: the rule used to choose the VAE."""
    return r[(r.numbers == r.numbers.max()) & r.classifier.isin(list(classifiers()))].groupby('task').balanced_accuracy.max().mean()


def compare():
    R = f'{ROOT}/results'; os.makedirs(R, exist_ok=True); all_, m = [], {}
    for f in sorted(glob.glob(f'{ROOT}/runs/*/validation_scores.csv')):
        run = f.split(os.sep)[-2]; r = pd.read_csv(f); all_.append(r.assign(run=run)); m[run] = mean_score(r)
        os.makedirs(f'{R}/{run}', exist_ok=True)
        for g in glob.glob(os.path.dirname(f) + '/*.csv') + glob.glob(os.path.dirname(f) + '/settings.json'): shutil.copy(g, f'{R}/{run}/')
    pd.concat(all_).to_csv(f'{R}/validation_scores.csv', index=False)
    print('Average balanced accuracy of period and genre:'); print(pd.Series(m).round(4).to_string())
    if {'published_224', 'published_448'} <= set(m):
        print('Decision 1, size of the published model:', 448 if m['published_448'] > m['published_224'] else 224)
    ad = [v for k, v in m.items() if k in ('adapted_s0', 'adapted_s1', 'adapted_s2')]
    if ad and 'published_224' in m:
        print('Decision 2, adapted (average of', len(ad), 'runs) against published, both at 224:', round(np.mean(ad) - m['published_224'], 4), '- below zero means: stop adapting')


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('what', choices=['score', 'compare']); p.add_argument('--run'); a = p.parse_args()
    score(a.run.rstrip('/')) if a.what == 'score' else compare()
