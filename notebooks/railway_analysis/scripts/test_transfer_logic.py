"""Offline logic tests. All TEST_* records are synthetic and never experiment data."""
import copy
import unittest
from datetime import datetime, timedelta
from stage1b_transfer import build_pairs, summarize_pairs


CONFIG = {
    "first_departure_date": "2026-11-10",
    "latest_arrival_exclusive": "2026-11-15T00:00:00+08:00",
    "max_elapsed_minutes": 5760,
    "same_station_transfer_threshold_minutes": [30, 60, 90],
}


def synthetic_leg(label, source, target, departure, minutes, origin="2026-11-10"):
    start = datetime.fromisoformat(departure)
    return dict(query_id="TEST_ONLY", query_date=start.date().isoformat(),
                train_code=label, train_no=label, origin_service_date=origin,
                from_code=source, to_code=target, from_name=source, to_name=target,
                departure_at=start.isoformat(), arrival_at=(start + timedelta(minutes=minutes)).isoformat(),
                duration_min=minutes, raw_file="SYNTHETIC_TEST_FIXTURE_NOT_REAL_DATA", raw_row_index=0)


class TransferLogicTest(unittest.TestCase):
    def setUp(self):
        self.first = synthetic_leg("TEST_A", "AAA", "BBB", "2026-11-10T20:00:00+08:00", 120)
        self.second = synthetic_leg("TEST_B", "BBB", "CCC", "2026-11-10T23:00:00+08:00", 120)

    def pair(self):
        return build_pairs([self.first], [self.second], CONFIG)

    def test_wait_included_once_and_threshold_boundary(self):
        pairs = self.pair()
        self.assertEqual(pairs[0]["wait_min"], 60)
        self.assertEqual(pairs[0]["total_min"], 300)
        summaries = summarize_pairs(pairs, CONFIG, True)
        self.assertEqual([x["candidate_count"] for x in summaries], [1, 1, 0])
        self.assertEqual(summaries[1]["total_min"], 300)

    def test_departed_train_rejected(self):
        self.second = synthetic_leg("TEST_B", "BBB", "CCC", "2026-11-10T21:59:00+08:00", 120)
        self.assertEqual(self.pair()[0]["classification"], "departs_before_arrival")

    def test_cross_station_is_not_free(self):
        self.second["from_code"] = "DDD"
        self.assertEqual(self.pair(), [])

    def test_next_day_date_not_clock_only(self):
        self.second = synthetic_leg("TEST_B", "BBB", "CCC", "2026-11-11T01:00:00+08:00", 120)
        self.assertEqual(self.pair()[0]["wait_min"], 180)
        self.assertEqual(self.pair()[0]["total_min"], 420)

    def test_same_service_excluded_from_transfer_summary(self):
        self.second["train_no"] = self.first["train_no"]
        pairs = self.pair()
        self.assertEqual(pairs[0]["classification"], "same_service_needs_direct_verification")
        self.assertEqual(summarize_pairs(pairs, CONFIG, True)[0]["candidate_count"], 0)

    def test_same_code_different_origin_date_not_same_service(self):
        self.second["train_no"] = self.first["train_no"]
        self.second["origin_service_date"] = "2026-11-09"
        self.assertFalse(self.pair()[0]["same_service_identity"])

    def test_max_elapsed_and_exclusive_arrival(self):
        config = copy.deepcopy(CONFIG)
        config["max_elapsed_minutes"] = 299
        self.assertEqual(build_pairs([self.first], [self.second], config)[0]["classification"], "outside_time_window")
        config["max_elapsed_minutes"] = 300
        config["latest_arrival_exclusive"] = self.second["arrival_at"]
        self.assertEqual(build_pairs([self.first], [self.second], config)[0]["classification"], "outside_time_window")

    def test_missing_query_prevents_best_result_claim(self):
        result = summarize_pairs(self.pair(), CONFIG, False)[0]
        self.assertEqual(result["total_min"], "")
        self.assertEqual(result["status"], "incomplete_query_coverage_no_best_claim")


if __name__ == "__main__":
    unittest.main(verbosity=1)
