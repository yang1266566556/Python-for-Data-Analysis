"""Offline checks for the explicitly authorized separate-day supplement."""
import unittest
from datetime import datetime
from pathlib import Path
from stage1_collect import ROOT
import stage1n_supplement as n
import stage1m_final_links as m


class SeparateDayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan,cls.proofs,cls.legs,cls.policy=n.plan_with_evidence()

    def test_original_window_is_preserved_separately(self):
        self.assertEqual(self.policy["base_snapshot_deadline_exclusive"],"2026-11-13T21:28:30.987887+08:00")
        self.assertEqual(self.policy["supplement_start_inclusive"],"2026-11-14T00:00:00+08:00")
        self.assertEqual(self.policy["snapshot_deadline_exclusive"],"2026-11-15T00:00:00+08:00")
        self.assertFalse(self.policy["same_48hour_snapshot"])
        self.assertTrue(self.policy["original_snapshot_deadline_unchanged"])

    def test_only_authorized_two_queries(self):
        self.assertEqual([(q["date"],q["from_station"],q["to_station"]) for q in self.plan],
                         [("2026-11-20","北京西","广州南"),("2026-11-20","郑州","广州南")])
        self.assertEqual(self.policy["query_count"],2)
        self.assertEqual(len(self.proofs),6)
        self.assertNotEqual(n.MARKER,m.MARKER)

    def test_source_window_excludes_old_and_next_day(self):
        start=datetime.fromisoformat(self.policy["supplement_start_inclusive"])
        end=datetime.fromisoformat(self.policy["snapshot_deadline_exclusive"])
        for text,accepted in [("2026-11-13T23:59:59+08:00",False),("2026-11-14T00:00:00+08:00",True),
                              ("2026-11-14T23:59:59+08:00",True),("2026-11-15T00:00:00+08:00",False)]:
            self.assertEqual(start<=datetime.fromisoformat(text)<end,accepted)

    def test_matrix_rules_unchanged(self):
        expected=(ROOT/"scripts/stage1m_matrix.py").read_text(encoding="utf-8")
        expected=expected.replace('from stage1m_final_links import combined_records_for_m as combined_records','from stage1n_supplement import combined_records_for_n as combined_records')
        expected=expected.replace('_stage1m_special_','_stage1n_special_')
        expected=expected.replace('("stage1m_matrix.py","stage1m_final_links.py","stage1d_routes.py")','("stage1n_matrix.py","stage1n_supplement.py","stage1d_routes.py")')
        self.assertEqual(expected,(ROOT/"scripts/stage1n_matrix.py").read_text(encoding="utf-8"))

    def test_empty_saved_status_is_safe_without_kernel_variables(self):
        if not n.MARKER.exists():
            status=n.saved_status()
            self.assertEqual(status["completed_queries"],0);self.assertEqual(status["remaining_queries"],2)
            self.assertIsNone(status["blocking_error"])


if __name__=="__main__":unittest.main()
