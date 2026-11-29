"""Unit tests for HYGIA dataset preparation pipeline."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from src.train import build_duplicate_aware_groups


class TestDatasetPreparation(unittest.TestCase):
    """Test suite for processed findings and review datasets."""

    def setUp(self):
        self.findings_path = PROJECT_ROOT / "data" / "processed" / "inspection_findings.csv"
        self.review_path = PROJECT_ROOT / "data" / "processed" / "annotation_review.csv"

    def test_files_exist(self):
        """Verify that processed CSV artifacts exist on disk."""
        self.assertTrue(self.findings_path.exists(), f"Missing findings file at {self.findings_path}")
        self.assertTrue(self.review_path.exists(), f"Missing review file at {self.review_path}")

    def test_findings_schema_and_integrity(self):
        """Verify column structure and non-null constraints in findings dataset."""
        df = pd.read_csv(self.findings_path)
        required_cols = [
            "record_id",
            "inspection_key",
            "restaurant_id",
            "restaurant_name",
            "raw_text",
            "finding_text",
            "canonical_category",
            "verification_status",
            "data_is_synthetic",
        ]
        for col in required_cols:
            self.assertIn(col, df.columns, f"Missing required column: {col}")

        # Basic row count check
        self.assertGreater(len(df), 50, "Extracted findings count unexpectedly low")
        # Ensure finding_text and canonical_category have 0 nulls
        self.assertEqual(df["finding_text"].isna().sum(), 0, "Found null finding_text")
        self.assertEqual(df["canonical_category"].isna().sum(), 0, "Found null canonical_category")

    def test_no_synthetic_data(self):
        """Verify that all extracted findings are real observations (synthetic=False)."""
        df = pd.read_csv(self.findings_path)
        synthetic_count = df["data_is_synthetic"].sum()
        self.assertEqual(synthetic_count, 0, "Synthetic findings detected in processed data!")

    def test_canonical_categories(self):
        """Verify that all categories match the 5 populated canonical categories."""
        df = pd.read_csv(self.findings_path)
        allowed_categories = {
            "Improper storage",
            "Kitchen hygiene",
            "Pest infestation",
            "Expired food",
            "Staff hygiene",
        }
        actual_categories = set(df["canonical_category"].unique())
        self.assertEqual(
            actual_categories,
            allowed_categories,
            f"Unexpected categories in findings: {actual_categories - allowed_categories}",
        )

    def test_no_cross_category_narrative_replication(self):
        """Ensure no multi-issue inspection assigns identical text to different categories."""
        df = pd.read_csv(self.findings_path)
        grouped = df.groupby(["inspection_key", "finding_text"])["canonical_category"].nunique()
        replicated = grouped[grouped > 1]
        self.assertEqual(
            len(replicated),
            0,
            f"Identical finding_text assigned to multiple categories within inspection: {replicated.index.tolist()}",
        )

    def test_duplicate_aware_grouping(self):
        """Verify that duplicate-aware grouping eliminates cross-inspection identical text leakage."""
        df = pd.read_csv(self.findings_path)
        dup_groups, orig_cnt, dup_cnt = build_duplicate_aware_groups(df)
        self.assertEqual(orig_cnt, 32)
        self.assertEqual(dup_cnt, 29)
        # Verify that any identical finding_text belongs to exactly one dup_aware group
        df_copy = df.copy()
        df_copy["dup_group"] = dup_groups
        grouped = df_copy.groupby("finding_text")["dup_group"].nunique()
        self.assertTrue((grouped == 1).all(), "Identical text spanned across multiple duplicate-aware groups!")

    def test_review_records_content(self):
        """Verify review file structure and exclusion of non-violation records."""
        df_rev = pd.read_csv(self.review_path)
        self.assertIn("review_reason", df_rev.columns)
        self.assertGreater(len(df_rev), 0, "Review file should contain ambiguous/unmapped records")

        # Clean score inspection (PH-HYD-002) must be in review file
        clean_scores = df_rev[df_rev["review_reason"].str.contains("Non-violation", case=False, na=False)]
        self.assertGreater(len(clean_scores), 0, "Clean score record missing from review file")


if __name__ == "__main__":
    unittest.main()
