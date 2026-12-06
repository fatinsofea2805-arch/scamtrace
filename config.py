"""Central configuration (mirrors Chapter 3 of the FYP report) - 15-class version."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"
FIG_DIR = REPORT_DIR / "figures"
DB_PATH = ROOT / "data" / "sms_users.db"

MODEL_DATA_CSV = PROC_DIR / "modelling_dataset.csv"        # synthetic 15-class dataset (written by src/prepare_data.py)
SUMMARY_JSON = PROC_DIR / "dataset_summary.json"
EXTERNAL_TEST_CSV = RAW_DIR / "external_test_handwritten.csv"
# OPTIONAL: real messages you collect yourself (columns: message,category_id). If the file exists,
# train.py evaluates on it as a 4th test set. A template is provided in data/raw/.
REAL_TEST_CSV = RAW_DIR / "real_test_messages.csv"
# Experiment (OFF in the final model): real public SMS added to TRAINING (built by src/prepare_real.py from the Mendeley
# dataset; never overlaps the real test). Set USE_REAL_TRAINING = True and retrain to reproduce the experiment in the README.
USE_REAL_TRAINING = False
REAL_TRAIN_CSV = RAW_DIR / "real_train_messages.csv"
REAL_SCAM_WEIGHT = 5              # each real training SCAM counts 5 times (~200 real scams vs ~195k synthetic messages)
REAL_HAM_WEIGHT = 1               # real legitimate messages count once (more made the model miss scams - see README)

# Labels: binary view (0 = Legitimate, 1 = Scam) + 15-class view (0 = Legitimate, 1..14 = scam categories)
from src.scam_generator import CLASS_NAMES, SCAM_TYPES   # noqa: E402
LABELS = {0: "Legitimate", 1: "Scam"}
SHORT_NAMES = ["Legitimate", "Job", "Banking", "Parcel", "Prize", "Investment", "Loan", "Government", "Payment/Refund",
               "Shopping", "Account verif.", "Family/Friend", "Charity", "Mobile/Telco", "Debt/Fine"]
CLASS_COL = "category_id"
TEXT_COL, LABEL_COL = "message", "label"
PER_CLASS_TRAIN = 10_000          # distinct cleaned messages per class (seen templates)
PER_CLASS_UNSEEN = 1_500          # distinct cleaned messages per class built from held-out templates
LEGIT_MULTIPLIER = 3              # legitimate class is 3x larger (30,000 seen + 4,500 unseen)

# Reproducibility (report 3.3.1 / 3.5.5): fixed seed, stratified split, same split for all models
RANDOM_STATE = 42
TEST_SIZE = 0.20
CV_FOLDS = 5                      # situation-grouped cross-validation folds (deployed model type only)
BOOTSTRAP = 2000                  # bootstrap resamples for 95% confidence intervals on the small external set

# TF-IDF (report 3.4.5)
TFIDF_PARAMS = dict(ngram_range=(1, 2), min_df=2, max_df=0.95, sublinear_tf=True, max_features=30_000)

# Decision rules used by the web app (and evaluated in train.py)
UNCERTAIN_LOW, UNCERTAIN_HIGH = 0.35, 0.65   # P(scam) in this band -> "Suspicious - verify manually"
TYPE_MIN_CONF = 0.50                          # show the scam category only if its share of P(scam) >= this

MODEL_NAMES = ["Naive Bayes", "SVM", "Random Forest"]
BEST_MODEL_FILE = MODEL_DIR / "best_model.joblib"           # copy of the selected (recommended) model


def model_file(name):
    """Deployed model file for an algorithm name, e.g. 'Random Forest' -> models/random_forest.joblib"""
    return MODEL_DIR / (re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") + ".joblib")


VECTORIZER_FILE = MODEL_DIR / "tfidf_vectorizer.joblib"
METRICS_CSV = REPORT_DIR / "model_comparison.csv"
SELECTION_RULE = "highest mean of macro-F1 on the unseen-template test and the hand-written external test (seen-template scores ignored)"
