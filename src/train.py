"""Model development and evaluation - 15 classes (Legitimate + 14 scam categories).

- Same preprocessing + TF-IDF for all models, one stratified split, fixed seed.
- Models (3): Multinomial Naive Bayes, Linear SVM (probability-calibrated), Random Forest.
- Test sets:  (1) SEEN     - random 20% of the training pool (templates also seen in training -> memorisation only)
              (2) UNSEEN   - messages built only from held-out building blocks (strict generalisation test)
              (3) EXTERNAL - hand-written messages, not made by the generator (57 msgs, reported with 95% bootstrap CIs)
              (4) REAL     - optional, data/raw/real_test_messages.csv if you add real collected SMS
- Model selection: see config.SELECTION_RULE (mean of unseen and external macro-F1; seen-template scores ignored).
- Two-stage reporting: stage 1 = scam vs legitimate, stage 2 = which scam category (on correctly detected scams).
- Calibration: Expected Calibration Error (ECE) + reliability diagram for P(scam) and for the top-class probability.
- Situation-grouped 5-fold cross-validation for the selected model type (mean +/- std).
"""
import json
import sys
import time
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupKFold, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C
from src.preprocess import preprocess


def build_models():
    return {
        "Naive Bayes": MultinomialNB(alpha=0.1),
        "SVM": CalibratedClassifierCV(LinearSVC(C=0.3, class_weight="balanced", random_state=C.RANDOM_STATE), cv=3),
        "Random Forest": RandomForestClassifier(n_estimators=60, max_features="sqrt", min_samples_leaf=2, class_weight="balanced_subsample",
                                                n_jobs=-1, random_state=C.RANDOM_STATE),
    }


# ------------------------------------------------------------------ metrics
def decide(proba):
    """The app's decision rule: scam if P(scam) = 1 - P(Legitimate) >= 0.5, then the most likely scam category."""
    p_scam = 1 - proba[:, 0]
    pred = np.where(p_scam >= 0.5, 1 + proba[:, 1:].argmax(1), 0)
    return pred, p_scam


def scores(y, proba, prefix=""):
    pred, p_scam = decide(proba)
    b, bp = (y > 0).astype(int), (pred > 0).astype(int)
    scam = (b == 1) & (bp == 1)                                         # stage 2 is only judged on detected scams
    top3 = np.argsort(-proba[:, 1:], 1)[:, :3] + 1
    unc = (p_scam >= C.UNCERTAIN_LOW) & (p_scam < C.UNCERTAIN_HIGH)
    out = {"accuracy": accuracy_score(y, pred), "macro_f1": f1_score(y, pred, average="macro", zero_division=0),
           "binary_accuracy": accuracy_score(b, bp), "scam_recall": recall_score(b, bp, zero_division=0),
           "scam_precision": precision_score(b, bp, zero_division=0),
           "false_alarm_rate": float(((bp == 1) & (b == 0)).sum() / max((b == 0).sum(), 1)),
           "category_acc_on_detected": float((pred[scam] == y[scam]).mean()) if scam.any() else np.nan,
           "category_top3_on_detected": float((top3[scam] == y[scam, None]).any(1).mean()) if scam.any() else np.nan,
           "uncertain_share": float(unc.mean()),
           "binary_accuracy_when_confident": float((bp[~unc] == b[~unc]).mean()) if (~unc).any() else np.nan,
           "ece_p_scam": ece(p_scam, b), "ece_top_class": ece(proba.max(1), (proba.argmax(1) == y).astype(int))}
    return {k + prefix: v for k, v in out.items()}


def ece(conf, correct, bins=10):
    """Expected Calibration Error. For P(scam): conf = P(scam), 'correct' = is actually scam (reliability of a probability)."""
    edges = np.linspace(0, 1, bins + 1); idx = np.clip(np.digitize(conf, edges[1:-1]), 0, bins - 1)
    return float(sum(abs(conf[idx == i].mean() - correct[idx == i].mean()) * (idx == i).mean() for i in range(bins) if (idx == i).any()))


def bootstrap_ci(y, proba, n=C.BOOTSTRAP, seed=C.RANDOM_STATE):
    """95% percentile bootstrap CIs - essential for a 57-message test set."""
    rng = np.random.default_rng(seed); keys = ["accuracy", "binary_accuracy", "scam_recall", "false_alarm_rate", "macro_f1"]
    vals = {k: [] for k in keys}
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        if (y[i] == 0).sum() == 0 or (y[i] > 0).sum() == 0:
            continue
        s = scores(y[i], proba[i])
        for k in keys:
            vals[k].append(s[k])
    return {k: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) for k, v in vals.items()}


