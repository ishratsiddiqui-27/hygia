# HYGIA NLP Model Evaluation Report — Phase 2 Baseline

- **Generated At**: 2026-11-28 18:52:23 UTC
- **Model Architecture**: `TfidfVectorizer(ngram_range=(1,2))` + `LogisticRegression(class_weight='balanced')`
- **Validation Strategy**: 5-Fold `StratifiedGroupKFold` on 29 duplicate-aware text clusters (32 original inspections)
- **Sample Size**: 73 atomic finding clauses across 32 inspection groups
- **Configured Uncertainty Threshold**: `0.35` (consistent across metadata, predict.py, and API)

---

## 1. Important Disclaimers & Scope

> [!WARNING]
> 1. **Small Inspection Dataset Limitations**: This baseline was trained on **73 atomic regulatory inspection finding records** from 32 inspection events across Hyderabad establishments. Because sample sizes per category range between 10 and 22 records, confidence intervals around evaluation metrics are wide.
> 2. **Duplicate-Aware Grouping**: In 3 instances, identical finding texts (e.g. *'open drains'*, *'missing medical fitness certificates'*) appeared across distinct inspection events. To prevent text-level train/validation leakage, these inspection events were linked into duplicate-aware meta-groups (reducing 32 groups to 29 independent clusters). Zero text overlap exists between train and validation sets in any fold.
> 3. **Statistical Feasibility**: 5-fold cross-validation remains completely statistically feasible with duplicate-aware grouping: each fold contains 12–17 validation samples with all 5 classes fully represented.
> 4. **Not a Validated Citizen-Complaint Model**: This model was trained on official regulatory enforcement vocabulary. It has **NOT** yet been validated on consumer-generated citizen complaints.
> 5. **Model Confidence $\neq$ Evidence Verification**: Model prediction probabilities measure linguistic classification certainty only. A high prediction confidence does **NOT** verify whether a food-safety violation occurred in reality.

---

## 2. Summary Performance Metrics

| Metric | Out-of-Fold Score | Interpretation |
|---|---|---|
| **Macro F1** | **0.9608** | Primary balanced metric across all 5 classes |
| **Macro Precision** | **0.9703** | Unweighted average precision |
| **Macro Recall** | **0.9535** | Unweighted average sensitivity |
| **Weighted F1** | **0.9590** | Sample-weighted F1 across classes |

---

## 3. Per-Class Performance Breakdown

| Canonical Category | Precision | Recall | F1-Score | Support | Status |
|---|---|---|---|---|---|
| **`Expired food`** | 1.000 | 1.000 | 1.000 | 10.0 | Active Baseline Class |
| **`Improper storage`** | 0.957 | 1.000 | 0.978 | 22.0 | Active Baseline Class |
| **`Kitchen hygiene`** | 0.895 | 0.944 | 0.919 | 18.0 | Active Baseline Class |
| **`Pest infestation`** | 1.000 | 0.923 | 0.960 | 13.0 | Active Baseline Class |
| **`Staff hygiene`** | 1.000 | 0.900 | 0.947 | 10.0 | Active Baseline Class |

---

## 4. 5-Fold StratifiedGroupKFold Details

| Fold | Train Samples | Val Samples | Val Groups | Macro Precision | Macro Recall | Macro F1 |
|---|---|---|---|---|---|---|
| Fold 1 | 56 | 17 | 4 | 0.960 | 0.950 | **0.949** |
| Fold 2 | 61 | 12 | 5 | 0.950 | 0.933 | **0.931** |
| Fold 3 | 60 | 13 | 7 | 1.000 | 1.000 | **1.000** |
| Fold 4 | 57 | 16 | 7 | 0.960 | 0.900 | **0.911** |
| Fold 5 | 58 | 15 | 6 | 1.000 | 1.000 | **1.000** |

---

## 5. Confusion Matrix Analysis

![Confusion Matrix](confusion_matrix.png)

```text
Confusion Matrix Array (Rows: True, Columns: Predicted):
Classes: ['Expired food', 'Improper storage', 'Kitchen hygiene', 'Pest infestation', 'Staff hygiene']
Expired food      : [10, 0, 0, 0, 0]
Improper storage  : [0, 22, 0, 0, 0]
Kitchen hygiene   : [0, 1, 17, 0, 0]
Pest infestation  : [0, 0, 1, 12, 0]
Staff hygiene     : [0, 0, 1, 0, 9]
```

---

## 6. Next Steps for Phase 3 Model Enhancement
1. **Expand Lexicon & Domain Adaptation**: As citizen complaints are collected, benchmark zero-shot and few-shot transfer models against this inspection baseline.
2. **Incorporate Unrepresented Categories**: Collect verified instances for `Food contamination`, `Water contamination`, and `Food adulteration` before expanding output classes.
3. **Threshold Tuning**: Maintain an uncertainty abstention threshold (default: 0.35) to route low-confidence predictions to human triage.