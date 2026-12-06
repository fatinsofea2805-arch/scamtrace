# Dataset provenance
- `source_english_deduplicated.csv` (21,586 rows): English version of two Pakistani FinTech SMS datasets
  (5,000 + 30,000 rows; Roman Urdu and code-mixed English; translated with deterministic templates).
  Original repository: https://github.com/Kaif-Anwar/Fraud-Detection-System-Roman-Urdu
  Labels are inherited from the source and have NOT been independently verified. Whether the source
  messages are real or synthetic is unknown.
- `synthetic_scam_supplement.csv` (5,406 rows): AI-authored template-based scam examples (18 categories).
  Not real SMS. Used only if config.USE_SYNTHETIC_IN_TRAINING = True, and only for training, never testing.
- `source_dataset_summary.json`: cleaning statistics produced when the source files were converted.