def situation_of(group_id):
    """template_group_id = c{cid}_s{lang}{idx}_t{lang}{idx} -> situation part, so CV folds never share a situation."""
    return group_id.split("_t")[0]


# ------------------------------------------------------------------ main
def main():
    for d in (C.MODEL_DIR, C.REPORT_DIR, C.FIG_DIR):
        d.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(C.MODEL_DATA_CSV).dropna(subset=["clean"])
    pool, unseen = df[df.split == "train_pool"], df[df.split == "unseen_test"]
    tr, te = train_test_split(pool, test_size=C.TEST_SIZE, stratify=pool[C.CLASS_COL], random_state=C.RANDOM_STATE)
    real_tr = df[df.split == "real_train"]
    real_w = pd.concat([real_tr[real_tr[C.CLASS_COL] > 0]] * C.REAL_SCAM_WEIGHT + [real_tr[real_tr[C.CLASS_COL] == 0]] * C.REAL_HAM_WEIGHT,
                       ignore_index=True)                                         # real training SMS, weighted (v6)
    tr = pd.concat([tr, real_w], ignore_index=True)
    ext = pd.read_csv(C.EXTERNAL_TEST_CSV); ext["clean"] = ext.message.map(preprocess)
    real = None
    if C.REAL_TEST_CSV.exists():
        real = pd.read_csv(C.REAL_TEST_CSV).dropna(subset=["message", C.CLASS_COL])
        real = real if len(real) else None
        if real is not None:
            real["clean"] = real.message.map(preprocess)
    vec = TfidfVectorizer(**C.TFIDF_PARAMS)
    Xtr = vec.fit_transform(tr.clean)
    sets = {"": (vec.transform(te.clean), te[C.CLASS_COL].values), "_unseen": (vec.transform(unseen.clean), unseen[C.CLASS_COL].values),
            "_external": (vec.transform(ext.clean), ext[C.CLASS_COL].values)}
    if real is not None:
        sets["_real"] = (vec.transform(real.clean), real[C.CLASS_COL].values.astype(int))
    print(f"train={Xtr.shape} seen_test={len(te)} unseen_test={len(unseen)} external={len(ext)} real={0 if real is None else len(real)}", flush=True)

    rows, fitted, probas = [], {}, {}
    for name, model in build_models().items():
        t0 = time.time()
        model.fit(Xtr, tr[C.CLASS_COL].values)
        row = dict(model=name, train_seconds=round(time.time() - t0, 1))
        probas[name] = {}
        for suf, (X, y) in sets.items():
            proba = model.predict_proba(X)
            row.update(scores(y, proba, suf)); probas[name][suf] = (y, proba)
        row["f1_unseen_templates"] = row["macro_f1_unseen"]       # column read by the web app
        rows.append(row); fitted[name] = model
        print(name, {k: round(v, 3) for k, v in row.items() if isinstance(v, float) and ("unseen" in k or "external" in k)}, flush=True)

    res = pd.DataFrame(rows)
    res["selection_score"] = (res.macro_f1_unseen + res.macro_f1_external) / 2
    res = res.sort_values("selection_score", ascending=False).reset_index(drop=True)
    res.to_csv(C.METRICS_CSV, index=False)
    best = res.loc[0, "model"]
    print("BEST MODEL:", best, "| rule:", C.SELECTION_RULE)

    # ---- per-class report, external predictions, bootstrap CIs (best model)
    y, P = probas[best]["_unseen"]; p, _ = decide(P)
    rep = pd.DataFrame(classification_report(y, p, labels=range(15), target_names=C.CLASS_NAMES, output_dict=True, zero_division=0)).T
    rep.to_csv(C.REPORT_DIR / "per_class_report_unseen.csv")
    ye, Pe = probas[best]["_external"]; pe, pse = decide(Pe)
    ext.assign(true=[C.CLASS_NAMES[i] for i in ye], predicted=[C.CLASS_NAMES[i] for i in pe], p_scam=pse.round(3),
               confidence=Pe.max(1).round(3), correct=(ye == pe), detected_correctly=((ye > 0) == (pe > 0))
               ).drop(columns="clean").to_csv(C.REPORT_DIR / "external_test_predictions.csv", index=False)
    ci = bootstrap_ci(ye, Pe)
    point = scores(ye, Pe)
    pd.DataFrame([dict(metric=k, value=point[k], ci95_low=lo, ci95_high=hi) for k, (lo, hi) in ci.items()]
                 ).to_csv(C.REPORT_DIR / "external_bootstrap_ci.csv", index=False)
    print("External 95% CIs:", {k: (round(a, 3), round(b, 3)) for k, (a, b) in ci.items()})

    # ---- two-stage summary table (best model, every test set)
    two = []
    for suf, label in [("", "Seen templates"), ("_unseen", "Unseen templates"), ("_external", "Hand-written external"), ("_real", "Real messages (scam + legitimate)")]:
        if suf in probas[best]:
            s = scores(*probas[best][suf])
            two.append(dict(test_set=label, messages=len(probas[best][suf][0]), stage1_binary_accuracy=s["binary_accuracy"],
                            stage1_scam_recall=s["scam_recall"], stage1_false_alarm_rate=s["false_alarm_rate"],
                            stage2_category_accuracy=s["category_acc_on_detected"], stage2_top3_accuracy=s["category_top3_on_detected"],
                            overall_15class_accuracy=s["accuracy"], uncertain_share=s["uncertain_share"],
                            binary_accuracy_outside_uncertain_band=s["binary_accuracy_when_confident"],
                            ece_p_scam=s["ece_p_scam"], ece_top_class=s["ece_top_class"]))
    pd.DataFrame(two).to_csv(C.REPORT_DIR / "two_stage_summary.csv", index=False)
    print(pd.DataFrame(two).round(3).to_string(index=False))

    # ---- situation-grouped cross-validation (selected model type) on the training pool
    groups = pool.template_group_id.map(situation_of).values
    cv = []
    for k, (a, b) in enumerate(GroupKFold(n_splits=C.CV_FOLDS).split(pool, groups=groups)):
        v = TfidfVectorizer(**C.TFIDF_PARAMS); Xa = v.fit_transform(pool.clean.iloc[a])
        m = build_models()[best].fit(Xa, pool[C.CLASS_COL].values[a])
        s = scores(pool[C.CLASS_COL].values[b], m.predict_proba(v.transform(pool.clean.iloc[b])))
        cv.append(dict(fold=k + 1, **{x: s[x] for x in ("accuracy", "macro_f1", "binary_accuracy", "scam_recall", "false_alarm_rate")}))
        print("CV fold", k + 1, {x: round(y_, 3) for x, y_ in cv[-1].items() if x != "fold"}, flush=True)
    cvd = pd.DataFrame(cv); cvd.loc["mean"] = cvd.mean(); cvd.loc["std"] = cvd.iloc[:C.CV_FOLDS].std(); cvd.loc[["mean", "std"], "fold"] = np.nan
    cvd.to_csv(C.REPORT_DIR / "grouped_cv_results.csv")

    # ---- DEPLOYMENT: refit ALL models on ALL data (seen + held-out blocks) with one shared vectorizer, so the app can
    # use any of them. The selected model is also saved as best_model.joblib (the app's recommended default).
    dep_df = pd.concat([df[df.split != "real_train"], real_w], ignore_index=True)
    dvec = TfidfVectorizer(**C.TFIDF_PARAMS); Xall = dvec.fit_transform(dep_df.clean); Xext = dvec.transform(ext.clean)
    joblib.dump(dvec, C.VECTORIZER_FILE)
    dep = []
    for name in C.MODEL_NAMES:
        t0 = time.time()
        m = build_models()[name].fit(Xall, dep_df[C.CLASS_COL].values)
        joblib.dump(m, C.model_file(name), compress=3)
        Pf = m.predict_proba(Xext); pf, psf = decide(Pf)
        dep.append(dict(model=name, refit_seconds=round(time.time() - t0, 1),
                        **{k + "_external_deployed": v for k, v in scores(ext[C.CLASS_COL].values, Pf).items()}))
        if name == best:
            joblib.dump(m, C.BEST_MODEL_FILE, compress=3)
            ext.assign(true=[C.CLASS_NAMES[i] for i in ext[C.CLASS_COL]], predicted=[C.CLASS_NAMES[i] for i in pf], p_scam=psf.round(3),
                       correct=(ext[C.CLASS_COL].values == pf)).drop(columns="clean").to_csv(C.REPORT_DIR / "deployed_external_predictions.csv", index=False)
            print("Deployed false alarms on legitimate external messages:", ext[(ext[C.CLASS_COL] == 0) & (pf > 0)].message.tolist())
        print("deployed", name, {k: round(v, 3) for k, v in dep[-1].items() if k in ("accuracy_external_deployed", "false_alarm_rate_external_deployed")}, flush=True)
    pd.DataFrame(dep).to_csv(C.REPORT_DIR / "deployed_model_external.csv", index=False)
    (C.MODEL_DIR / "best_model_name.txt").write_text(best)
    (C.MODEL_DIR / "model_info.json").write_text(json.dumps(dict(model=best, available_models=C.MODEL_NAMES, selection_rule=C.SELECTION_RULE,
                                                                 sklearn=__import__("sklearn").__version__, trained_at=time.strftime("%Y-%m-%d %H:%M"),
                                                                 training_messages=len(df)), indent=2))

    # ---- figures
    y, P = probas[best]["_unseen"]; p, p_scam = decide(P)
    fig, ax = plt.subplots(figsize=(8.5, 7.5))
    cm = confusion_matrix(y, p, labels=range(15)); cmn = cm / cm.sum(1, keepdims=True)
    ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
    for i in range(15):
        for j in range(15):
            if cmn[i, j] >= 0.05:
                ax.text(j, i, f"{cmn[i, j]*100:.0f}", ha="center", va="center", fontsize=6, color="white" if cmn[i, j] > 0.5 else "black")
    ax.set_xticks(range(15), C.SHORT_NAMES, rotation=60, ha="right", fontsize=7)
    ax.set_yticks(range(15), C.SHORT_NAMES, fontsize=7); ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
    ax.set_title(f"{best}: confusion matrix on UNSEEN templates (row %, values >= 5% shown)")
    fig.tight_layout(); fig.savefig(C.FIG_DIR / "confusion_matrices.png", dpi=150); plt.close(fig)

    cols = {"accuracy": "Seen (15-class)", "accuracy_unseen": "Unseen (15-class)", "binary_accuracy_unseen": "Unseen (scam vs legit)",
            "accuracy_external": "External (15-class)", "binary_accuracy_external": "External (scam vs legit)"}
    ax = res.set_index("model")[list(cols)].rename(columns=cols).plot.bar(figsize=(10, 4.4), ylim=(0, 1.05), rot=0)
    ax.set_xticklabels([t.get_text().replace(" (", "\n(") for t in ax.get_xticklabels()], fontsize=8)
    ax.set_title("Accuracy by test set"); ax.set_xlabel(""); ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=5, frameon=False)
    ax.figure.tight_layout()
    ax.figure.savefig(C.FIG_DIR / "model_comparison.png", dpi=150); plt.close(ax.figure)

    conf = P.max(1)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.hist([conf[p == y], conf[p != y]], bins=10, label=["Correct", "Wrong"], stacked=True, color=["#00b8d4", "#ff3b5c"])
    ax.set_xlabel("Top-class probability"); ax.set_ylabel("Messages"); ax.set_title(f"Confidence analysis (unseen) - {best}"); ax.legend()
    fig.tight_layout(); fig.savefig(C.FIG_DIR / "confidence_analysis.png", dpi=150); plt.close(fig)
    bins = pd.cut(conf, [0, .5, .7, .9, .99, 1.0], include_lowest=True)
    ca = pd.DataFrame({"bin": bins, "correct": p == y}).groupby("bin", observed=True).correct.agg(["count", "mean"])
    ca.columns = ["messages", "accuracy"]; ca.to_csv(C.REPORT_DIR / "confidence_analysis.csv")

    # reliability diagram: is a stated probability matched by the observed frequency?
    fig, axs = plt.subplots(1, 2, figsize=(9, 4))
    for ax, (c, ok, title) in zip(axs, [(p_scam, (y > 0).astype(int), "P(scam) vs actual scam rate"),
                                        (conf, (P.argmax(1) == y).astype(int), "Top-class prob. vs accuracy")]):
        e = np.linspace(0, 1, 11); i = np.clip(np.digitize(c, e[1:-1]), 0, 9)
        xs = [c[i == b].mean() for b in range(10) if (i == b).any()]; ys = [ok[i == b].mean() for b in range(10) if (i == b).any()]
        ax.plot([0, 1], [0, 1], "--", color="grey", lw=1, label="Perfect calibration"); ax.plot(xs, ys, "o-", color="#00b8d4", label=best)
        ax.set_title(f"{title}\nECE = {ece(c, ok):.3f}", fontsize=9); ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed frequency")
        ax.legend(fontsize=7)
    fig.suptitle("Reliability on UNSEEN templates", fontsize=10); fig.tight_layout()
    fig.savefig(C.FIG_DIR / "reliability_diagram.png", dpi=150); plt.close(fig)
    print(ca)


if __name__ == "__main__":
    main()
