# Machine Learning-Based Scam SMS Detection System Using NLP for User Safety

Final Year Project - Nurfatin Sofea binti Juanda Ruha (2025128823), UiTM, B. Information System (Hons.) Intelligent System Engineering.
Supervisor: Madam Jasmin Ilyani binti Ahmad.

A Streamlit web app that classifies an SMS (English, Bahasa Melayu or code-mixed) as **Legitimate** or one of **14 scam
categories**, shows how confident it is, highlights influential words, lists rule-based red flags and gives safety advice.
Three machine-learning algorithms are compared, and on the Scan page the user can **choose which algorithm checks the message**
(the evaluation's selected model is marked ★ recommended) or tick **"compare all algorithms"** to see all three verdicts side by side.

## Quick start
**Windows:** install Python 3.11+ (tick "Add to PATH"), double-click `Install_Requirements.bat` once, then `Start_App.bat`,
and open http://localhost:8501. Register an account, log in and paste an SMS.
**Mac/Linux:** `pip install -r requirements.txt` then `./start_app.sh`.

| Task | Command |
|---|---|
| Rebuild data + retrain everything (~4-5 min) | `Retrain_Models.bat` or `./retrain.sh` (= `python src/prepare_data.py` then `python src/train.py`) |
| Run tests | `python tests/test_system.py` |

The saved models were trained with **scikit-learn 1.8.0** (pinned in `requirements.txt`). If you see an "unpickle" /
`InconsistentVersionWarning`, run the retrain script once.

## Classes
Legitimate + 14 scam categories: Job, Banking, Parcel, Prize, Investment, Loan, Government impersonation, Payment/Refund,
Online shopping, Account/Identity verification, Family/Friend impersonation, Charity, Mobile/Telco, Debt/Fine.

## Algorithms compared
All three use the same preprocessing, the same TF-IDF features (1-2 word n-grams) and the same split with a fixed seed.

| Algorithm | Family | Settings | Keyword explanation |
|---|---|---|---|
| Multinomial Naive Bayes | probabilistic | alpha = 0.1 | class log-probability difference |
| Linear SVM (calibrated) | linear margin | C = 0.3, balanced classes, 3-fold probability calibration | coefficients x TF-IDF |
| Random Forest | tree ensemble | 60 trees, balanced subsamples | occlusion (remove term, measure drop) |

All three are refit on the full dataset and saved in `models/` so any of them can be used in the app.

## Data - synthetic, state this clearly in the report
| Item | Count |
|---|---|
| Distinct cleaned messages per scam category | 11,500 (10,000 seen-template + 1,500 unseen-template) |
| Legitimate messages | 34,500 (30,000 + 4,500) |
| Total | 195,500 (English 102,400 / Bahasa Melayu 68,892 / code-mixed 24,208) |

`src/scam_generator.py` builds every message from hand-written blocks: **opener + situation + call-to-action + tail**,
with random brands, names, amounts and links and light paraphrasing. Each class has about 20-30 situations and 6-14 calls-to-action
(English + Malay). The row count is large, but the *real* variety is only as wide as those hand-written blocks.
**It is not real SMS traffic.** One third of the blocks (index % 3 == 2) are held out to build the **unseen-template** test.

## Evaluation protocol (`src/train.py`)
| Test set | What it measures |
|---|---|
| Seen templates (random 20% of training pool) | Memorisation only - every model scores 100%, so this is **ignored** for model selection |
| **Unseen templates** (25,500 msgs from held-out situation + call-to-action blocks) | Generalisation to new wording |
| **Hand-written external** (57 msgs, `data/raw/external_test_handwritten.csv`) | Closest to real use; reported with 95% bootstrap CIs |
| **Real messages** (222, `data/raw/real_test_messages.csv`) | 72 real scam SMS (71 from a public dataset + 1 Malaysian), hand-picked and labelled with the 14 categories, plus 150 real everyday SMS. Measures detection, category accuracy **and** false alarms on real messages |
| Situation-grouped 5-fold CV | Stability check (mean +/- std). Less strict than the unseen test because calls-to-action are shared across folds |

**Model selection rule:** highest mean of macro-F1 on the unseen-template and external tests. The selected model is then refit
on all generated data for deployment and re-checked on the external set (`reports/deployed_model_external.csv`).

**Two-stage reporting:** stage 1 = scam vs legitimate (what matters most for user safety); stage 2 = which scam
category, measured only on messages correctly detected as scams. See `reports/two_stage_summary.csv`.

## Results (SVM = selected and deployed model)
| Test | Stage 1: scam vs legit accuracy | Scam recall | False alarms on legitimate | Stage 2: category accuracy (top-3) | Overall 15-class accuracy |
|---|---|---|---|---|---|
| Seen templates | 100% | 100% | 0% | 100% | 100% (memorisation) |
| **Unseen templates** | 81.4% | 78.9% | 7.3% | 70.4% (95.9%) | 62.1% |
| **Hand-written external** (57) | 94.7% [87.7-100] | 92.9% [84.6-100] | 0/15 | 89.7% (97.4%) | 87.7% [78.9-94.7] |
| External, deployed (refit) model | 91.2% | 88.1% | 0/15 | - | 86.0% |

Square brackets = 95% bootstrap confidence interval. With only 15 legitimate external messages, "0 false alarms" is
consistent with a true rate of up to about 20% (rule of three: 3/15), so do not over-claim it.

Comparison of the three algorithms (models trained on the training split; "unseen" = 25,500 messages, "external" = 57 messages):

| Rank | Algorithm | Unseen accuracy | Unseen macro-F1 | Unseen scam recall | Unseen false alarms | External accuracy | External macro-F1 | External false alarms | Selection score |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **SVM** ★ | 62.1% | **0.609** | 78.9% | **7.3%** | **87.7%** | **0.856** | **0/15** | **0.732** |
| 2 | Naive Bayes | **62.3%** | 0.594 | 95.8% | 18.3% | 80.7% | 0.792 | 2/15 | 0.693 |
| 3 | Random Forest | 46.6% | 0.423 | 86.9% | 9.2% | 71.9% | 0.677 | 0/15 | 0.550 |

How to read it: Naive Bayes catches nearly every scam (95.8%) but wrongly flags 18.3% of legitimate messages; its 15-class
accuracy on unseen templates is level with the SVM. The SVM has the best macro-F1, the fewest false alarms and the best
external results, so it is the recommended model. Random Forest generalises worst to new wording.
The deployed (refit) versions on the external set are in `reports/deployed_model_external.csv`
(accuracy: SVM 86.0%, Naive Bayes 84.2%, Random Forest 73.7%).

Additional experiments outside the main comparison (not part of the methodology): Logistic Regression, a Neural Network (MLP)
and XGBoost were also tried on the same split. None beat the SVM (selection scores 0.722, 0.702 and 0.349, measured on the v3 data);
XGBoost was worst on unseen wording (42.6% accuracy). This can be mentioned briefly in the discussion or future work.

### Real messages (72 real scams + 150 real everyday SMS)
Source: Mishra, S., & Soni, D. (2022). *SMS Phishing Dataset for Machine Learning and Pattern Recognition* (Version 1)
[Data set]. Mendeley Data. https://doi.org/10.17632/f45bkkt8pr.1 (licence CC BY 4.0; copy in `data/raw/mendeley/`).
- **Scams (72):** from its 638 "smishing" rows, 71 distinct messages were hand-picked (near-duplicates, dating spam and
  phone-upgrade adverts removed) and hand-labelled with this project's categories, plus one real **Malaysian** scam from a
  Singapore Police Force news release (10 Feb 2026) on SMSes impersonating PDRM: "PDRM Traffic: Unsuccessful toll payment
  recorded for your vehicle. Please arrange prompt settlement to avoid enforcement action: https://is.gd/jpjvsg" (Debt/Fine).
  Mostly UK, Indian, US and Australian English. No Family/Friend examples were available.
- **Everyday messages (150):** a random sample of the dataset's "ham" rows (mostly the NUS SMS Corpus: casual texts by
  Singapore university students, a style close to Malaysian "Manglish", e.g. "Bishan lar nearer... No need buy so early").
