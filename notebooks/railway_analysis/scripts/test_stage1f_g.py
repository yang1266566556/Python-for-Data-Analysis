"""Offline source-consistency and small-query recovery regression."""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import stage1_collect as base
import stage1e_followups as previous
import stage1f_assess as assessment
import stage1g_targeted as targeted
from stage1b_transfer import read_csv

ROOT=base.ROOT
ASSESSMENT=ROOT/"data/processed/assistant_stage1f_assessment_20261113_151133_462785"


class AssessmentTest(unittest.TestCase):
    def test_merge_counts_and_sources_are_not_double_counted(self):
        rows,info,completed,_,_=assessment.merge_authenticated()
        self.assertEqual((info["old_records_replaced"],info["refreshed_records"],info["later_date_records"]),(2226,2223,4818))
        self.assertEqual(len(rows),26952)
        self.assertEqual(len(completed),385)
        self.assertEqual(assessment.consistency_conflicts(rows),[])

    def test_known_service_clock_conflict_is_detected(self):
        rows,_,_,_,_=assessment.merge_authenticated()
        first=dict(rows[0]);changed=dict(first,departure_at="2026-11-18T23:59:00+08:00")
        issues=assessment.consistency_conflicts([first,changed])
        self.assertTrue(any(x["kind"]=="same_service_event_time_conflict" for x in issues))

    def test_real_target_plan_uses_arrived_stations_only(self):
        plan,protocol=assessment.plan_for_assessment(ASSESSMENT)
        frontier=read_csv(ASSESSMENT/"actual_arrival_station_frontier.csv")
        stations={x["actual_hub_station"] for x in frontier}
        self.assertEqual(len(plan),16)
        self.assertTrue(all(q["from_station"] in stations and q["to_station"]=="拉萨" for q in plan))
        self.assertEqual(len({(q["date"],q["from_station"],q["to_station"]) for q in plan}),16)

    def test_new_small_collector_replays_and_resumes_without_monkeypatching(self):
        plan,protocol=assessment.plan_for_assessment(ASSESSMENT)
        plan=plan[:2]
        protocol=dict(protocol,total_queries=2)
        primary=ROOT/"data/raw"/assessment.PRIMARY
        cp=json.loads((primary/"checkpoints/N19_N26.json").read_text(encoding="utf-8"))
        body=(ROOT/cp["source"]["raw_file"]).read_bytes()
        manifest=next((primary/"sessions").glob("*/source_manifest.json"))
        entries={e["source_id"]:e for e in json.loads(manifest.read_text(encoding="utf-8"))}
        metadata={n:(ROOT/entries[n]["raw_file"]).read_bytes() for n in ("query_page","station_dictionary","official_field_mapping")}
        calls=[]
        with tempfile.TemporaryDirectory(prefix="railway_targeted_test_") as tmp:
            project=Path(tmp)
            for name in ("scripts","data/raw","data/processed","evidence","assessment"):(project/name).mkdir(parents=True,exist_ok=True)
            for name in targeted.CODE_FILES:shutil.copy2(ROOT/"scripts"/name,project/"scripts"/name)
            base.write_json(project/"assessment/assessment_summary.json",dict(merged_csv_sha256="TEST",target_plan_sha256="TEST"))
            def offline_get(client,name,url,params=None):
                calls.append(name);data=metadata.get(name,body)
                p=client.raw_dir/(name+".bin");p.write_bytes(data)
                source=dict(source_id=name,actor="test_fixture",url=url,params=params,accessed_at="2026-11-13T15:30:00+08:00",
                            raw_file=str(p.relative_to(project)),sha256=previous.sha(p),bytes=len(data),http_status=200)
                client.manifest.append(source)
                base.write_json(client.raw_dir/"source_manifest.json",client.manifest)
                return data.decode("utf-8"),source
            with patch.object(base,"ROOT",project),patch.object(previous,"ROOT",project),patch.object(targeted,"ROOT",project),patch.object(targeted,"MARKER",project/"evidence/marker.json"),patch.object(targeted,"plan_for_assessment",return_value=(plan,protocol)),patch.object(base.SourceClient,"get",offline_get),contextlib.redirect_stdout(io.StringIO()):
                a=targeted.collect(project/"assessment",actor="assistant",max_queries=1)
                b=targeted.collect(project/"assessment",actor="assistant",max_queries=1)
                self.assertEqual((a["completed_queries"],b["completed_queries"],b["remaining_queries"]),(1,2,0))
                self.assertEqual(calls.count("T001"),1)
                self.assertEqual(calls.count("T002"),1)
                self.assertIsNone(b["blocking_error"])


if __name__=="__main__":unittest.main()
