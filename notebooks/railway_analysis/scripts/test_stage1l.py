"""Offline model-boundary tests. Synthetic matrices/services stay in tests."""
import unittest
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
import numpy as np
from stage1_collect import TZ
from stage1d_routes import TemporalGraph
from stage1l_matrix import access_finish,origin_access_start,taipei_penalty,station_seed_shortest
from stage1l_access import access_plan,base_records
import stage1l_matrix as model
from stage1_collect import ROOT,TRAIN_FIELDS,write_csv
from stage1b_transfer import read_csv


def at(text):return datetime.fromisoformat(text+"+08:00")


class SpecialRegionTests(unittest.TestCase):
    def test_port_closed_wait_is_explicit(self):
        end,wait=access_finish(at("2026-11-19T01:30:00"),60)
        self.assertEqual(end,at("2026-11-19T07:00:00"));self.assertEqual(wait,270)

    def test_access_cannot_run_past_closing(self):
        end,wait=access_finish(at("2026-11-19T00:30:00"),60)
        self.assertEqual(end,at("2026-11-19T07:00:00"));self.assertEqual(wait,330)

    def test_midnight_is_open_and_end_at_one_allowed(self):
        end,wait=access_finish(at("2026-11-18T23:50:00"),60)
        self.assertEqual(end,at("2026-11-19T00:50:00"));self.assertEqual(wait,0)
        self.assertEqual(access_finish(at("2026-11-19T00:00:00"),60)[0],at("2026-11-19T01:00:00"))

    def test_origin_date_and_opening_filter(self):
        self.assertIsNone(origin_access_start(at("2026-11-18T06:30:00"),60,"2026-11-18"))
        self.assertIsNone(origin_access_start(at("2026-11-18T00:30:00"),60,"2026-11-18"))
        self.assertEqual(origin_access_start(at("2026-11-18T07:00:00"),60,"2026-11-18"),at("2026-11-18T06:00:00"))

    def test_penalty_only_changes_structural_mask(self):
        raw=np.array([[0.,5.,np.inf],[7.,0.,np.inf],[np.inf,np.inf,0.]])
        original=raw.copy();mask=np.isinf(raw)
        changed=taipei_penalty(raw,mask,70)
        self.assertTrue(np.array_equal(raw,original));self.assertTrue(np.all(changed[mask]==70))
        self.assertTrue(np.array_equal(changed[~mask],raw[~mask]))

    def test_ordinary_missing_is_never_penalized(self):
        raw=np.array([[0.,np.nan,np.inf],[5.,0.,np.inf],[np.inf,np.inf,0.]])
        with self.assertRaisesRegex(ValueError,"Ordinary missing"):taipei_penalty(raw,np.isinf(raw),70)

    def test_macao_station_seed_includes_access_cost(self):
        def leg(dep,arr):return dict(from_code="TEST_GATEWAY",to_code="TEST_CORE",from_dictionary_city="珠海",to_dictionary_city="广州",train_no=dep,
                                     origin_service_date="2026-11-18",departure_at="2026-11-18T"+dep+":00+08:00",arrival_at="2026-11-18T"+arr+":00+08:00",duration_min=60)
        rows=[leg("06:30","07:30"),leg("07:30","08:30")]
        g=TemporalGraph(rows,"2026-11-18",60,"2026-11-23T00:00:00+08:00")
        d,_=station_seed_shortest(g,rows,"TEST_GATEWAY",60)
        self.assertEqual(d[g.arrivals[0]],float("inf"));self.assertEqual(d[g.arrivals[1]],120)

    def test_real_sources_and_five_query_scope(self):
        rows,_=base_records();self.assertEqual(len(rows),27535)
        plan,protocol=access_plan();self.assertEqual(len(plan),5)
        self.assertEqual(protocol["penalty_factors"],[2,5,10])
        self.assertEqual(protocol["access_minutes_scenarios"],[30,60,90])
        self.assertTrue(protocol["access_minutes_are_assumptions"])

    def test_complete_fixture_creates_nine_finite_matrices_in_temporary_directory(self):
        # Entire synthetic fixture and all generated outputs are temporary.
        # No fake train record is written into the study's data directories.
        raw=ROOT/"data/raw"/model.PRIMARY
        cfg=json.loads((raw/"protocol.json").read_text(encoding="utf-8"))
        nodes=read_csv(raw/"nodes.csv")
        core=[n for n in nodes if n["representative_city"] in cfg["anchor_stations"]]
        hub=next(n for n in core if n["representative_city"]=="广州")
        specs=[]
        for n in core:
            if n!=hub:specs.extend([(n,hub,"08:00","08:01"),(hub,n,"09:02","09:03")])
        gateway=dict(node_id="TEST_GATEWAY",representative_city="珠海")
        specs.extend([(gateway,hub,"08:00","08:01"),(hub,gateway,"09:02","09:03")])
        rows=[]
        for i,(a,b,d,t) in enumerate(specs):
            row={k:"" for k in TRAIN_FIELDS}
            row.update(query_id="TEST_ONLY",query_date="2026-11-18",train_no="TEST_ONLY_"+str(i),train_code="TEST_ONLY_"+str(i),
                       origin_service_date="2026-11-18",from_code=a["node_id"],to_code=b["node_id"],
                       from_name="珠海" if a==gateway else "TEST_"+a["node_id"],to_name="珠海" if b==gateway else "TEST_"+b["node_id"],
                       from_dictionary_city=a["representative_city"],to_dictionary_city=b["representative_city"],
                       departure_at=f"2026-11-18T{d}:00+08:00",arrival_at=f"2026-11-18T{t}:00+08:00",duration_min=1,
                       measurement_kind="TEST_ONLY_SYNTHETIC_FIXTURE")
            rows.append(row)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);fixture_raw=root/"data/raw"/model.PRIMARY;fixture_raw.mkdir(parents=True)
            (root/"data/processed").mkdir()
            for name in ("protocol.json","nodes.csv"):shutil.copy2(raw/name,fixture_raw/name)
            (root/"scripts").mkdir()
            for name in ("stage1l_matrix.py","stage1l_access.py","stage1d_routes.py"):shutil.copy2(ROOT/"scripts"/name,root/"scripts"/name)
            cdir=root/"fixture_core";cdir.mkdir()
            ids=[n["node_id"] for n in core]
            write_csv(cdir/"core32_directed_minutes.csv",[dict(node_id=a,**{b:0 if a==b else 1000 for b in ids}) for a in ids],["node_id"]+ids)
            protocol=dict(access_minutes_scenarios=[30,60,90],penalty_factors=[2,5,10],source_registry_sha256="TEST_ONLY")
            with patch.object(model,"ROOT",root),patch.object(model,"combined_records",return_value=(rows,cdir,protocol,{"fixture":"TEST_ONLY"})):
                result=model.run(actor="assistant")
            self.assertTrue(result["full34_algorithm_ready"])
            self.assertEqual(result["generated_full34_matrices"],9)
            out=Path(result["output_dir"])
            self.assertFalse(read_csv(out/"ordinary_missing_pairs.csv"))
            for item in read_csv(out/"matrix_input_catalog.csv"):
                data=read_csv(out/item["directed_csv"])
                array=np.array([[float(v) for k,v in row.items() if k!="node_id"] for row in data])
                self.assertEqual(array.shape,(34,34));self.assertTrue(np.isfinite(array).all())


if __name__=="__main__":unittest.main()