- Built by `src/prepare_real.py` (fixed seed).

| Model (trained on training split) | 15-class accuracy | Scams caught | False alarms on real everyday SMS | Correct category (of detected) |
|---|---|---|---|---|
| **SVM** ★ | 64.9% | 77.8% | 24.7% | 55.4% |
| Naive Bayes | 33.3% | 87.5% | 73.3% | 54.0% |
| Random Forest | 75.7% | 88.9% | **1.3%** | 31.2% |

Deployed SVM in the app (per-message results in `reports/real_test_predictions_deployed_svm.csv`):
- scams: 53 Scam + 7 Suspicious + 12 missed (of 72). Every Banking, Loan, Payment/Refund, Debt/Fine and Parcel scam was caught;
  misses were mainly foreign-style messages unlike the training data (COVID-19 alerts, "Euro-Mega Draw ... email us to claim",
  Indian KYC cashback links, a stock tip). The Malaysian PDRM toll scam is caught (Debt/Fine, P(scam) 98.8%, "shortened link" red flag).
- everyday SMS: 107 Legitimate + 14 Suspicious + **29 wrongly flagged as Scam** (of 150). Almost all are casual chats labelled
  **Family/Friend Impersonation**, e.g. "Mm umma ask vava also to come tell him can play later together". The synthetic Family/Friend
  scams are written in a casual chat style while the synthetic legitimate set contains few casual chats, so the model links
  informal texting with that scam type.

