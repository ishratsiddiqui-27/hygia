# HYGIA NLP Data Audit Report — Phase 1

- **Generated At**: 2026-11-28 18:16:29 UTC
- **Workbook Source**: `data/raw/HYGIA_Person1_Final.xlsx`
- **Auditor**: Person 3 (NLP Engineer)
- **Scope**: Food-safety inspection dataset schema, missingness, verification, category taxonomy, and annotation readiness.

---

## 1. Executive Summary & Critical Findings

> [!IMPORTANT]
> 1. **Zero Citizen Complaints Present**: The `complaint_text` column in `HYGIA Cleaned Data` is **100% NULL (97/97 rows)**. The current dataset contains exclusively regulatory food-safety inspection findings conducted by enforcement authorities (GHMC / TG-SAFE / Task Force). **Inspection findings must not be treated as citizen complaints**.
> 2. **Multi-Violation Text Replication Across Child Issue Rows**: In the master sheet, when an inspection event reports multiple distinct violations (e.g. storage + hygiene + pests), the exact same combined paragraph (`violations_reported`) is duplicated across all child issue records. Training a multi-class model directly on this replicated text without segmenting clauses would cause label conflicts and severe evaluation leakage.
> 3. **Partial Category Coverage (5 of 8 Canonical Categories)**: Of the 8 canonical food safety categories defined in `category_dictionary`, only **5 categories** have mapped observations in the current dataset. Three categories (`Food contamination`, `Water contamination`, `Food adulteration`) have **zero** mapped instances. The initial classification model must only target categories with valid empirical support.
> 4. **Zero Synthetic Records**: All 39 inspection events and 97 issue records have `data_is_synthetic = False`. No synthetic records exist.
> 5. **High Verification Filtering**: Only **7 inspections (18%)** are fully verified, **11 inspections (28%)** are partially verified, and **21 inspections (54%)** are unverified or contradicted. Only verified/qualified findings should be used for model training.

---

## 2. Workbook Structure & Sheet Dimensions

Total sheets in workbook: **17**

| Sheet Name | Rows | Columns | Description / Role |
|---|---|---|---|
| `HYGIA Cleaned Data` | 97 | 58 | Master denormalized table with 58 tracking and verification fields |
| `inspections` | 39 | 45 | Normalized inspection events table (1 row per inspection_key) |
| `inspection_issues` | 97 | 6 | Normalized issues table (1 row per observed violation) |
| `inspection_issues_categorized` | 97 | 7 | Normalized issues table mapped to canonical taxonomy |
| `category_dictionary` | 8 | 4 | Canonical taxonomy definitions, mapping rules, and counts |
| `verification_review` | 31 | 12 | Evidence verification results, source URL audit, and notes |
| `restaurant_branches` | 33 | 9 | Normalized branch registry with locality coordinates |

---

## 3. Entity & Key Cardinality

| Entity / Field | Count | Notes |
|---|---|---|
| Unique `inspection_key` (inspections table) | **39** | 0 duplicate keys |
| Unique `restaurant_id` (inspections table) | **33** | Spread across major Hyderabad localities |
| Total Restaurant Branches (`restaurant_branches`) | **33** | Master branch registry |
| Total Issue Records (`inspection_issues`) | **97** | 0 duplicate record_ids |
| Duplicate `inspection_key` flags | **0** | Clean foreign-key integrity |
| Duplicate `record_id` flags | **0** | Clean primary-key integrity |
| Inspections with Replicated Violation Text | **32** | All multi-issue inspections share identical parent text |

---

## 4. Text Quality & Missingness Analysis

- **`violations_reported` (inspections table)**: Missing: **0 / 39** (0.0%). Every inspection contains a textual narrative.
- **`violations_reported` (HYGIA Cleaned Data)**: Missing: **0 / 97** (0.0%). Replicated across child issue rows.
- **`complaint_text` (HYGIA Cleaned Data)**: Missing: **97 / 97** (**100.0% missing**). No citizen complaints exist in the dataset.
- **`action_taken` (inspections table)**: Missing: **0 / 39**.
- **`verification_notes` (inspections table)**: Missing: **0 / 39** (rich contextual evaluation notes).

