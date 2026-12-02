"""Offline verification of two-link scope and reuse of the tested matrix rules."""
import unittest
from datetime import datetime
from stage1_collect import ROOT
import stage1m_final_links as m


class FinalLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan,cls.proofs,cls.legs,cls.protocol=m.plan_with_evidence()

    def test_two_exact_queries_cover_three_origins(self):
        self.assertEqual(len(self.plan),2)
        self.assertEqual({p["from_station"] for p in self.plan},{"北京西","郑州"})
        self.assertEqual({p["to_station"] for p in self.plan},{"广州南"})
        self.assertEqual({p["date"] for p in self.plan},{"2026-11-20"})
        self.assertEqual({p["origin_city"] for p in self.proofs},{"海口","拉萨","乌鲁木齐"})

    def test_actual_arrivals_and_first_departure_dates(self):
        self.assertEqual(len(self.proofs),6)
        for p in self.proofs:
            self.assertTrue(p["first_departure_at"].startswith("2026-11-18"))
            self.assertLessEqual(datetime.fromisoformat(p["arrival_at"]).date().isoformat(),p["query_date"])
            self.assertTrue(p["pattern_is_not_new_date_confirmation"])
        for p in self.legs:
            self.assertTrue(p["raw_file"])

    def test_access_and_penalty_policy_unchanged(self):
        self.assertEqual(self.protocol["access_minutes_scenarios"],[30,60,90])
        self.assertEqual(self.protocol["penalty_factors"],[2,5,10])
        self.assertEqual(self.protocol["snapshot_deadline_exclusive"],"2026-11-13T21:28:30.987887+08:00")

    def test_matrix_algorithm_identical_after_explicit_input_and_output_names(self):
        expected=(ROOT/"scripts/stage1l_matrix.py").read_text(encoding="utf-8")
        expected=expected.replace('from stage1l_access import combined_records','from stage1m_final_links import combined_records_for_m as combined_records')
        expected=expected.replace('_stage1l_special_','_stage1m_special_')
        expected=expected.replace('("stage1l_matrix.py","stage1l_access.py","stage1d_routes.py")','("stage1m_matrix.py","stage1m_final_links.py","stage1d_routes.py")')
        self.assertEqual(expected,(ROOT/"scripts/stage1m_matrix.py").read_text(encoding="utf-8"))


if __name__=="__main__":unittest.main()