**Interpretation:** this is the most realistic test in the project and it shows the main limitation of synthetic training data:
the SVM is the best balance on the synthetic and hand-written tests, but on real casual texting it raises many false alarms.
Random Forest happens to do best on this test (it rarely gives high scam probabilities to casual chats) but it is the weakest
model on every other test and on category accuracy, so the selection rule is not changed after seeing this result.

### Experiment: training with real messages (not used in the final model)
Setup: the remaining Mendeley smishing rows were labelled automatically with keyword rules (`KEYWORD_RULES` in
`src/prepare_real.py`; unmatched rows dropped) and every message that was a near-copy of a test message (token Jaccard >= 0.5)
was removed, leaving 194 real scams (mostly Prize/Lottery) + 300 real everyday messages. Real scams were counted 5 times,
real everyday messages once (`config.USE_REAL_TRAINING`, `REAL_SCAM_WEIGHT`, `REAL_HAM_WEIGHT`). Results in
`reports/real_training_experiment.csv`.

| SVM (deployed versions) | Synthetic only (final) | Synthetic + real (experiment) |
|---|---|---|
| Real test: scams caught | 57 / 72 | 60 / 72 |
| Real test: false alarms on everyday SMS | 38 / 150 (25%) | **3 / 150 (2%)** |
| Hand-written: scams caught | **37 / 42** | 35 / 42 |
| Hand-written: 15-class accuracy | **86.0%** | 80.7% |

Other ways tried (SVM, training-split models): real scams only - catches 93% of real scams but 56% false alarms;
real scams + 1,500 real everyday SMS - unseen-template scam recall fell from 79% to 67%. With real training data the
selection rule picks Naive Bayes (selection score 0.715 vs SVM 0.655), which has 20-24% false alarms.

**Why it was not adopted:** it cuts false alarms on real casual texting dramatically, but lowers performance on Malaysian-style
messages, changes the selected model, and part of the false-alarm gain is optimistic because the real everyday test messages
come from the same corpus as the real everyday training messages. It is recommended as future work **with real Malaysian SMS**.

### Calibration (`reports/figures/reliability_diagram.png`)
On unseen templates the SVM's probabilities are **not well calibrated** (ECE 0.185 for P(scam), 0.193 for the top-class
probability). In particular, many unseen scams receive a *low* P(scam) of about 0.1-0.3, so a "legitimate" verdict on unfamiliar
wording is weaker evidence than the number suggests. On the hand-written set calibration is better (ECE 0.095).
This is why the app has a **"Suspicious - verify"** band (P(scam) 0.35-0.65), always shows rule-based red flags, and only names
a scam category when that category holds at least 50% of the scam probability (all set in `config.py`).

