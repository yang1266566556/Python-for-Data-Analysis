"""Offline verification only. Synthetic rows here never enter research data."""
import copy
import json
import unittest

from stage1i_dated_schedule import elapsed_minutes, published_day, validate_full_table, prior_stop_evidence


class DatedTableTests(unittest.TestCase):
    def setUp(self):
        self.plan = dict(probe_id="TEST_ONLY", train_code="TEST_ONLY", requested_date="2026-11-18")
        self.previous = [dict(station_name="拉萨", station_train_code="TEST_ONLY", start_time="23:50", arrive_time="----"),
                         dict(station_name="西宁", start_time="01:30", arrive_time="01:20"),
                         dict(station_name="测试终点", start_time="05:00", arrive_time="05:00")]
        self.rows = copy.deepcopy(self.previous)
        self.rows[1].update(running_time="01:30", arrive_day_str="次日到达")
        self.rows[2].update(running_time="5小时10分", arrive_day_str="第二日到达", start_time="----")

    def validate(self):
        return validate_full_table(json.dumps(dict(status=True, data=dict(data=self.rows))), self.plan, self.previous)

    def test_explicit_elapsed_and_day_anchor(self):
        rows, q = self.validate()
        self.assertEqual(q["lhasa_xining_min"], 90)
        self.assertEqual(q["xining_arrival"], "2026-11-19T01:20:00+08:00")
        self.assertEqual(rows[-1]["published_elapsed_min"], 310)

    def test_clock_only_is_rejected(self):
        del self.rows[1]["running_time"]
        del self.rows[1]["arrive_day_str"]
        with self.assertRaisesRegex(ValueError, "lacks both"):
            self.validate()

    def test_conflicting_day_is_rejected(self):
        self.rows[1]["arrive_day_str"] = "第三日"
        with self.assertRaisesRegex(ValueError, "day label conflict"):
            self.validate()

    def test_conflicting_clock_is_rejected(self):
        self.rows[1]["running_time"] = "01:31"
        with self.assertRaisesRegex(ValueError, "arrival clock"):
            self.validate()

    def test_date_label_alone_is_explicit_evidence(self):
        del self.rows[1]["running_time"]
        rows, _ = self.validate()
        self.assertEqual(rows[1]["date_evidence"], "published_arrival_day")

    def test_published_duration_formats(self):
        self.assertEqual(elapsed_minutes("1天2小时3分"), 1563)
        self.assertEqual(elapsed_minutes("26:03"), 1563)
        self.assertEqual(published_day("第三天"), 2)
        for invalid in ("99:99", "----", "", "约21小时"):
            with self.assertRaises(ValueError):
                elapsed_minutes(invalid)

    def test_real_previous_sources_replay(self):
        plans, stops, _ = prior_stop_evidence()
        self.assertEqual(len(plans), 3)
        self.assertEqual(sum(map(len, stops.values())), 40)
        self.assertEqual([p["requested_date"] for p in plans], ["2026-11-18"] * 3)


if __name__ == "__main__":
    unittest.main()
