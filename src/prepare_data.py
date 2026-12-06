"""Build the 15-class dataset (Legitimate + 14 scam categories) and print honest counts.

Each class gets PER_CLASS_TRAIN distinct cleaned messages from SEEN building blocks plus
PER_CLASS_UNSEEN from HELD-OUT blocks (used only for the unseen-template test).
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C
from src.preprocess import preprocess
from src.scam_generator import generate_class


def main():
    C.PROC_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for cid in range(len(C.CLASS_NAMES)):
        k = C.LEGIT_MULTIPLIER if cid == 0 else 1       # more legitimate examples -> realistic false-alarm rate
        for held, n in ((False, C.PER_CLASS_TRAIN * k), (True, C.PER_CLASS_UNSEEN * k)):
            for r in generate_class(cid, n, held, C.RANDOM_STATE, key=preprocess):
                rows.append(r + ("unseen_test" if held else "train_pool",))
    df = pd.DataFrame(rows, columns=[C.TEXT_COL, C.LABEL_COL, "category", C.CLASS_COL, "language", "template_group_id", "split"])
    if C.USE_REAL_TRAINING and C.REAL_TRAIN_CSV.exists():   # experiment only: real public SMS for training (split = real_train)
        real = pd.read_csv(C.REAL_TRAIN_CSV)
        df = pd.concat([df, pd.DataFrame({C.TEXT_COL: real.message, C.LABEL_COL: (real[C.CLASS_COL] > 0).astype(int),
                                          "category": [C.CLASS_NAMES[i] for i in real[C.CLASS_COL]], C.CLASS_COL: real[C.CLASS_COL],
                                          "language": "en", "template_group_id": "real", "split": "real_train"})], ignore_index=True)
    df["clean"] = df[C.TEXT_COL].map(preprocess)
    df = df.sample(frac=1, random_state=C.RANDOM_STATE).reset_index(drop=True)
    df.to_csv(C.MODEL_DATA_CSV, index=False)
    per = df.groupby("category").agg(messages=("message", "size"), distinct_clean=("clean", "nunique")).reindex(C.CLASS_NAMES)
    stats = dict(total_messages=len(df), distinct_after_cleaning=int(df.clean.nunique()),
                 train_pool=int((df.split == "train_pool").sum()), unseen_test=int((df.split == "unseen_test").sum()),
                 real_train=int((df.split == "real_train").sum()),
                 scam_messages=int(df[C.LABEL_COL].sum()), legitimate_messages=int((df[C.LABEL_COL] == 0).sum()),
                 languages=df.language.value_counts().to_dict(), per_category=per.to_dict("index"),
                 note="Synthetic, template-composed data plus real_train rows from a public real SMS dataset (see README).")
    C.SUMMARY_JSON.write_text(json.dumps(stats, indent=2))
    print(per.to_string()); print({k: v for k, v in stats.items() if k not in ("per_category", "note")})


if __name__ == "__main__":
    main()