## Refinements in this version (v2) and their effect
| Change | Where | Effect on unseen-template test |
|---|---|---|
| **Bug fix:** Family/Friend messages started with `[]` (empty brand) - a false class clue | `scam_generator.generate_class` | Removes a shortcut the model could learn |
| +6 EN / +3 BM situations and +4 EN / +4 BM calls-to-action for the 4 weakest categories | `EXTRA2` in `scam_generator.py` | Recall: Family 13.7% -> 78.8%, Government 16.1% -> 48.7%, Debt/Fine 0.1% -> 34.7%, Payment 28.6% -> 45.0% |
| +12 EN / +9 BM legitimate "hard negatives" (LHDN, JPJ, PDRM, refunds, PTPTN, family money requests, donation receipts) | `L_EN`, `L_BM` | Harder legitimate test: false alarms 1.8% -> 12.2% (mostly genuine refund receipts flagged as Payment/Refund scams) |
| Overall | | Accuracy 57.6% -> 64.8%, macro-F1 0.536 -> 0.639, scam recall 77.6% -> 84.2% |
| Three-way verdict: Scam / **Suspicious - verify** / Legitimate | `src/explain.py`, `app.py` | 8.9% of unseen messages fall in the band; stage-1 accuracy outside it is 84.2% |
| Category shown only if confident, otherwise "Scam (type unclear)" | `config.TYPE_MIN_CONF` | Fewer confidently-wrong category labels |
| Rule-based red flags (look-alike links, shortened links, OTP/IC/card requests, WhatsApp/Telegram, fee-first, threats, secrecy, "new number") | `src/rules.py` | Shown next to the ML verdict; do not change it |
| Two-stage metrics, top-3 accuracy, ECE + reliability diagram, bootstrap CIs, grouped CV, optional real test set | `src/train.py` | New files in `reports/` |
| Algorithm picker + "compare all" table on the Scan page (Naive Bayes, SVM, Random Forest); the history records which algorithm was used | `src/train.py`, `src/explain.py`, `app.py` | All 3 models are deployed; SVM is the default |
| **v4:** +17 EN / +12 BM legitimate courier updates ("out for delivery", "delivered to guard"), shop promotions ("20% off ... Reply STOP"), telco notices, university/class notices | `L_EN`, `L_BM`, new `{courier}` `{shop}` `{telco}` placeholders | Fixed false alarms on genuine courier and promo SMS: SVM 18/20 -> **20/20** and Naive Bayes 15/20 -> 20/20 on a 20-message everyday-SMS check. Unseen false alarms 12.2% -> 7.3%. **Trade-off:** unseen scam recall 84.2% -> 78.9% (Parcel 98.5% -> 84.1%, Online Shopping 35.9% -> 17.9%), deployed external scam recall 95.2% -> 88.1% |
| Consistency: dynamic Home stats, one selection rule everywhere, Malaysian test messages, legacy files moved, config cleaned | various | - |

I also tried masking brand names and adding character n-grams. Neither helped clearly: masking lowered macro-F1 because an
agency name such as "PDRM" really does indicate a Government scam, and character n-grams raised false alarms. Both were left out.

## Weaknesses that remain (put these in your limitations)
1. **Synthetic data.** All training and the unseen test come from the same generator and author. On 72 real (mostly non-Malaysian)
   scam SMS the SVM detects 77.8%, compared with 92.9% on the hand-written set - real wording varies more.
