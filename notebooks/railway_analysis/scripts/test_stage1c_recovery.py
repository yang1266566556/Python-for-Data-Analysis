"""Offline checks against original quarantined response; no network requests."""
import copy
import json
import unittest

import stage1_collect as base
import stage1c_recovery as recovery


class RecoveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = base.ROOT
        parent = root / "data/raw" / recovery.PARENT_ID
        cls.cp = json.loads(next((parent / "sessions").glob("*/N07_N06_quarantined.json")).read_text(encoding="utf-8"))
        cls.payload = json.loads((root / cls.cp["source"]["raw_file"]).read_bytes())
        cls.stations = {s["station_code"]: s for s in base.parse_station_dictionary((root / cls.cp["station_snapshot"]["raw_file"]).read_text(encoding="utf-8"))}

    def parse(self, payload):
        return recovery.reviewed_parse(json.dumps(payload, ensure_ascii=False), self.cp["query"], self.stations, self.cp["source"])

    def test_missing_station_rows_remain_excluded(self):
        records, issues, quality = self.parse(self.payload)
        self.assertEqual(records, self.cp["records"])
        self.assertEqual(len(records), 137)
        self.assertEqual(quality["unresolved_station_count"], 2)
        self.assertEqual(quality["rejected_count"], 0)
        self.assertTrue(all("TAI" not in (r["from_code"], r["to_code"]) for r in records))
        self.assertTrue(all(i["severity"] == "missing_data" for i in issues))

    def test_other_field_error_is_not_hidden_by_station_issue(self):
        payload = copy.deepcopy(self.payload)
        fields = payload["data"]["result"][27].split("|")
        fields[10] = "invalid-duration"
        payload["data"]["result"][27] = "|".join(fields)
        _, _, quality = self.parse(payload)
        self.assertGreater(quality["rejected_count"], 0)
        self.assertEqual(quality["status"], "partial_parse_needs_review")

    def test_repaired_checkpoint_reconstructs_from_original_bytes(self):
        summary = recovery.inspect_saved_recovery()
        self.assertEqual(summary["completed_queries"], 195)
        self.assertEqual(summary["train_records"], 5295)
        self.assertEqual(summary["unresolved_station_record_count"], 2)
        self.assertIsNone(summary["blocking_error"])
        self.assertTrue((base.ROOT / "data/raw" / recovery.PARENT_ID / "blocked.json").exists())


if __name__ == "__main__":
    unittest.main()