### Text Duplication Illustration
In `HYGIA Cleaned Data`, an inspection with 3 issues repeats the exact narrative across all 3 rows:
```text
Inspection FS-HYD-001 (4 Seasons, Tolichowki):
violations_reported: 'Unhygienic kitchen flooring with water stagnation; uncovered semi-prepared food in refrigerators; missing pest control logs'
  -> FS-HYD-001-I1 : Improper storage (shares entire paragraph above)
  -> FS-HYD-001-I2 : Pest infestation (shares entire paragraph above)
  -> FS-HYD-001-I3 : Kitchen hygiene  (shares entire paragraph above)
```
> [!WARNING]
> **Action Required for NLP**: We must segment compound inspection narratives into finding-level units before training single-label classifiers, and enforce grouping by `inspection_key` during cross-validation to prevent train/test leakage.

---

## 5. Category Taxonomy & Distribution

### Canonical Categories (from `category_dictionary`)
| Canonical Category | Source Category Mapping | Current Issue Rows | Status for Modeling |
|---|---|---|---|
| **Pest infestation** | Pest Infestation | 15 | Eligible (Active) |
| **Expired food** | Expired / Misbranded / Unlabelled Food | 13 | Eligible (Active) |
| **Food contamination** | No dedicated source category | 0 | Zero examples — Exclude from initial model |
| **Improper storage** | Improper Storage & Cross-Contamination | 31 | Eligible (Active) |
| **Kitchen hygiene** | Kitchen Sanitation & Infrastructure | 20 | Eligible (Active) |
| **Staff hygiene** | Compliance & Staff Hygiene Documentation | 13 | Eligible (Active) |
| **Water contamination** | No dedicated source category | 0 | Zero examples — Exclude from initial model |
| **Food adulteration** | No dedicated source category | 0 | Zero examples — Exclude from initial model |

### Empirical Category Counts (`inspection_issues_categorized`)
| Category | Count | Percentage |
|---|---|---|
| `Improper storage` | 31 | 32.0% |
| `Kitchen hygiene` | 20 | 20.6% |
| `Pest infestation` | 15 | 15.5% |
| `Expired food` | 13 | 13.4% |
| `Staff hygiene` | 13 | 13.4% |
| *[Unmapped / NaN]* | 5 | 5.2% |

### Mapping Status Breakdown
| Mapping Status | Count | Notes |
|---|---|---|
| `Mapped` | 92 | Mapped to canonical category |
| `Needs manual review` | 4 | Requires manual annotation or exclusion |
| `Non-violation record` | 1 | Requires manual annotation or exclusion |

---

## 6. Records Requiring Manual Annotation / Review

The following 5 records in `inspection_issues_categorized` have unmapped canonical categories:

