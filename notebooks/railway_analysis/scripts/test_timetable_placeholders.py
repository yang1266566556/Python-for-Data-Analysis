"""Regression checks using saved authentic responses; no network requests."""
import copy
import json
import unittest
import contextlib
import io
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
import stage1_collect as core
import stage1b_transfer as transfer
from stage1_collect import ROOT, parse_station_dictionary, parse_train_response
from stage1b_transfer import load_resume_entries, load_verified_parent

RUN = "user_stage1b_20261105_231816_900405"


class TimetablePlaceholderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = ROOT / "data/raw" / RUN
        cls.entries = {e["source_id"]: e for e in json.loads((raw / "source_manifest.json").read_text(encoding="utf-8"))}
        cls.station_map = {s["station_code"]: s for s in parse_station_dictionary((ROOT / cls.entries["station_dictionary"]["raw_file"]).read_text(encoding="utf-8"))}
        cls.source = cls.entries["X14"]
        cls.body = json.loads((ROOT / cls.source["raw_file"]).read_bytes())
        cls.query = dict(query_id="X14", date="2026-11-14", from_station="西宁", to_station="拉萨", from_code="XNO", to_code="LSO")

    def parse(self, obj=None):
        return parse_train_response(json.dumps(self.body if obj is None else obj), self.query, self.station_map, self.source)

    def test_exact_actual_placeholders_are_missing_not_valid_times(self):
        rows, issues, q = self.parse()
        self.assertEqual((q["raw_count"], q["valid_count"], q["unavailable_count"], q["rejected_count"]), (6, 4, 2, 0))
        self.assertEqual(q["status"], "partial_timetable_unavailable")
        self.assertEqual({json.loads(i["details"])["train_code"] for i in issues}, {"Z8981", "Y839"})
        self.assertTrue(all(r["departure_clock"] != "24:00" and r["duration_min"] != 5999 for r in rows))

    def test_unrecognized_24_clock_still_quarantined(self):
        obj = copy.deepcopy(self.body)
        fields = obj["data"]["result"][1].split("|")
        fields[1] = "未知状态"
        obj["data"]["result"][1] = "|".join(fields)
        _, _, q = self.parse(obj)
        self.assertEqual(q["rejected_count"], 1)
        self.assertEqual(q["status"], "partial_parse_needs_review")

    def test_invalid_identity_not_accepted_as_known_placeholder(self):
        obj = copy.deepcopy(self.body)
        fields = obj["data"]["result"][1].split("|")
        fields[6] = "NOT_A_STATION"
        obj["data"]["result"][1] = "|".join(fields)
        self.assertEqual(self.parse(obj)[2]["rejected_count"], 1)

    def test_all_four_saved_days_retain_22_valid_records(self):
        count = missing = 0
        for qid in ("X11", "X12", "X13", "X14"):
            source = self.entries[qid]
            query = dict(self.query, query_id=qid, date=source["params"]["leftTicketDTO.train_date"])
            rows, _, q = parse_train_response((ROOT / source["raw_file"]).read_text(encoding="utf-8"), query, self.station_map, source)
            count += len(rows)
            missing += q["unavailable_count"]
            self.assertEqual(q["rejected_count"], 0)
        self.assertEqual((count, missing), (22, 2))

    def test_original_249_records_unchanged(self):
        cfg = json.loads((ROOT / "config/stage1b_protocol.json").read_text(encoding="utf-8"))
        self.assertEqual(len(load_verified_parent(cfg)[0]), 249)

    def test_resume_includes_only_four_saved_train_queries(self):
        cfg = json.loads((ROOT / "config/stage1b_protocol.json").read_text(encoding="utf-8"))
        self.assertEqual(set(load_resume_entries(RUN, cfg)), {"X11", "X12", "X13", "X14"})

    def test_resume_replays_four_days_then_attempts_only_missing_query(self):
        """Isolated temp project; network disabled, outputs discarded after assertions."""
        calls = []
        with tempfile.TemporaryDirectory(prefix="railway_resume_test_") as temp:
            project = Path(temp)
            for relative in ["config", "scripts", "data/raw", "data/processed"]:
                (project / relative).mkdir(parents=True, exist_ok=True)
            for name in [RUN, "user_pilot_20261105_220920_089173"]:
                shutil.copytree(ROOT / "data/raw" / name, project / "data/raw" / name)
                shutil.copytree(ROOT / "data/processed" / name, project / "data/processed" / name)
            shutil.copy2(ROOT / "config/stage1b_protocol.json", project / "config/stage1b_protocol.json")
            for name in ("stage1_collect.py", "stage1b_transfer.py"):
                shutil.copy2(ROOT / "scripts" / name, project / "scripts" / name)

            def offline_get(client, source_id, url, params=None):
                calls.append(source_id)
                if source_id.startswith("X"):
                    raise AssertionError("Cached date must not trigger a new request")
                if source_id == "A01":
                    raise core.SourceError("TEST_ONLY_OFFLINE_STOP; no network used")
                entry = dict(self.entries[source_id])
                client.manifest.append(entry)
                return (project / entry["raw_file"]).read_text(encoding="utf-8"), entry

            class HistoricalTestClock(datetime):
                @classmethod
                def now(cls, tz=None):
                    return cls(2026, 11, 5, 23, 30, tzinfo=tz)

            # Historical fixture only: real production date guard remains enabled.
            with patch.object(core, "ROOT", project), patch.object(transfer, "ROOT", project), patch.object(transfer, "datetime", HistoricalTestClock), patch.object(core.SourceClient, "get", offline_get), contextlib.redirect_stdout(io.StringIO()):
                result = transfer.collect_stage1b(actor="assistant", resume_run=RUN)
            self.assertEqual(calls, ["query_page", "station_dictionary", "official_field_mapping", "A01"])
            self.assertEqual(result["reused_train_queries"], 4)
            self.assertEqual(result["new_train_records"], 22)
            self.assertEqual(result["unavailable_timetable_count"], 2)
            self.assertTrue(result["all_required_transfer_requests_returned"])
            self.assertFalse(result["all_required_transfer_timetables_available"])
            self.assertEqual(result["fatal_error"], "TEST_ONLY_OFFLINE_STOP; no network used")
            scenarios = transfer.read_csv(Path(result["output_dir"]) / "transfer_scenarios.csv")
            self.assertTrue(all(row["total_min"] == "" for row in scenarios))


if __name__ == "__main__":
    unittest.main()
