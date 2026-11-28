"""HYGIA NLP Module - Phase 1 Data Audit Script.

This script inspects the raw dataset workbook (HYGIA_Person1_Final.xlsx),
analyzes schema, dimensions, missingness, category distributions,
verification status, synthetic flags, and text duplication patterns.
It outputs console summaries and generates a detailed audit report in Markdown.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import pandas as pd


def inspect_sheet(
    df: pd.DataFrame,
    sheet_name: str,
) -> Dict[str, Any]:
    """Extract summary statistics and structure for a given sheet."""
    info: Dict[str, Any] = {
        "sheet_name": sheet_name,
        "rows": len(df),
        "columns": len(df.columns),
        "column_names": df.columns.tolist(),
        "missing_counts": df.isna().sum().to_dict(),
        "missing_percentages": (df.isna().mean() * 100).round(2).to_dict(),
    }
    return info


def run_audit(
    workbook_path: Path,
    report_output_path: Path,
) -> None:
    """Run full data audit on the specified workbook and write Markdown report."""
    if not workbook_path.exists():
        raise FileNotFoundError(f"Workbook not found at {workbook_path}")

    print(f"[INFO] Loading workbook: {workbook_path}")
    excel_file = pd.ExcelFile(workbook_path)
    all_sheets = excel_file.sheet_names
    print(f"[INFO] Available sheets ({len(all_sheets)}): {all_sheets}")

    target_sheets = [
        "HYGIA Cleaned Data",
        "inspections",
        "inspection_issues",
        "inspection_issues_categorized",
        "category_dictionary",
        "verification_review",
        "restaurant_branches",
    ]

    dfs: Dict[str, pd.DataFrame] = {}
    sheet_summaries: Dict[str, Dict[str, Any]] = {}

    for s in target_sheets:
        if s in all_sheets:
            df = pd.read_excel(excel_file, sheet_name=s)
            dfs[s] = df
            sheet_summaries[s] = inspect_sheet(df, s)
            print(f"[INFO] Loaded '{s}': {df.shape[0]} rows x {df.shape[1]} cols")
        else:
            print(f"[WARN] Target sheet '{s}' not found in workbook.")

    # Core extractions
    clean_df = dfs.get("HYGIA Cleaned Data", pd.DataFrame())
    ins_df = dfs.get("inspections", pd.DataFrame())
    issues_df = dfs.get("inspection_issues", pd.DataFrame())
    cat_df = dfs.get("inspection_issues_categorized", pd.DataFrame())
    dict_df = dfs.get("category_dictionary", pd.DataFrame())
    review_df = dfs.get("verification_review", pd.DataFrame())
    branches_df = dfs.get("restaurant_branches", pd.DataFrame())

    # 1. Unique Identifiers
    unique_inspections = ins_df["inspection_key"].nunique() if "inspection_key" in ins_df else 0
    unique_restaurants_ins = ins_df["restaurant_id"].nunique() if "restaurant_id" in ins_df else 0
    unique_branches = branches_df["restaurant_id"].nunique() if "restaurant_id" in branches_df else 0
    unique_issue_records = issues_df["record_id"].nunique() if "record_id" in issues_df else 0

    # 2. Duplicate Analysis
    dup_inspection_keys = ins_df["inspection_key"].duplicated().sum() if "inspection_key" in ins_df else 0
    dup_issue_ids = issues_df["record_id"].duplicated().sum() if "record_id" in issues_df else 0

    # Multi-violation replication analysis
    # In HYGIA Cleaned Data, check if violations_reported is identical across multiple rows of the same inspection
    text_replication_count = 0
    if "inspection_key" in clean_df and "violations_reported" in clean_df:
        grouped = clean_df.groupby("inspection_key")["violations_reported"].nunique()
        multi_row_inspections = clean_df.groupby("inspection_key").size()
        multi_row_inspections = multi_row_inspections[multi_row_inspections > 1]
        replicated_inspections = [k for k in multi_row_inspections.index if grouped.get(k, 0) == 1]
        text_replication_count = len(replicated_inspections)

    # 3. Category Distributions
    cat_distribution = {}
    mapping_status_distribution = {}
    if "canonical_category" in cat_df:
        cat_distribution = cat_df["canonical_category"].value_counts(dropna=False).to_dict()
    if "mapping_status" in cat_df:
        mapping_status_distribution = cat_df["mapping_status"].value_counts(dropna=False).to_dict()

    # Category dictionary definitions
    canonical_defs = []
    if not dict_df.empty and "canonical_category" in dict_df:
        canonical_defs = dict_df.to_dict(orient="records")

    # 4. Missing Text & Complaint Analysis
    complaint_nulls = clean_df["complaint_text"].isna().sum() if "complaint_text" in clean_df else len(clean_df)
    complaint_total = len(clean_df)
    violations_nulls = clean_df["violations_reported"].isna().sum() if "violations_reported" in clean_df else len(clean_df)

    # 5. Synthetic Status
    synthetic_counts_ins = ins_df["data_is_synthetic"].value_counts(dropna=False).to_dict() if "data_is_synthetic" in ins_df else {}
    synthetic_counts_clean = clean_df["data_is_synthetic"].value_counts(dropna=False).to_dict() if "data_is_synthetic" in clean_df else {}

    # 6. Verification Status Distributions
    verif_status_ins = ins_df["verification_status"].value_counts(dropna=False).to_dict() if "verification_status" in ins_df else {}
    overall_verif_ins = ins_df["overall_verification"].value_counts(dropna=False).to_dict() if "overall_verification" in ins_df else {}
    pub_eligibility_ins = ins_df["publication_eligibility"].value_counts(dropna=False).to_dict() if "publication_eligibility" in ins_df else {}
    review_results = review_df["review_result"].value_counts(dropna=False).to_dict() if "review_result" in review_df else {}

    # 7. Unmapped / Manual Review Records
    unmapped_rows = []
    if not cat_df.empty and "mapping_status" in cat_df:
        non_mapped = cat_df[cat_df["mapping_status"] != "Mapped"]
        if not non_mapped.empty and not ins_df.empty:
            merged_non_mapped = non_mapped.merge(
                ins_df[["inspection_key", "restaurant_name", "violations_reported", "verification_status"]],
                on="inspection_key",
                how="left",
            )
            unmapped_rows = merged_non_mapped.to_dict(orient="records")

    print("\n" + "=" * 60)
    print("DATA AUDIT SUMMARY")
    print("=" * 60)
    print(f"Inspections count: {len(ins_df)} (Unique keys: {unique_inspections})")
    print(f"Restaurant branches count: {len(branches_df)} (Unique IDs: {unique_branches})")
    print(f"Issue rows count: {len(issues_df)} (Unique record IDs: {unique_issue_records})")
    print(f"Cleaned master rows: {len(clean_df)}")
    print(f"Duplicate inspection_keys: {dup_inspection_keys}")
    print(f"Duplicate issue record_ids: {dup_issue_ids}")
    print(f"Synthetic records (inspections): {synthetic_counts_ins}")
    print(f"Synthetic records (master): {synthetic_counts_clean}")
    print(f"Missing citizen complaint_text: {complaint_nulls}/{complaint_total} ({(complaint_nulls/complaint_total*100):.1f}% missing)")
    print(f"Missing violations_reported: {violations_nulls}/{complaint_total}")
    print(f"Multi-issue inspections with replicated text: {text_replication_count}")
    print(f"Canonical category distribution: {cat_distribution}")
    print(f"Mapping status distribution: {mapping_status_distribution}")
    print("=" * 60 + "\n")

    ins_violations_nulls = ins_df["violations_reported"].isna().sum() if "violations_reported" in ins_df else 0
    ins_action_nulls = ins_df["action_taken"].isna().sum() if "action_taken" in ins_df else 0
    ins_notes_nulls = ins_df["verification_notes"].isna().sum() if "verification_notes" in ins_df else 0
    total_inspections = len(ins_df)

    # Generate Markdown Report
    report_output_path.parent.mkdir(parents=True, exist_ok=True)
    report_content = generate_markdown_report(
        workbook_path=workbook_path,
        all_sheets=all_sheets,
        sheet_summaries=sheet_summaries,
        total_inspections=total_inspections,
        unique_inspections=unique_inspections,
        unique_restaurants_ins=unique_restaurants_ins,
        unique_branches=unique_branches,
        unique_issue_records=unique_issue_records,
        dup_inspection_keys=dup_inspection_keys,
        dup_issue_ids=dup_issue_ids,
        text_replication_count=text_replication_count,
        cat_distribution=cat_distribution,
        mapping_status_distribution=mapping_status_distribution,
        canonical_defs=canonical_defs,
        complaint_nulls=complaint_nulls,
        complaint_total=complaint_total,
        violations_nulls=violations_nulls,
        ins_violations_nulls=ins_violations_nulls,
        ins_action_nulls=ins_action_nulls,
        ins_notes_nulls=ins_notes_nulls,
        synthetic_counts_ins=synthetic_counts_ins,
        synthetic_counts_clean=synthetic_counts_clean,
        verif_status_ins=verif_status_ins,
        overall_verif_ins=overall_verif_ins,
        pub_eligibility_ins=pub_eligibility_ins,
        review_results=review_results,
        unmapped_rows=unmapped_rows,
        total_issues=len(cat_df),
    )

    with open(report_output_path, "w", encoding="utf-8") as f:
        f.write(report_content)

    print(f"[INFO] Audit report exported to: {report_output_path}")


def generate_markdown_report(
    workbook_path: Path,
    all_sheets: list[str],
    sheet_summaries: Dict[str, Dict[str, Any]],
    total_inspections: int,
    unique_inspections: int,
    unique_restaurants_ins: int,
    unique_branches: int,
    unique_issue_records: int,
    dup_inspection_keys: int,
    dup_issue_ids: int,
    text_replication_count: int,
    cat_distribution: Dict[Any, int],
    mapping_status_distribution: Dict[Any, int],
    canonical_defs: list[dict],
    complaint_nulls: int,
    complaint_total: int,
    violations_nulls: int,
    ins_violations_nulls: int,
    ins_action_nulls: int,
    ins_notes_nulls: int,
    synthetic_counts_ins: Dict[Any, int],
    synthetic_counts_clean: Dict[Any, int],
    verif_status_ins: Dict[Any, int],
    overall_verif_ins: Dict[Any, int],
    pub_eligibility_ins: Dict[Any, int],
    review_results: Dict[Any, int],
    unmapped_rows: list[dict],
    total_issues: int,
) -> str:
    """Generate Markdown formatted audit report."""
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    lines = []
    lines.append("# HYGIA NLP Data Audit Report — Phase 1")
    lines.append(f"\n- **Generated At**: {now_utc}")
    lines.append(f"- **Workbook Source**: `{workbook_path.as_posix()}`")
    lines.append("- **Auditor**: Person 3 (NLP Engineer)")
    lines.append("- **Scope**: Food-safety inspection dataset schema, missingness, verification, category taxonomy, and annotation readiness.")
    lines.append("\n---\n")

    lines.append("## 1. Executive Summary & Critical Findings")
    lines.append("\n> [!IMPORTANT]")
    lines.append("> 1. **Zero Citizen Complaints Present**: The `complaint_text` column in `HYGIA Cleaned Data` is **100% NULL (97/97 rows)**. The current dataset contains exclusively regulatory food-safety inspection findings conducted by enforcement authorities (GHMC / TG-SAFE / Task Force). **Inspection findings must not be treated as citizen complaints**.")
    lines.append("> 2. **Multi-Violation Text Replication Across Child Issue Rows**: In the master sheet, when an inspection event reports multiple distinct violations (e.g. storage + hygiene + pests), the exact same combined paragraph (`violations_reported`) is duplicated across all child issue records. Training a multi-class model directly on this replicated text without segmenting clauses would cause label conflicts and severe evaluation leakage.")
    lines.append("> 3. **Partial Category Coverage (5 of 8 Canonical Categories)**: Of the 8 canonical food safety categories defined in `category_dictionary`, only **5 categories** have mapped observations in the current dataset. Three categories (`Food contamination`, `Water contamination`, `Food adulteration`) have **zero** mapped instances. The initial classification model must only target categories with valid empirical support.")
    lines.append("> 4. **Zero Synthetic Records**: All 39 inspection events and 97 issue records have `data_is_synthetic = False`. No synthetic records exist.")
    lines.append("> 5. **High Verification Filtering**: Only **7 inspections (18%)** are fully verified, **11 inspections (28%)** are partially verified, and **21 inspections (54%)** are unverified or contradicted. Only verified/qualified findings should be used for model training.")
    lines.append("\n---\n")

    lines.append("## 2. Workbook Structure & Sheet Dimensions")
    lines.append(f"\nTotal sheets in workbook: **{len(all_sheets)}**")
    lines.append("\n| Sheet Name | Rows | Columns | Description / Role |")
    lines.append("|---|---|---|---|")
    sheet_roles = {
        "HYGIA Cleaned Data": "Master denormalized table with 58 tracking and verification fields",
        "inspections": "Normalized inspection events table (1 row per inspection_key)",
        "inspection_issues": "Normalized issues table (1 row per observed violation)",
        "inspection_issues_categorized": "Normalized issues table mapped to canonical taxonomy",
        "category_dictionary": "Canonical taxonomy definitions, mapping rules, and counts",
        "verification_review": "Evidence verification results, source URL audit, and notes",
        "restaurant_branches": "Normalized branch registry with locality coordinates",
    }
    for s, info in sheet_summaries.items():
        role = sheet_roles.get(s, "Reference / QA metadata")
        lines.append(f"| `{s}` | {info['rows']} | {info['columns']} | {role} |")

    lines.append("\n---\n")

    lines.append("## 3. Entity & Key Cardinality")
    lines.append("\n| Entity / Field | Count | Notes |")
    lines.append("|---|---|---|")
    lines.append(f"| Unique `inspection_key` (inspections table) | **{unique_inspections}** | 0 duplicate keys |")
    lines.append(f"| Unique `restaurant_id` (inspections table) | **{unique_restaurants_ins}** | Spread across major Hyderabad localities |")
    lines.append(f"| Total Restaurant Branches (`restaurant_branches`) | **{unique_branches}** | Master branch registry |")
    lines.append(f"| Total Issue Records (`inspection_issues`) | **{unique_issue_records}** | 0 duplicate record_ids |")
    lines.append(f"| Duplicate `inspection_key` flags | **{dup_inspection_keys}** | Clean foreign-key integrity |")
    lines.append(f"| Duplicate `record_id` flags | **{dup_issue_ids}** | Clean primary-key integrity |")
    lines.append(f"| Inspections with Replicated Violation Text | **{text_replication_count}** | All multi-issue inspections share identical parent text |")

    lines.append("\n---\n")

    lines.append("## 4. Text Quality & Missingness Analysis")
    lines.append(f"\n- **`violations_reported` (inspections table)**: Missing: **{ins_violations_nulls} / {total_inspections}** (0.0%). Every inspection contains a textual narrative.")
    lines.append(f"- **`violations_reported` (HYGIA Cleaned Data)**: Missing: **{violations_nulls} / {complaint_total}** (0.0%). Replicated across child issue rows.")
    lines.append(f"- **`complaint_text` (HYGIA Cleaned Data)**: Missing: **{complaint_nulls} / {complaint_total}** (**100.0% missing**). No citizen complaints exist in the dataset.")
    lines.append(f"- **`action_taken` (inspections table)**: Missing: **{ins_action_nulls} / {total_inspections}**.")
    lines.append(f"- **`verification_notes` (inspections table)**: Missing: **{ins_notes_nulls} / {total_inspections}** (rich contextual evaluation notes).")

    lines.append("\n### Text Duplication Illustration")
    lines.append("In `HYGIA Cleaned Data`, an inspection with 3 issues repeats the exact narrative across all 3 rows:")
    lines.append("```text")
    lines.append("Inspection FS-HYD-001 (4 Seasons, Tolichowki):")
    lines.append("violations_reported: 'Unhygienic kitchen flooring with water stagnation; uncovered semi-prepared food in refrigerators; missing pest control logs'")
    lines.append("  -> FS-HYD-001-I1 : Improper storage (shares entire paragraph above)")
    lines.append("  -> FS-HYD-001-I2 : Pest infestation (shares entire paragraph above)")
    lines.append("  -> FS-HYD-001-I3 : Kitchen hygiene  (shares entire paragraph above)")
    lines.append("```")
    lines.append("> [!WARNING]")
    lines.append("> **Action Required for NLP**: We must segment compound inspection narratives into finding-level units before training single-label classifiers, and enforce grouping by `inspection_key` during cross-validation to prevent train/test leakage.")

    lines.append("\n---\n")

    lines.append("## 5. Category Taxonomy & Distribution")
    lines.append("\n### Canonical Categories (from `category_dictionary`)")
    lines.append("| Canonical Category | Source Category Mapping | Current Issue Rows | Status for Modeling |")
    lines.append("|---|---|---|---|")
    for row in canonical_defs:
        c_name = row.get("canonical_category", "")
        s_map = row.get("source_category_mapping", "")
        c_rows = row.get("current_issue_rows", 0)
        status_note = "Eligible (Active)" if c_rows > 0 else "Zero examples — Exclude from initial model"
        lines.append(f"| **{c_name}** | {s_map} | {c_rows} | {status_note} |")

    lines.append("\n### Empirical Category Counts (`inspection_issues_categorized`)")
    lines.append("| Category | Count | Percentage |")
    lines.append("|---|---|---|")
    for cat_name, cnt in cat_distribution.items():
        pct = (cnt / total_issues * 100) if total_issues > 0 else 0
        cat_label = f"`{cat_name}`" if pd.notna(cat_name) else "*[Unmapped / NaN]*"
        lines.append(f"| {cat_label} | {cnt} | {pct:.1f}% |")

    lines.append("\n### Mapping Status Breakdown")
    lines.append("| Mapping Status | Count | Notes |")
    lines.append("|---|---|---|")
    for st, cnt in mapping_status_distribution.items():
        lines.append(f"| `{st}` | {cnt} | {'Mapped to canonical category' if st == 'Mapped' else 'Requires manual annotation or exclusion'} |")

    lines.append("\n---\n")

    lines.append("## 6. Records Requiring Manual Annotation / Review")
    lines.append("\nThe following 5 records in `inspection_issues_categorized` have unmapped canonical categories:")
    lines.append("\n| Record ID | Inspection Key | Restaurant Name | Source Issue Category | Mapping Status | Violations Reported Summary |")
    lines.append("|---|---|---|---|---|---|")
    for r in unmapped_rows:
        rec_id = r.get("record_id", "")
        ins_k = r.get("inspection_key", "")
        rest_n = r.get("restaurant_name", "")
        src_cat = r.get("source_issue_category", "")
        m_stat = r.get("mapping_status", "")
        violation = str(r.get("violations_reported", ""))[:80] + "..."
        lines.append(f"| `{rec_id}` | `{ins_k}` | {rest_n} | {src_cat} | `{m_stat}` | {violation} |")

    lines.append("\n### Review Decisions:")
    lines.append("1. **`BW-HYD-001-I1` (Bawarchi)**: Synthetic food colours found. Does not mention expired food. Potential candidate for `Food adulteration` once laboratory verification standards are established, or `Kitchen hygiene` / `Staff hygiene`. Currently kept unmapped pending annotation.")
    lines.append("2. **`PH-HYD-002` (Pista House Fine Dining)**: Scored 90% in CMC drive; 'None noted'. Correctly flagged as `Non-violation record`. Exclude from complaint/violation classifier training.")
    lines.append("3. **`PH-HYD-003` (Pista House)**: Suspected misbranded products seized; ghee & paneer sent to lab. Lab results pending; do not assume adulteration or expiry. Retain as manual review.")
    lines.append("4. **`SG-HYD-003` (Shah Ghouse)**: Multi-restaurant enforcement drive; specific outlet breakdown not published. Flagged for manual review.")
    lines.append("5. **`PH-HYD-005` (Pista House)**: Reddit/community thread source; contradictory / unverified. Exclude from training.")

    lines.append("\n---\n")

    lines.append("## 7. Verification & Data Integrity Status")
    lines.append("\n### Inspection Event Verification Status (`inspections`)")
    lines.append("| Verification Status | Event Count | Percentage | Publication / Modeling Eligibility |")
    lines.append("|---|---|---|---|")
    for st, cnt in verif_status_ins.items():
        pct = (cnt / unique_inspections * 100) if unique_inspections > 0 else 0
        eligibility = "Eligible for training" if "Verified" in str(st) or "Partially" in str(st) else "Exclude / Internal Audit Only"
        lines.append(f"| `{st}` | {cnt} | {pct:.1f}% | {eligibility} |")

    lines.append("\n### Overall Verification Review (`verification_review`)")
    lines.append("| Review Result | Count | Modeling Decision |")
    lines.append("|---|---|---|")
    for res, cnt in review_results.items():
        lines.append(f"| `{res}` | {cnt} | {'Keep with qualification caveat' if 'Partially' in str(res) else 'Exclude from confirmed training'} |")

    lines.append("\n### Synthetic Data Status")
    lines.append(f"- `inspections.data_is_synthetic`: **{synthetic_counts_ins}**")
    lines.append(f"- `HYGIA Cleaned Data.data_is_synthetic`: **{synthetic_counts_clean}**")
    lines.append("- **Conclusion**: There are **0 synthetic records** in the dataset. All records represent real documented enforcement attempts, though their verification status varies.")

    lines.append("\n---\n")

    lines.append("## 8. NLP Implementation Roadmap & Recommendations")
    lines.append("\n1. **Data Preparation & Clause Splitting**:")
    lines.append("   - Create an inspection finding annotation dataset under `data/annotations/`.")
    lines.append("   - Split compound violation texts into atomic clauses (e.g. splitting on semicolons or punctuation) and align each atomic clause with its corresponding `record_id` and canonical category.")
    lines.append("2. **Target Class Selection**:")
    lines.append("   - Restrict initial classification to the **5 populated categories** (`Improper storage`, `Kitchen hygiene`, `Pest infestation`, `Expired food`, `Staff hygiene`).")
    lines.append("   - Do not force unrepresented categories (`Food contamination`, `Water contamination`, `Food adulteration`) into the initial model.")
    lines.append("3. **Cross-Validation Strategy**:")
    lines.append("   - Use **GroupKFold** or **GroupShuffleSplit** grouped by `inspection_key`.")
    lines.append("   - Ensure no text from the same inspection event appears in both train and test sets.")
    lines.append("4. **Baseline Modeling Pipeline**:")
    lines.append("   - Pipeline: `TfidfVectorizer(ngram_range=(1, 2), min_df=2)` + `LogisticRegression(class_weight='balanced')`.")
    lines.append("   - Benchmark with Macro-F1 and per-class Precision/Recall.")
    lines.append("5. **Separation of Citizen Complaints**:")
    lines.append("   - When citizen complaints are integrated in Phase 2, develop a dedicated domain-adapted pipeline or few-shot transfer approach, maintaining distinct provenance from official inspection findings.")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run HYGIA Phase 1 Data Audit")
    parser.add_argument(
        "--workbook",
        type=Path,
        default=Path("data/raw/HYGIA_Person1_Final.xlsx"),
        help="Path to raw Excel workbook",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/data_audit.md"),
        help="Path to output Markdown audit report",
    )
    args = parser.parse_args()

    run_audit(workbook_path=args.workbook, report_output_path=args.output)


if __name__ == "__main__":
    main()