| Record ID | Inspection Key | Restaurant Name | Source Issue Category | Mapping Status | Violations Reported Summary |
|---|---|---|---|---|---|
| `BW-HYD-001-I1` | `BW-HYD-001` | Bawarchi Restaurant | Expired / Misbranded / Unlabelled Food | `Needs manual review` | Synthetic food colours found in kitchen; unhygienic storage of raw meat and cook... |
| `PH-HYD-002` | `PH-HYD-002` | Pista House Fine Dining | No Major Violation Noted | `Non-violation record` | None noted (scored 90% in CMC food-safety drive)... |
| `PH-HYD-003` | `PH-HYD-003` | Pista House | Expired / Misbranded / Unlabelled Food | `Needs manual review` | Suspected misbranded food products; samples of Masqati Ghee and Vangal Paneer co... |
| `SG-HYD-003` | `SG-HYD-003` | Shah Ghouse Hotel & Restaurant | General Food Safety & Hygiene Lapses | `Needs manual review` | Inspected during multi-restaurant TG-SAFE enforcement drive (outlet-specific bre... |
| `PH-HYD-005` | `PH-HYD-005` | Pista House | General Food Safety & Hygiene Lapses | `Needs manual review` | Listed among Hyderabad outlets flagged during 2026 food safety inspections (spec... |

### Review Decisions:
1. **`BW-HYD-001-I1` (Bawarchi)**: Synthetic food colours found. Does not mention expired food. Potential candidate for `Food adulteration` once laboratory verification standards are established, or `Kitchen hygiene` / `Staff hygiene`. Currently kept unmapped pending annotation.
2. **`PH-HYD-002` (Pista House Fine Dining)**: Scored 90% in CMC drive; 'None noted'. Correctly flagged as `Non-violation record`. Exclude from complaint/violation classifier training.
3. **`PH-HYD-003` (Pista House)**: Suspected misbranded products seized; ghee & paneer sent to lab. Lab results pending; do not assume adulteration or expiry. Retain as manual review.
4. **`SG-HYD-003` (Shah Ghouse)**: Multi-restaurant enforcement drive; specific outlet breakdown not published. Flagged for manual review.
5. **`PH-HYD-005` (Pista House)**: Reddit/community thread source; contradictory / unverified. Exclude from training.

---

## 7. Verification & Data Integrity Status

### Inspection Event Verification Status (`inspections`)
| Verification Status | Event Count | Percentage | Publication / Modeling Eligibility |
|---|---|---|---|
| `Unverified` | 17 | 43.6% | Exclude / Internal Audit Only |
| `Partially verified` | 11 | 28.2% | Eligible for training |
| `Verified` | 7 | 17.9% | Eligible for training |
| `Contradicted / likely misattributed` | 1 | 2.6% | Exclude / Internal Audit Only |
| `Contradicted` | 1 | 2.6% | Exclude / Internal Audit Only |
| `Verified with correction` | 1 | 2.6% | Eligible for training |
| `Contradicted / unverified` | 1 | 2.6% | Exclude / Internal Audit Only |

### Overall Verification Review (`verification_review`)
| Review Result | Count | Modeling Decision |
|---|---|---|
| `Unverified — excluded` | 17 | Exclude from confirmed training |
| `Partially verified — qualified` | 11 | Keep with qualification caveat |
| `Contradicted — excluded` | 3 | Exclude from confirmed training |

### Synthetic Data Status
- `inspections.data_is_synthetic`: **{False: 39}**
- `HYGIA Cleaned Data.data_is_synthetic`: **{False: 97}**
- **Conclusion**: There are **0 synthetic records** in the dataset. All records represent real documented enforcement attempts, though their verification status varies.

---

## 8. NLP Implementation Roadmap & Recommendations

1. **Data Preparation & Clause Splitting**:
   - Create an inspection finding annotation dataset under `data/annotations/`.
   - Split compound violation texts into atomic clauses (e.g. splitting on semicolons or punctuation) and align each atomic clause with its corresponding `record_id` and canonical category.
2. **Target Class Selection**:
   - Restrict initial classification to the **5 populated categories** (`Improper storage`, `Kitchen hygiene`, `Pest infestation`, `Expired food`, `Staff hygiene`).
   - Do not force unrepresented categories (`Food contamination`, `Water contamination`, `Food adulteration`) into the initial model.
3. **Cross-Validation Strategy**:
   - Use **GroupKFold** or **GroupShuffleSplit** grouped by `inspection_key`.
   - Ensure no text from the same inspection event appears in both train and test sets.
4. **Baseline Modeling Pipeline**:
   - Pipeline: `TfidfVectorizer(ngram_range=(1, 2), min_df=2)` + `LogisticRegression(class_weight='balanced')`.
   - Benchmark with Macro-F1 and per-class Precision/Recall.
5. **Separation of Citizen Complaints**:
   - When citizen complaints are integrated in Phase 2, develop a dedicated domain-adapted pipeline or few-shot transfer approach, maintaining distinct provenance from official inspection findings.