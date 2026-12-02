"""Regression checks for fixed parser binding, replay integrity and migration."""
import copy
import importlib
import json
import unittest
from pathlib import Path

import stage1_collect as base
import stage1c_collect as legacy_engine
import stage1c_collect_v2 as engine
import stage1c_parser_v2 as parser
import stage1c_resume_v2 as resume


class FixedParserTest(unittest.TestCase):
    def test_reloading_legacy_module_cannot_change_v2_parser(self):
        original = engine.parse_train_response
        importlib.reload(legacy_engine)
        self.assertIs(engine.parse_train_response, original)
        self.assertEqual(engine.parse_train_response.__module__, "stage1c_parser_v2")

    def test_all_675_checkpoints_replay_and_export(self):
        summary = resume.inspect_saved()
        self.assertEqual(summary["completed_queries"], 675)
        self.assertEqual(summary["remaining_queries"], 320)
        self.assertEqual(summary["train_records"], 17914)
        self.assertEqual(summary["unresolved_station_record_count"], 5)
        self.assertIsNone(summary["blocking_error"])

    def test_each_original_row_has_a_recorded_disposition(self):
        job = resume.prepare()
        for path in (job / "checkpoints").glob("*.json"):
            cp = json.loads(path.read_text(encoding="utf-8"))
            q = cp["quality"]
            self.assertEqual(q["raw_count"], q["valid_count"] + q["rejected_count"] + q["duplicate_count"]
                             + q["unavailable_count"] + q.get("unresolved_station_count", 0))
            self.assertEqual(cp["parser_version"], parser.PARSER_VERSION)

    def test_new_unknown_code_rows_excluded_but_invalid_times_still_rejected(self):
        job = resume.prepare()
        cp = json.loads((job / "checkpoints/N22_N24.json").read_text(encoding="utf-8"))
        body = json.loads((base.ROOT / cp["source"]["raw_file"]).read_bytes())
        stations = {s["station_code"]: s for s in base.parse_station_dictionary((base.ROOT / cp["station_snapshot"]["raw_file"]).read_text(encoding="utf-8"))}
        rows, _, q = parser.parse_train_response(json.dumps(body), cp["query"], stations, cp["source"])
        self.assertEqual((len(rows), q["unresolved_station_count"], q["rejected_count"]), (115, 3, 0))
        self.assertTrue(all("WNI" not in (r["from_code"], r["to_code"]) for r in rows))
        edited = copy.deepcopy(body)
        fields = edited["data"]["result"][52].split("|")
        fields[8] = "BAD_CLOCK"
        edited["data"]["result"][52] = "|".join(fields)
        self.assertGreater(parser.parse_train_response(json.dumps(edited), cp["query"], stations, cp["source"])[2]["rejected_count"], 0)

    def test_unversioned_checkpoint_is_rejected(self):
        job = resume.prepare()
        cp = json.loads(next((job / "checkpoints").glob("*.json")).read_text(encoding="utf-8"))
        cp.pop("parser_version")
        with self.assertRaisesRegex(ValueError, "parser version"):
            engine.checkpoint_valid(job, cp)


if __name__ == "__main__":
    unittest.main()