2. **False alarms on real casual texting.** The SVM flags 24.7% of 150 real everyday SMS (Singapore students' casual texts) as
   scams, mostly as Family/Friend Impersonation. Training with real messages fixes most of this (see the experiment above).
3. **Small external test.** 57 messages (3 per scam category, 15 legitimate) written by the generator's author. Treat it as a sanity check.
4. **Category confusion on new wording.** Still weak on unseen templates: Job (13.5% recall, mostly predicted Legitimate),
   Online Shopping (17.9%), Debt/Fine (38.5%), Prize (41.4%), Payment/Refund (43.5%), Government (46.3%).
5. **Precision/recall trade-off.** Adding genuine courier and promotion messages (v4) cut false alarms (12.2% -> 7.3% on unseen
   legitimate templates) but made the model miss more scams that sound like ordinary shopping or delivery messages. Examples the
   deployed SVM misses: "Your Lazada purchase has a problem... continue the checkout through this separate link" and
   "Make 5% every day with our trading platform". The rule-based red flags still warn on some misses (e.g. "...or you will be
   arrested", "send your bank details").
6. **Confidence is not well calibrated** on unfamiliar wording (see above).
7. Keyword highlights show which terms influenced the model (SVM coefficients x TF-IDF). They are explanations, not proof of fraud.
8. Login uses a local SQLite file (`data/sms_users.db`, created on first run) and Streamlit session state: fine for a demo, not production.

## How to improve further
1. **Collect real Malaysian messages**, scam and legitimate (screenshots from family/friends, PDRM CCID / NSRC / BNM alert
   posts, news) and add them to `data/raw/real_test_messages.csv` (columns `message,category_id`; extra columns are ignored),
   ideally labelled by someone other than you. Including legitimate messages lets the real test measure false alarms too.
2. Add more situations for Job, Online Shopping, Prize and Debt/Fine, and more varied legitimate receipts/refunds.
3. Once real data exists, try a multilingual transformer (e.g. XLM-R / mBERT); TF-IDF + linear models cannot generalise far beyond the wording they have seen.
4. Re-tune the "Suspicious" band using real data (`UNCERTAIN_LOW` / `UNCERTAIN_HIGH` in `config.py`).

## Report -> code mapping
| Report section | Implementation |
|---|---|
| 3.3 dataset, labels (0 = Legitimate, 1-14 = scam categories) | `src/scam_generator.py`, `src/prepare_data.py`, `config.py` |
| 3.4 cleaning, lowercasing, tokenisation, stop words, abbreviation normalisation, TF-IDF | `src/preprocess.py`, `config.TFIDF_PARAMS` |
| 3.5 Naive Bayes, SVM, Random Forest; same split + fixed seed, metrics, confusion matrix | `src/train.py` -> `reports/` |
| 3.6.4 confidence score, keyword highlighting, red flags, safety advice | `src/explain.py`, `src/rules.py`, `app.py` |
| 3.6.5 dashboard | `app.py` (Dashboard page) |
| 3.6.6 login, per-user history, delete/clear, password hashing, no admin | `src/auth.py`, `app.py` |
| RO3 confidence-score analysis | `reports/confidence_analysis.csv`, `reports/figures/reliability_diagram.png`, `reports/two_stage_summary.csv` |

## Folder guide
```
app.py                     Streamlit web app (Home, Scan SMS with algorithm picker, Dashboard, History, Model Lab)
config.py                  all settings (paths, seed, TF-IDF, decision thresholds)
src/scam_generator.py      synthetic 15-class message generator
src/prepare_data.py        builds data/processed/modelling_dataset.csv
src/preprocess.py          NLP preprocessing
src/prepare_real.py        builds the real test set and the (experiment-only) real training set from the Mendeley data
src/train.py               training + full evaluation + figures
src/explain.py             prediction with any of the 3 algorithms, verdict, keyword influence, advice
models/                    the 3 deployed models + shared TF-IDF vectorizer (best_model.joblib = the recommended one)
src/rules.py               rule-based red flags
src/auth.py, src/ui.py     accounts/history, UI styling
reports/                   all metrics (CSV) and figures (PNG)
data/raw/                  hand-written external test, real test (72 scams + 150 everyday SMS), Mendeley source data, experiment training file, template for more
legacy/                    files from the earlier 2-class version (Pakistani FinTech English data, synthetic Malay seed).
                           Not used by this pipeline; kept for reference only.
```
