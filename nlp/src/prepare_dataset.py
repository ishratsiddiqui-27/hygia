"""HYGIA NLP Module - Phase 2 Dataset Preparation Script.

Extracts finding-level descriptions from inspection narratives,
aligning individual clauses to canonical categories while preventing
composite narrative replication, and exporting review records.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


# Canonical Category Keywords for finding extraction and disambiguation
CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Pest infestation": [
        "pest", "cockroach", "cockroaches", "fly", "flies", "houseflies",
        "insect", "insects", "rodent", "rodents", "infestation", "screens on windows",
    ],
    "Expired food": [
        "expire", "expired", "expiry", "stale", "past use-by", "unlabelled",
        "unlabeled", "batch", "manufacturing", "misbranded", "synthetic food colour",
        "synthetic food colors", "food colours", "food colors", "masala packets",
        "sauce packets", "condiments",
    ],
    "Improper storage": [
        "storage", "stored", "storing", "refrigerator", "refrigerators", "chiller",
        "cold storage", "cold-storage", "uncovered", "raw meat", "semi-prepared",
        "raw and cooked", "temperature", "containers", "defrost", "trays", "marinades",
        "warmers", "veg and non-veg",
    ],
    "Kitchen hygiene": [
        "drain", "drains", "drainage", "water stagnation", "stagnant water",
        "flooring", "floors", "walls", "ceiling", "cobwebs", "rust", "rusted",
        "utensils", "vessels", "grease", "exhaust", "dustbin", "dustbins",
        "waste bins", "clogged", "sanitation", "cleanliness", "plaster", "gutka",
        "construction area", "sewage", "wet floors",
    ],
    "Staff hygiene": [
        "medical", "fitness", "certificate", "certificates", "gloves", "hair",
        "caps", "apron", "aprons", "handlers", "handler", "fssai", "license",
        "registration", "display", "records", "logs",
    ],
}


def split_into_clauses(text: str) -> List[str]:
    """Split composite violation text into candidate finding clauses."""
    if not isinstance(text, str) or not text.strip():
        return []

    # First split on semicolons
    raw_parts = [p.strip() for p in text.split(";") if p.strip()]

    # If only 1 semicolon clause exists or some clauses are long compound sentences,
    # check for conjunctions like ', and ' or ' including '
    expanded = []
    for part in raw_parts:
        # Check for 'including'
        if " including " in part:
            subparts = re.split(r",?\s+including\s+", part)
            for sp in subparts:
                sp_clean = sp.strip(" ,.")
                if sp_clean:
                    expanded.append(sp_clean)
        elif ", and " in part:
            subparts = part.split(", and ")
            for sp in subparts:
                sp_clean = sp.strip(" ,.")
                if sp_clean:
                    expanded.append(sp_clean)
        else:
            expanded.append(part.strip(" ,."))

    return [c for c in expanded if len(c) > 3]


def score_clause_for_category(clause: str, category: str) -> int:
    """Score a text clause against category-specific keywords."""
    clause_lower = clause.lower()
    keywords = CATEGORY_KEYWORDS.get(category, [])
    score = 0
    for kw in keywords:
        if kw in clause_lower:
            score += 1
    return score


def extract_findings_for_inspection(
    inspection_row: pd.Series,
    issue_rows: pd.DataFrame,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Extract individual finding descriptions for an inspection event.

    Ensures 1-to-1 matching where possible, avoiding composite narrative replication.
    Unmatched or ambiguous records are sent to review.
    """
    findings: List[Dict[str, Any]] = []
    review_records: List[Dict[str, Any]] = []

    inspection_key = inspection_row["inspection_key"]
    restaurant_id = inspection_row["restaurant_id"]
    restaurant_name = inspection_row["restaurant_name"]
    source_type = inspection_row.get("source_type", "Regulatory Inspection")
    verification_status = inspection_row.get("verification_status", "Unverified")
    data_is_synthetic = inspection_row.get("data_is_synthetic", False)
    full_narrative = str(inspection_row.get("violations_reported", ""))

    clauses = split_into_clauses(full_narrative)

    # Track which clauses have been assigned to avoid assigning identical clause to multiple issues
    assigned_clauses: set[str] = set()

    for _, issue in issue_rows.iterrows():
        record_id = issue["record_id"]
        canonical_cat = issue.get("canonical_category")
        mapping_status = issue.get("mapping_status", "Mapped")
        source_tag = issue.get("source_issue_tag", "")
        source_cat = issue.get("source_issue_category", "")
        issue_severity = issue.get("issue_severity", "Medium")

        # 1. Non-violation check
        if mapping_status == "Non-violation record" or str(source_tag) == "Clean Inspection Score":
            review_records.append({
                "record_id": record_id,
                "inspection_key": inspection_key,
                "restaurant_id": restaurant_id,
                "restaurant_name": restaurant_name,
                "raw_text": full_narrative,
                "finding_text": full_narrative,
                "canonical_category": None,
                "source_issue_category": source_cat,
                "source_issue_tag": source_tag,
                "issue_severity": issue_severity,
                "verification_status": verification_status,
                "source_type": source_type,
                "data_is_synthetic": data_is_synthetic,
                "review_reason": "Non-violation inspection record (clean score)",
            })
            continue

        # 2. Unmapped / Manual Review in source
        if mapping_status != "Mapped" or pd.isna(canonical_cat):
            review_records.append({
                "record_id": record_id,
                "inspection_key": inspection_key,
                "restaurant_id": restaurant_id,
                "restaurant_name": restaurant_name,
                "raw_text": full_narrative,
                "finding_text": full_narrative,
                "canonical_category": None,
                "source_issue_category": source_cat,
                "source_issue_tag": source_tag,
                "issue_severity": issue_severity,
                "verification_status": verification_status,
                "source_type": source_type,
                "data_is_synthetic": data_is_synthetic,
                "review_reason": f"Unmapped source issue: {mapping_status} (ambiguous evidence)",
            })
            continue

        # 3. Match against candidate clauses
        category_str = str(canonical_cat).strip()
        candidates: List[Tuple[int, str]] = []

        for clause in clauses:
            score = score_clause_for_category(clause, category_str)
            if score > 0:
                # Penalty if clause was already assigned to another issue
                penalty = 2 if clause in assigned_clauses else 0
                adjusted_score = score - penalty
                candidates.append((adjusted_score, clause))

        candidates.sort(key=lambda x: x[0], reverse=True)

        # Evaluate candidate match
        if candidates and candidates[0][0] > 0:
            best_clause = candidates[0][1]

            # Check if this best_clause is identical to the full narrative in a multi-issue inspection
            if len(issue_rows) > 1 and best_clause.strip() == full_narrative.strip():
                review_records.append({
                    "record_id": record_id,
                    "inspection_key": inspection_key,
                    "restaurant_id": restaurant_id,
                    "restaurant_name": restaurant_name,
                    "raw_text": full_narrative,
                    "finding_text": full_narrative,
                    "canonical_category": category_str,
                    "source_issue_category": source_cat,
                    "source_issue_tag": source_tag,
                    "issue_severity": issue_severity,
                    "verification_status": verification_status,
                    "source_type": source_type,
                    "data_is_synthetic": data_is_synthetic,
                    "review_reason": "Could not isolate single-finding clause from multi-issue narrative",
                })
            else:
                assigned_clauses.add(best_clause)
                findings.append({
                    "record_id": record_id,
                    "inspection_key": inspection_key,
                    "restaurant_id": restaurant_id,
                    "restaurant_name": restaurant_name,
                    "raw_text": full_narrative,
                    "finding_text": best_clause,
                    "canonical_category": category_str,
                    "source_issue_category": source_cat,
                    "source_issue_tag": source_tag,
                    "issue_severity": issue_severity,
                    "verification_status": verification_status,
                    "source_type": source_type,
                    "data_is_synthetic": data_is_synthetic,
                    "extraction_method": "clause_keyword_alignment",
                })
        else:
            # If inspection has only 1 issue and text is non-empty, use full text if category matches
            if len(issue_rows) == 1 and len(full_narrative) > 5:
                findings.append({
                    "record_id": record_id,
                    "inspection_key": inspection_key,
                    "restaurant_id": restaurant_id,
                    "restaurant_name": restaurant_name,
                    "raw_text": full_narrative,
                    "finding_text": full_narrative,
                    "canonical_category": category_str,
                    "source_issue_category": source_cat,
                    "source_issue_tag": source_tag,
                    "issue_severity": issue_severity,
                    "verification_status": verification_status,
                    "source_type": source_type,
                    "data_is_synthetic": data_is_synthetic,
                    "extraction_method": "single_issue_direct",
                })
            else:
                review_records.append({
                    "record_id": record_id,
                    "inspection_key": inspection_key,
                    "restaurant_id": restaurant_id,
                    "restaurant_name": restaurant_name,
                    "raw_text": full_narrative,
                    "finding_text": full_narrative,
                    "canonical_category": category_str,
                    "source_issue_category": source_cat,
                    "source_issue_tag": source_tag,
                    "issue_severity": issue_severity,
                    "verification_status": verification_status,
                    "source_type": source_type,
                    "data_is_synthetic": data_is_synthetic,
                    "review_reason": f"No unambiguous clause matched keyword criteria for '{category_str}'",
                })

    return findings, review_records


