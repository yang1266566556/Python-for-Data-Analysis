"""Offline source-derived segment checks. No live request or source mutation."""
import copy
import unittest
from datetime import datetime
from unittest.mock import patch

import stage1j_restore as m


class RestoredScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.links, cls.events = m.restored_records()

    def test_preserved_service_count_not_segment_count(self):
        self.assertEqual(len(self.rows), 64)
        self.assertEqual(len({r["train_no"] for r in self.rows}), 3)
        self.assertEqual(len(self.events), 40)
        self.assertEqual(len(self.links), len(self.rows))

    def test_explicit_absolute_dates_and_durations(self):
        selected = {r["train_no"]:r for r in self.rows if r["from_code"]=="LSO" and r["to_code"]=="XNO"}
        self.assertEqual(sorted(r["duration_min"] for r in selected.values()), [1277,1283,1296])
        for r in selected.values():
            self.assertTrue(r["departure_at"].startswith("2026-11-18"))
            self.assertTrue(r["arrival_at"].startswith("2026-11-19"))

    def test_every_interval_has_source_and_time_conservation(self):
        for r, link in zip(self.rows,self.links):
            minutes = (datetime.fromisoformat(r["arrival_at"])-datetime.fromisoformat(r["departure_at"])).total_seconds()/60
            self.assertEqual(minutes, r["duration_min"])
            self.assertGreater(minutes, 0)
            self.assertEqual(r["raw_file"], link["raw_file"])
            self.assertGreater(link["to_stop_index"], link["from_stop_index"])
            self.assertEqual(r["can_web_buy"], "not_verified_from_schedule_source")

    def test_no_other_origin_date_is_synthesized(self):
        self.assertEqual({r["origin_service_date"] for r in self.rows}, {"2026-11-18"})
        self.assertTrue(all(not r["copied_to_other_origin_dates"] for r in self.links))

    def test_number_change_keeps_internal_service_identity(self):
        changed = [r for r in self.rows if r["train_code"]=="Z263"]
        self.assertTrue(changed)
        self.assertEqual({r["train_no"] for r in changed}, {"880000Z2660P"})
        self.assertEqual({r["origin_service_date"] for r in changed}, {"2026-11-18"})

    def test_missing_published_dwell_is_rejected(self):
        plans, stops, sources = m.prior_stop_evidence()
        stops = copy.deepcopy(stops)
        stops["S1"][4]["stopover_time"] = "----"
        with patch.object(m,"prior_stop_evidence",return_value=(plans,stops,sources)):
            with self.assertRaisesRegex(ValueError,"Missing published stopover"):
                m.restored_records()

    def test_conflicting_published_dwell_is_rejected(self):
        plans, stops, sources = m.prior_stop_evidence()
        stops = copy.deepcopy(stops)
        stops["S1"][4]["stopover_time"] = "19分钟"
        with patch.object(m,"prior_stop_evidence",return_value=(plans,stops,sources)):
            with self.assertRaisesRegex(ValueError,"departure clock"):
                m.restored_records()


if __name__ == "__main__":
    unittest.main()
