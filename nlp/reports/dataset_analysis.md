# HYGIA NLP Dataset Analysis & Quality Report — Phase 2

- **Generated At**: 2026-11-28 18:55:22 UTC
- **Findings File**: `data/processed/inspection_findings.csv`
- **Review File**: `data/processed/annotation_review.csv`
- **Scope**: Usable training findings, class imbalance, inspection groups, text quality, and evaluation leak risks.

---

## 1. Dataset Dimensions & Extraction Yield

| Metric | Count | Percentage / Yield |
|---|---|---|
| Total Raw Issue Records | **97** | 100.0% |
| **Clean Extracted Findings** | **73** | **75.3%** |
| Records Sent to Review / Excluded | **24** | **24.7%** |
| Unique `inspection_key` in Findings | **32** | Grouping unit for CV |
| Unique `restaurant_id` in Findings | **29** | Establishment branches |
| Exact Duplicate Finding Texts | **3** | Independent inspections reporting same phrase |
| Median Word Count per Finding | **5 words** | Range: 2 to 12 words |

---

## 2. Category Distribution & Class Imbalance

![Category Distribution](category_distribution.png)

| Canonical Category | Count | Percentage | Class Balance Ratio |
|---|---|---|---|
| **`Improper storage`** | 22 | 30.1% | 2.2x |
| **`Kitchen hygiene`** | 18 | 24.7% | 1.8x |
| **`Pest infestation`** | 13 | 17.8% | 1.3x |
| **`Expired food`** | 10 | 13.7% | 1.0x |
| **`Staff hygiene`** | 10 | 13.7% | 1.0x |

- **Max-to-Min Class Imbalance Ratio**: **2.2:1** (`Improper storage` vs `Expired food` / `Staff hygiene`).
- **Mitigation**: Models must be trained with `class_weight='balanced'` to prevent majority class bias.

---

## 3. Verification & Evidence Status Distribution

![Verification Distribution](verification_distribution.png)

| Verification Status | Count | Percentage | Provenance & Usability |
|---|---|---|---|
| `Unverified` | 36 | 49.3% | Public report / unconfirmed attribution |
| `Verified` | 16 | 21.9% | Verified official source |
| `Partially verified` | 11 | 15.1% | Public report / unconfirmed attribution |
| `Verified with correction` | 4 | 5.5% | Verified official source |
| `Contradicted / likely misattributed` | 3 | 4.1% | Public report / unconfirmed attribution |
| `Contradicted` | 3 | 4.1% | Public report / unconfirmed attribution |

> [!NOTE]
> In Phase 2, finding texts represent real documented inspection language across Hyderabad establishments. Model confidence scores must strictly convey classification certainty, **never evidence verification**.

---

## 4. Inspection Grouping & Leakage Risk Assessment

### Group Size Distribution (`inspection_key`)
| Findings per Inspection Event | Number of Inspections | Total Findings |
|---|---|---|
| 1 finding(s) | 6 inspections | 6 findings |
| 2 finding(s) | 14 inspections | 28 findings |
| 3 finding(s) | 9 inspections | 27 findings |
| 4 finding(s) | 3 inspections | 12 findings |

### Critical Evaluation Leakage Risks:
1. **Cluster Correlation**: Multiple findings from the same inspection share vocabulary style, inspecting officer patterns, and establishment context.
2. **MANDATORY Leak-Prevention Protocol**: Any cross-validation must use **`GroupKFold` or `StratifiedGroupKFold`** grouped strictly on `inspection_key`. No findings from the same `inspection_key` may be partitioned across both training and validation folds.

---

## 5. Records Flagged for Manual Annotation / Review

A total of **24 records** were routed to `data/processed/annotation_review.csv`:

| Review Reason | Count | Explanation |
|---|---|---|
| `No unambiguous clause matched keyword criteria for 'Improper storage'` | 8 | Preserves data integrity without forcing ambiguous labels |
| `Unmapped source issue: Needs manual review (ambiguous evidence)` | 4 | Preserves data integrity without forcing ambiguous labels |
| `Could not isolate single-finding clause from multi-issue narrative` | 4 | Preserves data integrity without forcing ambiguous labels |
| `Text identical across multiple categories within same inspection` | 4 | Preserves data integrity without forcing ambiguous labels |
| `No unambiguous clause matched keyword criteria for 'Staff hygiene'` | 2 | Preserves data integrity without forcing ambiguous labels |
| `No unambiguous clause matched keyword criteria for 'Kitchen hygiene'` | 1 | Preserves data integrity without forcing ambiguous labels |
| `Non-violation inspection record (clean score)` | 1 | Preserves data integrity without forcing ambiguous labels |

---

## 6. Recommendations for Phase C (Model Training)
1. Train initial baseline with `Pipeline([('tfidf', TfidfVectorizer(ngram_range=(1, 2))), ('clf', LogisticRegression(class_weight='balanced'))])`.
2. Evaluate via 5-fold `GroupKFold` on the 73 clean findings.
3. Report Macro F1, Precision, Recall, and per-class metrics.
4. Clearly disclose that the small sample size (N=73) yields wide confidence intervals and represents inspection language, not validated citizen complaints.