def prepare_dataset(
    workbook_path: Path,
    output_findings_path: Path,
    output_review_path: Path,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Execute end-to-end dataset preparation from the source Excel workbook."""
    print(f"[INFO] Reading workbook: {workbook_path}")
    excel_file = pd.ExcelFile(workbook_path)

    ins_df = pd.read_excel(excel_file, "inspections")
    cat_df = pd.read_excel(excel_file, "inspection_issues_categorized")
    review_df = pd.read_excel(excel_file, "verification_review")
    branches_df = pd.read_excel(excel_file, "restaurant_branches")

    print(f"[INFO] Inspections: {len(ins_df)}, Categorized issues: {len(cat_df)}")

    all_findings: List[Dict[str, Any]] = []
    all_reviews: List[Dict[str, Any]] = []

    for _, ins_row in ins_df.iterrows():
        k = ins_row["inspection_key"]
        child_issues = cat_df[cat_df["inspection_key"] == k]
        f_list, r_list = extract_findings_for_inspection(ins_row, child_issues)
        all_findings.extend(f_list)
        all_reviews.extend(r_list)

    findings_df = pd.DataFrame(all_findings)
    reviews_df = pd.DataFrame(all_reviews)

    # Verify no composite text duplication for multiple categories in findings_df
    # If the same finding_text appears in the same inspection_key with different categories, flag it
    dup_check = findings_df.groupby(["inspection_key", "finding_text"])["canonical_category"].nunique()
    multi_cat_dups = dup_check[dup_check > 1]
    if not multi_cat_dups.empty:
        print(f"[WARN] Found {len(multi_cat_dups)} instances of replicated text across categories. Moving to review.")
        to_move = []
        for (i_key, f_txt) in multi_cat_dups.index:
            mask = (findings_df["inspection_key"] == i_key) & (findings_df["finding_text"] == f_txt)
            dup_rows = findings_df[mask].to_dict(orient="records")
            for dr in dup_rows:
                dr["review_reason"] = "Text identical across multiple categories within same inspection"
                all_reviews.append(dr)
            findings_df = findings_df[~mask]

    output_findings_path.parent.mkdir(parents=True, exist_ok=True)
    findings_df.to_csv(output_findings_path, index=False, encoding="utf-8")
    print(f"[SUCCESS] Exported {len(findings_df)} usable findings to: {output_findings_path}")

    output_review_path.parent.mkdir(parents=True, exist_ok=True)
    reviews_df = pd.DataFrame(all_reviews)
    reviews_df.to_csv(output_review_path, index=False, encoding="utf-8")
    print(f"[SUCCESS] Exported {len(reviews_df)} review records to: {output_review_path}")

    # Summary
    print("\n--- DATASET PREPARATION SUMMARY ---")
    print(f"Total issue rows in source: {len(cat_df)}")
    print(f"Clean finding records extracted: {len(findings_df)}")
    print(f"Records requiring manual review / excluded: {len(reviews_df)}")
    print(f"Unique inspection keys in findings: {findings_df['inspection_key'].nunique()}")
    print(f"Unique restaurants in findings: {findings_df['restaurant_id'].nunique()}")
    print("\nCategory Distribution in Extracted Findings:")
    print(findings_df["canonical_category"].value_counts())
    print("\nVerification Status Distribution in Extracted Findings:")
    print(findings_df["verification_status"].value_counts())

    return findings_df, reviews_df


def main() -> None:
    parser = argparse.ArgumentParser(description="HYGIA Phase 2: Prepare NLP Dataset")
    parser.add_argument(
        "--workbook",
        type=Path,
        default=Path("data/raw/HYGIA_Person1_Final.xlsx"),
        help="Path to raw Excel workbook",
    )
    parser.add_argument(
        "--output-findings",
        type=Path,
        default=Path("data/processed/inspection_findings.csv"),
        help="Path to output findings CSV",
    )
    parser.add_argument(
        "--output-review",
        type=Path,
        default=Path("data/processed/annotation_review.csv"),
        help="Path to output review CSV",
    )
    args = parser.parse_args()

    prepare_dataset(
        workbook_path=args.workbook,
        output_findings_path=args.output_findings,
        output_review_path=args.output_review,
    )


if __name__ == "__main__":
    main()
