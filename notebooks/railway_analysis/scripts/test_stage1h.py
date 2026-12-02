"""Input QA and strict stop-table evidence classification; no live requests."""
import json
import unittest
import numpy as np

from stage1h_matrix import matrix_diagnostics, verified_input
from stage1h_stop_table_probe import probe_plan, inspect_body


class MatrixAndEvidenceTest(unittest.TestCase):
    def test_directed_matrix_preserved_and_symmetrization_explicit(self):
        a=np.array([[0,2,4],[6,0,2],[4,2,0]],dtype=float)
        before=a.copy()
        s,q=matrix_diagnostics(a)
        np.testing.assert_array_equal(a,before)
        self.assertEqual(s[0,1],4)
        self.assertEqual(q["direction_difference_max_min"],4)
        self.assertTrue(q["symmetric_after_mean"])

    def test_missing_and_negative_times_are_rejected(self):
        for a in (np.array([[0,np.nan],[1,0]]),np.array([[0,-1],[2,0]]),np.array([[0,0],[2,0]])):
            with self.assertRaises(ValueError):matrix_diagnostics(a)

    def test_triangle_diagnostic_matches_known_three_point_example(self):
        _,q=matrix_diagnostics([[0,1,5],[1,0,1],[5,1,0]])
        self.assertEqual(q["triangle_inequality_violations_ordered_triples"],2)
        self.assertGreater(q["gram_negative_eigenvalues"],0)
        _,euclidean=matrix_diagnostics([[0,1,2],[1,0,1],[2,1,0]])
        self.assertEqual(euclidean["triangle_inequality_violations_ordered_triples"],0)
        self.assertEqual(euclidean["gram_negative_eigenvalues"],0)

    def test_real_16_query_batch_and_all_merge_inputs_replay(self):
        rows,info=verified_input()
        self.assertEqual(info["target_queries_verified"],16)
        self.assertEqual(info["target_valid_records"],12)
        self.assertEqual(len(rows),26964)
        self.assertEqual(info["source_conflicts"],0)

    def test_stop_probe_plan_comes_from_saved_missing_services(self):
        p=probe_plan()
        self.assertEqual([q["train_code"] for q in p],["Z22","Z166","Z266"])
        self.assertTrue(all(q["requested_date"]=="2026-11-18" and q["from_code"]=="LSO" for q in p))

    def test_candidate_clocks_do_not_authorize_matrix_fill(self):
        plan=probe_plan()[0]
        payload=dict(status=True,data=dict(data=[
            dict(station_name="拉萨",start_time="10:00",arrive_time="----",station_no="01"),
            dict(station_name="西宁",start_time="09:10",arrive_time="09:00",arrive_day_str="次日",station_no="05")]))
        _,q=inspect_body(json.dumps(payload),plan)
        self.assertTrue(q["lhasa_and_xining_clocks_present"])
        self.assertFalse(q["matrix_fill_permitted"])
        payload["data"]["data"][0]["start_time"]="24:00"
        self.assertFalse(inspect_body(json.dumps(payload),plan)[1]["lhasa_and_xining_clocks_present"])


if __name__=="__main__":unittest.main()
