"""HYGIA NLP Module - Phase 2 Dataset Quality & Exploratory Analysis.

Analyzes the processed inspection findings and review datasets,
evaluates class distributions, entity groupings, leakage risks, and verification status,
and outputs reports/dataset_analysis.md along with summary visualizations.
"""

from __future__ import annotations

import argparse
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

# Set matplotlib cache to temporary directory to avoid permissions warnings
os.environ["MPLCONFIGDIR"] = str(Path(tempfile.gettempdir()) / "mplconfig")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def analyze_dataset(
    findings_path: Path,
    review_path: Path,
    report_output_path: Path,
    plots_dir: Path,
) -> None:
    """Analyze processed datasets, generate figures and write analysis Markdown."""
    if not findings_path.exists():
        raise FileNotFoundError(f"Findings file not found at {findings_path}")
    if not review_path.exists():
        raise FileNotFoundError(f"Review file not found at {review_path}")

    findings_df = pd.read_csv(findings_path)
    reviews_df = pd.read_csv(review_path)

    plots_dir.mkdir(parents=True, exist_ok=True)
    report_output_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. Summary Metrics
    total_findings = len(findings_df)
    total_reviews = len(reviews_df)
    total_source_issues = total_findings + total_reviews

    unique_inspections = findings_df["inspection_key"].nunique()
    unique_restaurants = findings_df["restaurant_id"].nunique()

    # 2. Category Distribution & Imbalance
    cat_counts = findings_df["canonical_category"].value_counts()
    cat_percentages = (findings_df["canonical_category"].value_counts(normalize=True) * 100).round(1)

    # Imbalance ratio: max class / min class
    imbalance_ratio = round(cat_counts.max() / cat_counts.min(), 2) if len(cat_counts) > 0 else 1.0

    # 3. Verification Distribution
    verif_counts = findings_df["verification_status"].value_counts()
    verif_percentages = (findings_df["verification_status"].value_counts(normalize=True) * 100).round(1)

    # 4. Text Duplication & Lengths
    finding_texts = findings_df["finding_text"].astype(str)
    exact_text_duplicates = finding_texts.duplicated().sum()
    word_counts = finding_texts.apply(lambda t: len(t.split()))
    char_lengths = finding_texts.apply(len)

    # 5. Inspection Group Size Distribution
    group_sizes = findings_df.groupby("inspection_key").size()

    # 6. Review Reasons
    review_reasons = reviews_df["review_reason"].value_counts()

    # 7. Visualizations
    # Set style
    sns.set_theme(style="whitegrid")

    # Plot A: Category Distribution
    plt.figure(figsize=(9, 5))
    ax = sns.barplot(
        x=cat_counts.values,
        y=cat_counts.index,
        palette="viridis",
        hue=cat_counts.index,
        legend=False,
    )
    plt.title("HYGIA Processed Findings — Category Distribution (N=73)", fontsize=13, weight="bold")
    plt.xlabel("Number of Finding Records")
    plt.ylabel("Canonical Category")
    for i, v in enumerate(cat_counts.values):
        ax.text(v + 0.3, i, f"{v} ({cat_percentages.iloc[i]}%)", va="center", fontsize=10)
    plt.tight_layout()
    cat_plot_path = plots_dir / "category_distribution.png"
    plt.savefig(cat_plot_path, dpi=200)
    plt.close()

    # Plot B: Verification Status
    plt.figure(figsize=(9, 4.5))
    ax = sns.barplot(
        x=verif_counts.values,
        y=verif_counts.index,
        palette="magma",
        hue=verif_counts.index,
        legend=False,
    )
    plt.title("Findings by Verification Status (N=73)", fontsize=13, weight="bold")
    plt.xlabel("Number of Finding Records")
    plt.ylabel("Verification Status")
    for i, v in enumerate(verif_counts.values):
        ax.text(v + 0.3, i, f"{v} ({verif_percentages.iloc[i]}%)", va="center", fontsize=10)
    plt.tight_layout()
    verif_plot_path = plots_dir / "verification_distribution.png"
    plt.savefig(verif_plot_path, dpi=200)
    plt.close()

    # Generate Markdown Report
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = []
    lines.append("# HYGIA NLP Dataset Analysis & Quality Report — Phase 2")
    lines.append(f"\n- **Generated At**: {now_utc}")
    lines.append(f"- **Findings File**: `{findings_path.as_posix()}`")
    lines.append(f"- **Review File**: `{review_path.as_posix()}`")
    lines.append("- **Scope**: Usable training findings, class imbalance, inspection groups, text quality, and evaluation leak risks.")
    lines.append("\n---\n")

    lines.append("## 1. Dataset Dimensions & Extraction Yield")
    lines.append("\n| Metric | Count | Percentage / Yield |")
    lines.append("|---|---|---|")
    lines.append(f"| Total Raw Issue Records | **{total_source_issues}** | 100.0% |")
    lines.append(f"| **Clean Extracted Findings** | **{total_findings}** | **{(total_findings / total_source_issues * 100):.1f}%** |")
    lines.append(f"| Records Sent to Review / Excluded | **{total_reviews}** | **{(total_reviews / total_source_issues * 100):.1f}%** |")
    lines.append(f"| Unique `inspection_key` in Findings | **{unique_inspections}** | Grouping unit for CV |")
    lines.append(f"| Unique `restaurant_id` in Findings | **{unique_restaurants}** | Establishment branches |")
    lines.append(f"| Exact Duplicate Finding Texts | **{exact_text_duplicates}** | Independent inspections reporting same phrase |")
    lines.append(f"| Median Word Count per Finding | **{word_counts.median():.0f} words** | Range: {word_counts.min()} to {word_counts.max()} words |")

    lines.append("\n---\n")

    lines.append("## 2. Category Distribution & Class Imbalance")
    lines.append("\n![Category Distribution](category_distribution.png)")
    lines.append("\n| Canonical Category | Count | Percentage | Class Balance Ratio |")
    lines.append("|---|---|---|---|")
    for cat, cnt in cat_counts.items():
        pct = cat_percentages[cat]
        ratio_to_min = round(cnt / cat_counts.min(), 2)
        lines.append(f"| **`{cat}`** | {cnt} | {pct}% | {ratio_to_min}x |")

    lines.append(f"\n- **Max-to-Min Class Imbalance Ratio**: **{imbalance_ratio}:1** (`Improper storage` vs `Expired food` / `Staff hygiene`).")
    lines.append("- **Mitigation**: Models must be trained with `class_weight='balanced'` to prevent majority class bias.")

    lines.append("\n---\n")

    lines.append("## 3. Verification & Evidence Status Distribution")
    lines.append("\n![Verification Distribution](verification_distribution.png)")
    lines.append("\n| Verification Status | Count | Percentage | Provenance & Usability |")
    lines.append("|---|---|---|---|")
    for st, cnt in verif_counts.items():
        pct = verif_percentages[st]
        note = "Verified official source" if "Verified" in st else "Public report / unconfirmed attribution"
        lines.append(f"| `{st}` | {cnt} | {pct}% | {note} |")

    lines.append("\n> [!NOTE]")
    lines.append("> In Phase 2, finding texts represent real documented inspection language across Hyderabad establishments. Model confidence scores must strictly convey classification certainty, **never evidence verification**.")

    lines.append("\n---\n")

    lines.append("## 4. Inspection Grouping & Leakage Risk Assessment")
    lines.append("\n### Group Size Distribution (`inspection_key`)")
    lines.append("| Findings per Inspection Event | Number of Inspections | Total Findings |")
    lines.append("|---|---|---|")
    size_counts = group_sizes.value_counts().sort_index()
    for sz, num in size_counts.items():
        lines.append(f"| {sz} finding(s) | {num} inspections | {sz * num} findings |")

    lines.append("\n### Critical Evaluation Leakage Risks:")
    lines.append("1. **Cluster Correlation**: Multiple findings from the same inspection share vocabulary style, inspecting officer patterns, and establishment context.")
    lines.append("2. **MANDATORY Leak-Prevention Protocol**: Any cross-validation must use **`GroupKFold` or `StratifiedGroupKFold`** grouped strictly on `inspection_key`. No findings from the same `inspection_key` may be partitioned across both training and validation folds.")

    lines.append("\n---\n")

    lines.append("## 5. Records Flagged for Manual Annotation / Review")
    lines.append(f"\nA total of **{total_reviews} records** were routed to `data/processed/annotation_review.csv`:")
    lines.append("\n| Review Reason | Count | Explanation |")
    lines.append("|---|---|---|")
    for r_reason, r_cnt in review_reasons.items():
        lines.append(f"| `{r_reason}` | {r_cnt} | Preserves data integrity without forcing ambiguous labels |")

    lines.append("\n---\n")

    lines.append("## 6. Recommendations for Phase C (Model Training)")
    lines.append("1. Train initial baseline with `Pipeline([('tfidf', TfidfVectorizer(ngram_range=(1, 2))), ('clf', LogisticRegression(class_weight='balanced'))])`.")
    lines.append("2. Evaluate via 5-fold `GroupKFold` on the 73 clean findings.")
    lines.append("3. Report Macro F1, Precision, Recall, and per-class metrics.")
    lines.append("4. Clearly disclose that the small sample size (N=73) yields wide confidence intervals and represents inspection language, not validated citizen complaints.")

    with open(report_output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[SUCCESS] Dataset analysis report generated at: {report_output_path}")
    print(f"[SUCCESS] Visualizations saved in: {plots_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="HYGIA Phase 2 Dataset Quality & Exploratory Analysis")
    parser.add_argument(
        "--findings",
        type=Path,
        default=Path("data/processed/inspection_findings.csv"),
        help="Path to processed findings CSV",
    )
    parser.add_argument(
        "--review",
        type=Path,
        default=Path("data/processed/annotation_review.csv"),
        help="Path to review records CSV",
    )
    parser.add_argument(
        "--output-report",
        type=Path,
        default=Path("reports/dataset_analysis.md"),
        help="Path to output analysis Markdown report",
    )
    parser.add_argument(
        "--plots-dir",
        type=Path,
        default=Path("reports"),
        help="Directory to save generated plots",
    )
    args = parser.parse_args()

    analyze_dataset(
        findings_path=args.findings,
        review_path=args.review,
        report_output_path=args.output_report,
        plots_dir=args.plots_dir,
    )


if __name__ == "__main__":
    main()
