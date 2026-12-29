"""Step 10. Prediction tests (logistic regression and naive Bayes, as ShG proposed).
Task: predict a tablet's dominant text topic.
  M0 controls only (site x genre fixed effects - nest period -, log words, damage, views)
  M1 M0 + VAE (12)    M2 M0 + silhouette measures (12)    M3 M0 + both
Multinomial logistic regression (L2, C=1), 5-fold stratified CV; metrics: log-loss, macro one-vs-rest AUC, and per-topic
AUC gain M3 - M0. Null for the gain: shape rows permuted within period x genre (N_PERM).
Naive Bayes: Gaussian NB on shape only, fitted within each period, vs that period's topic base rates (log-loss gain).
Also the reverse: ridge regression of each shape feature on controls vs controls + topic weights (CV R^2 gain).
Writes RES/10_*.csv and figures 10_auc_gain_by_topic.png, 10_nb_by_period.png, 10_reverse_r2.png."""
import os, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression, RidgeCV
from sklearn.naive_bayes import GaussianNB
from sklearn.model_selection import StratifiedKFold, KFold, cross_val_predict
from sklearn.metrics import log_loss, roc_auc_score
from _cfg import *; from _design import *
reset_checks()
N_JOBS = int(os.environ.get('ST_JOBS', 3)); N_PERM = int(os.environ.get('ST_NPERM_PRED', 5)); rng = np.random.default_rng(SEED)
d = load(require_geom=True); TOP = topic_cols(d)
y = d[TOP].values.argmax(1); keep = pd.Series(y).map(pd.Series(y).value_counts()) >= 50; d, y = d[keep.values].reset_index(drop=True), y[keep.values]
classes = np.unique(y)
C = controls(d); Sv, _, _ = shape_matrix(d, 'vae'); Sg, _, _ = shape_matrix(d, 'geom')
skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
def cvp(X):
    return cross_val_predict(LogisticRegression(C=1.0, max_iter=600), X, y, cv=skf, method='predict_proba', n_jobs=N_JOBS)
def scores(P):
    Y1 = (y[:, None] == classes[None]).astype(int)
    auc = [roc_auc_score(Y1[:, k], P[:, k]) for k in range(len(classes))]
    return log_loss(y, P, labels=classes), np.mean(auc), np.array(auc)
def perm_within(strata):
    out = np.arange(len(d))
    for s, g in pd.Series(np.arange(len(d))).groupby(strata.values): out[g.values] = rng.permutation(g.values)
    return out
res = {}
for name, X in [('M0 controls', C), ('M1 +VAE', np.column_stack([C, Sv])), ('M2 +measures', np.column_stack([C, Sg])), ('M3 +VAE+measures', np.column_stack([C, Sv, Sg]))]:
    P = cvp(X); res[name] = scores(P); print(name, round(res[name][0], 4), round(res[name][1], 4), flush=True)
nulls = []
for p in range(N_PERM):
    pi = perm_within(d.strata); P = cvp(np.column_stack([C, Sv[pi], Sg[pi]])); nulls.append(scores(P)); print('perm', p, round(nulls[-1][1], 4), flush=True)
M = pd.DataFrame([dict(model=k, logloss=v[0], macro_auc=v[1]) for k, v in res.items()])
M['null_macro_auc_95'] = np.quantile([n[1] for n in nulls], .95); M['null_logloss_05'] = np.quantile([n[0] for n in nulls], .05)
M.to_csv(f'{RES}/10_logistic_models.csv', index=False); print(M)
gain = res['M3 +VAE+measures'][2] - res['M0 controls'][2]; ngain = np.array([n[2] for n in nulls]) - res['M0 controls'][2]
G = pd.DataFrame(dict(topic=[TOP[k] for k in classes], n=[(y == k).sum() for k in classes], auc_M0=res['M0 controls'][2], auc_M3=res['M3 +VAE+measures'][2],
                      gain=gain, null95=np.quantile(ngain, .95, axis=0), p=(np.sum(ngain >= gain, 0) + 1) / (N_PERM + 1))).sort_values('gain', ascending=False)
