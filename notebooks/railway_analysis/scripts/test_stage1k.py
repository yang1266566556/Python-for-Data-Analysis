"""Offline only: real arrival evidence and unchanged-baseline acceptance."""
import unittest
from datetime import datetime, timedelta

import stage1k_residual as k
import stage1k_matrix as matrix


class ResidualPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan,cls.proofs,cls.protocol=k.make_plan()

    def test_six_queries_address_five_residual_directions(self):
        self.assertEqual(len(self.plan),6)
        self.assertEqual({p["to_city"] for p in self.plan},{"沈阳","杭州","南昌","海口","重庆"})
        self.assertEqual(sum(p["to_city"]=="海口" for p in self.plan),2)
        self.assertEqual(len({(p["date"],p["from_station"],p["to_station"]) for p in self.plan}),6)

    def test_each_query_depends_on_actual_station_and_arrival_day(self):
        for p,e in zip(self.plan,self.proofs):
            self.assertEqual(p["from_station"],e["actual_arrival_station"])
            day=datetime.fromisoformat(e["actual_arrival_at"]).date()
            self.assertIn(p["date"],{day.isoformat(),(day+timedelta(days=1)).isoformat()})
            self.assertTrue(e["origin_departure_at"].startswith("2026-11-18"))
            self.assertTrue(e["pattern_is_not_confirmed_for_query_date"])

    def test_published_arrival_not_old_service_date(self):
        proof={p["query_id"]:p for p in self.proofs}
        self.assertEqual(proof["K01"]["actual_arrival_at"],"2026-11-19T09:07:00+08:00")
        self.assertEqual(proof["K06"]["actual_arrival_at"],"2026-11-20T20:13:00+08:00")

    def test_j_source_replay_retains_record_types(self):
        rows,new,_=k.validated_j_records()
        self.assertEqual(len(rows),27028)
        self.assertEqual(len(new),64)
        self.assertEqual({r["origin_service_date"] for r in new},{"2026-11-18"})

    def test_unchanged_baseline_is_not_falsely_marked_complete(self):
        rows,_,_=k.validated_j_records()
        out=matrix.evaluate(rows,dict(test_mode="unchanged_real_J_baseline_no_six_query_results",all_six_requests_returned=False),actor="assistant")
        by_case={x["scenario"]:x for x in out["scenarios"]}
        self.assertEqual(by_case["observed_group_60"]["after_finite"],987)
        self.assertTrue(all(x["newly_found"]==0 and x["shorter"]==0 for x in out["scenarios"]))
        self.assertEqual(out["raw34_missing"],135)
        self.assertFalse(out["core32_complete"])
        self.assertFalse(out["full34_algorithm_ready"])
        self.assertTrue(out["threshold_monotonicity_passed"])


if __name__=="__main__":unittest.main()
