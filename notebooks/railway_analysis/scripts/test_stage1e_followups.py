"""No-network regression of plan, checkpoint resume and source isolation."""
import contextlib
import copy
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import stage1_collect as base
import stage1e_followups as subject

ROOT = base.ROOT


class FollowupCollectorTest(unittest.TestCase):
    def test_real_user_plan_count_and_dates(self):
        plan, info = subject.plan_followups()
        self.assertEqual((info["refresh_count"], info["followup_count"], len(plan)), (68,436,504))
        self.assertEqual(plan[0]["primary_query_id"], "N26_N29")
        self.assertEqual(info["plan_date_counts"], {"2026-11-18":68,"2026-11-19":240,"2026-11-20":196})

    def test_source_deadline_not_bypassed(self):
        plan, protocol = subject.plan_followups()
        protocol["snapshot_deadline_exclusive"] = (datetime.now(base.TZ)-timedelta(seconds=1)).isoformat()
        with self.assertRaisesRegex(ValueError, "snapshot span ended"):
            subject._check_time(plan, protocol)

    def test_replay_then_resume_does_not_repeat_and_does_not_overwrite_primary(self):
        primary = ROOT/"data/raw"/subject.PRIMARY
        cp_refresh=json.loads((primary/"checkpoints/N26_N29.json").read_text(encoding="utf-8"))
        cp_valid=json.loads((primary/"checkpoints/N19_N32.json").read_text(encoding="utf-8"))
        session=next((primary/"sessions").glob("*/source_manifest.json"))
        meta={e["source_id"]:e for e in json.loads(session.read_text(encoding="utf-8"))}
        metadata_bytes={name:(ROOT/meta[name]["raw_file"]).read_bytes() for name in ["query_page","station_dictionary","official_field_mapping"]}
        refresh_body=(ROOT/cp_refresh["source"]["raw_file"]).read_bytes()
        valid_body=(ROOT/cp_valid["source"]["raw_file"]).read_bytes()
        empty_body=json.dumps(dict(status=True,httpstatus=200,data=dict(result=[],map={}))).encode()
        full_plan,info=subject.plan_followups()
        plan=[dict(full_plan[0]),dict(query_id="F0001",role="followup_date",primary_query_id="",date="2026-11-19",from_city="广州",to_city="香港",from_station="广州南",to_station="香港西九龙",reason="SYNTHETIC_TEST_ONLY"),
              dict(query_id="F0002",role="followup_date",primary_query_id="",date="2026-11-19",from_city="西宁",to_city="拉萨",from_station="西宁",to_station="拉萨",reason="SYNTHETIC_TEST_ONLY")]
        info=dict(info,total_queries=3,snapshot_deadline_exclusive=(datetime.now(base.TZ)+timedelta(hours=1)).isoformat())
        calls=[]
        with tempfile.TemporaryDirectory(prefix="railway_followup_test_") as tmp:
            project=Path(tmp)
            for d in ["scripts","data/raw","data/processed","evidence"]:(project/d).mkdir(parents=True,exist_ok=True)
            for name in subject.CODE_FILES:shutil.copy2(ROOT/"scripts"/name,project/"scripts"/name)
            target=project/"data/raw"/subject.PRIMARY/"checkpoints/N26_N29.json"
            target.parent.mkdir(parents=True)
            target.write_bytes((primary/"checkpoints/N26_N29.json").read_bytes())
            before=hashlib.sha256(target.read_bytes()).hexdigest()

            def offline_get(client,name,url,params=None):
                calls.append(name)
                payload=metadata_bytes.get(name)
                if payload is None:payload={"R_N26_N29":refresh_body,"F0001":valid_body,"F0002":empty_body}[name]
                p=client.raw_dir/(name+".bin");p.write_bytes(payload)
                source=dict(source_id=name,actor="test_fixture_only",url=url,params=params,http_status=200,
                            accessed_at=datetime.now(base.TZ).isoformat(),raw_file=str(p.relative_to(project)),sha256=hashlib.sha256(payload).hexdigest(),bytes=len(payload))
                client.manifest.append(source);base.write_json(client.raw_dir/"source_manifest.json",client.manifest)
                return payload.decode("utf-8"),source

            with patch.object(subject,"ROOT",project),patch.object(base,"ROOT",project),patch.object(subject,"MARKER",project/"evidence/marker.json"),patch.object(subject,"plan_followups",return_value=(plan,info)),patch.object(base.SourceClient,"get",offline_get),contextlib.redirect_stdout(io.StringIO()):
                first=subject.collect(actor="assistant",max_queries=1)
                self.assertEqual((first["completed_queries"],first["unavailable_timetable_records"]),(1,6))
                second=subject.collect(actor="assistant",max_queries=2)
                self.assertEqual((second["completed_queries"],second["remaining_queries"],second["train_records"]),(3,0,63))
                self.assertEqual(calls.count("R_N26_N29"),1)
                self.assertEqual(calls.count("F0001"),1)
                self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(),before)
                self.assertIsNone(second["blocking_error"])
                # Altered saved parsed data must fail the raw-response replay.
                cp_path=Path(second["job_dir"])/"checkpoints/F0001.json"
                cp=json.loads(cp_path.read_text(encoding="utf-8"));cp["records"][0]["duration_min"]+=1
                base.write_json(cp_path,cp)
                with self.assertRaisesRegex(ValueError,"differs"):
                    subject.export(second["job_dir"])


if __name__ == "__main__":
    unittest.main()