G.to_csv(f'{RES}/10_auc_gain_by_topic.csv', index=False)
check(res['M0 controls'][1] > 0.6, 'controls alone predict topics (macro AUC > 0.6)', auc=round(res['M0 controls'][1], 3))
fig, ax = plt.subplots(figsize=(7, .28 * len(G) + 1.5)); yy = np.arange(len(G))[::-1]
ax.barh(yy, G.gain, color=np.where(G.gain > G.null95, PAL[0], GREY)); ax.scatter(G.null95, yy, marker='|', c='k', s=60, label='95% permutation null')
ax.set_yticks(yy); ax.set_yticklabels(G.topic, fontsize=7); ax.set_xlabel('AUC gain from shape (VAE + measures) over controls'); ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig(f'{FIG}/10_auc_gain_by_topic.png', dpi=130)
# Naive Bayes within period
nb = []
for per, g in d.groupby('period'):
    yy_ = y[g.index]; vc = pd.Series(yy_).value_counts(); ok = pd.Series(yy_).map(vc).values >= 10
    if ok.sum() < 200 or len(vc[vc >= 10]) < 2: continue
    gi = g.index[ok]; yk = y[gi]; X = np.column_stack([Sv[gi], Sg[gi]]); cl = np.unique(yk)
    cvk = StratifiedKFold(5, shuffle=True, random_state=SEED)
    P = cross_val_predict(GaussianNB(), X, yk, cv=cvk, method='predict_proba')
    PL = cross_val_predict(LogisticRegression(C=1.0, max_iter=600), X, yk, cv=cvk, method='predict_proba')
    base = np.tile(pd.Series(yk).value_counts(normalize=True).reindex(cl).values, (len(yk), 1))
    nb.append(dict(period=per, n=len(yk), topics=len(cl), logloss_base=log_loss(yk, base, labels=cl), logloss_nb=log_loss(yk, P, labels=cl),
                   acc_base=float((yk == cl[base.argmax(1)]).mean()), acc_nb=float((yk == cl[P.argmax(1)]).mean()),
                   logloss_logit=log_loss(yk, PL, labels=cl), acc_logit=float((yk == cl[PL.argmax(1)]).mean())))
NB = pd.DataFrame(nb); NB['gain_bits_per_tablet'] = (NB.logloss_base - NB.logloss_nb) / np.log(2); NB['gain_bits_logit'] = (NB.logloss_base - NB.logloss_logit) / np.log(2); NB.to_csv(f'{RES}/10_naive_bayes_by_period.csv', index=False); print(NB)
fig, ax = plt.subplots(figsize=(6.5, .35 * len(NB) + 1.5)); NBs = NB.sort_values('gain_bits_logit'); yy2 = np.arange(len(NBs))
ax.barh(yy2 - .2, NBs.gain_bits_logit, height=.4, color=PAL[0], label='logistic regression'); ax.barh(yy2 + .2, NBs.gain_bits_per_tablet, height=.4, color=PAL[1], label='Gaussian naive Bayes')
ax.set_yticks(yy2); ax.set_yticklabels(NBs.period); ax.axvline(0, c='k', lw=.6); ax.legend(fontsize=7)
ax.set_xlabel('information about the topic from shape alone, within period (bits/tablet over base rates; CV)')
fig.tight_layout(); fig.savefig(f'{FIG}/10_nb_by_period.png', dpi=130)
# reverse: shape feature ~ controls (+ topics)
kf = KFold(5, shuffle=True, random_state=SEED); S, scol, _ = shape_matrix(d); Tw = d[TOP].values; rr = []
for j, col in enumerate(scol):
    a = cross_val_predict(RidgeCV(alphas=[.1, 1, 10, 100]), C, S[:, j], cv=kf); b = cross_val_predict(RidgeCV(alphas=[.1, 1, 10, 100]), np.column_stack([C, Tw]), S[:, j], cv=kf)
    v = S[:, j].var(); rr.append(dict(feature=col, r2_controls=1 - ((S[:, j] - a) ** 2).mean() / v, r2_controls_topics=1 - ((S[:, j] - b) ** 2).mean() / v))
RR = pd.DataFrame(rr); RR['gain'] = RR.r2_controls_topics - RR.r2_controls; RR.to_csv(f'{RES}/10_reverse_r2.csv', index=False); print(RR)
fig, ax = plt.subplots(figsize=(6, 6)); RRs = RR.sort_values('gain'); ax.barh(RRs.feature, RRs.gain, color=PAL[2])
ax.set_xlabel('CV R² gain from topic weights over controls'); fig.tight_layout(); fig.savefig(f'{FIG}/10_reverse_r2.png', dpi=130)
manifest('10_predictive_models', n=len(d), auc_M0=float(res['M0 controls'][1]), auc_M3=float(res['M3 +VAE+measures'][1]))
