"""Synthetic fixtures only; no course-data experiments are run by these tests."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from scipy.spatial.distance import pdist,squareform

import stage2_experiments as experiments
from stage1_collect import write_csv,write_json
from stage1i_dated_schedule import sha


def fixture_inventory():
    rows=[]
    for access in (30,60,90):
        for alpha in (2,5,10):
            name=f"access_{access}_alpha_{alpha}_n34"
            rows.append(dict(dataset_id=name,node_count="34",access_min=str(access),alpha=str(alpha),baseline=str(access==60 and alpha==5),matrix_file=name+".csv"))
        name=f"access_{access}_n33"
        rows.append(dict(dataset_id=name,node_count="33",access_min=str(access),alpha="",baseline=str(access==60),matrix_file=name+".csv"))
    rows.append(dict(dataset_id="access_60_n32",node_count="32",access_min="",alpha="",baseline="False",matrix_file="access_60_n32.csv"))
    return rows


class ExperimentContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventory=fixture_inventory();cls.specs=experiments.build_specs(cls.inventory)

    def test_plan_counts_deduplication_and_legal_parameters(self):
        self.assertEqual(len(self.specs),82)
        self.assertEqual(len({s["run_id"] for s in self.specs}),82)
        self.assertEqual(sum("special_region_sensitivity" in s["tags"] for s in self.specs),36)
        self.assertEqual(sum("representative_seeds" in s["tags"] for s in self.specs),24)
        for s in self.specs:
            p=s["parameters"]
            if s["algorithm"]=="tSNE":self.assertLess(p["perplexity"],s["node_count"])
            if s["algorithm"]=="UMAP":self.assertLess(p["n_neighbors"],s["node_count"])

    def test_each_ofat_has_required_levels_with_other_parameters_fixed(self):
        for dataset in ("access_60_alpha_5_n34","access_60_n33"):
            for tag,key,expected in (("tSNE_perplexity","perplexity",{5.,10.,20.}),("tSNE_iterations","max_iter",{500,1000,2000}),
                                      ("UMAP_neighbors","n_neighbors",{5,10,20}),("UMAP_min_dist","min_dist",{0.,.1,.5}),
                                      ("MDS_n_init","n_init",{1,4,8})):
                group=[s for s in self.specs if s["dataset_id"]==dataset and tag in s["tags"]]
                self.assertEqual({s["parameters"][key] for s in group},expected)
                others=[{k:v for k,v in s["parameters"].items() if k!=key} for s in group]
                self.assertTrue(all(x==others[0] for x in others))

    def test_procrustes_and_neighborhoods_ignore_rigid_and_uniform_scale(self):
        x=np.random.default_rng(17).normal(size=(20,2));y=9*x@np.array([[0.,1.],[-1.,0.]])+40
        result=experiments.geometry_comparison(x,y)
        self.assertLess(result["procrustes_disparity"],1e-20)
        self.assertAlmostEqual(result["embedding_distance_spearman"],1.)
        self.assertAlmostEqual(result["embedding_neighbor_overlap_k5"],1.)

    def test_checkpoint_io_quality_summary_and_tamper_detection(self):
        # All coordinates/"native losses" below are explicit test fixtures.
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);inputs=root/"inputs";inputs.mkdir();baseline=root/"baseline";baseline.mkdir();plan_dir=root/"plan";plan_dir.mkdir()
            inventory=[dict(x) for x in self.inventory]
            points=np.random.default_rng(9).normal(size=(34,2))
            ids=[f"N{i:02}" for i in range(1,35)]
            import pandas as pd
            for row in inventory:
                n=int(row["node_count"]);d=squareform(pdist(points[:n]));path=inputs/row["matrix_file"]
                pd.DataFrame(d,index=ids[:n],columns=ids[:n]).to_csv(path,encoding="utf-8-sig");row["sha256"]=sha(path)
            write_csv(inputs/"nodes_34.csv",[dict(node_id=n,representative_city=n) for n in ids],["node_id","representative_city"])
            manifest=dict(common_scale_minutes=1.)
            plan=dict(protocol=dict(baseline_dir=str(baseline)),specs=self.specs)
            write_json(plan_dir/"plan.json",plan)
            # Six matching seed42 baseline files exercise authentic reuse logic.
            for dataset,n in (("access_60_alpha_5_n34",34),("access_60_n33",33)):
                for alg in ("MDS","tSNE","UMAP"):
                    name=dataset+"_"+alg+"_seed42";cp=baseline/(name+"_coordinates.csv")
                    write_csv(cp,[dict(node_id=ids[i],embedding_1=float(points[i,0]),embedding_2=float(points[i,1])) for i in range(n)],["node_id","embedding_1","embedding_2"])
                    write_json(baseline/(name+"_metrics.json"),dict(parameters=experiments.parameters_for(alg),coordinates_sha256=sha(cp),warnings=[],
                        metrics=dict(native_loss=0.,native_loss_definition="test_fixture",native_n_iter_attribute=1,seconds=.01)))
            class FakeEstimator:
                stress_=0.;kl_divergence_=0.;n_iter_=1
                def fit_transform(self,d):
                    d **= 2
                    return points[:len(d)].copy()
            marker=root/"marker.json"
            context=(plan_dir,plan,inputs,manifest,inventory)
            with patch.object(experiments,"ROOT",root),patch.object(experiments,"RUN_MARKER",marker),\
                 patch.object(experiments,"current_plan",return_value=context),\
                 patch.object(experiments,"code_hashes",return_value={"synthetic":"fixture"}),\
                 patch.object(experiments,"estimator_for",return_value=FakeEstimator()) as factory,contextlib.redirect_stdout(io.StringIO()):
                result=experiments.run(actor="user")
                self.assertEqual(result["completed_runs"],82);self.assertEqual(result["new_fits"],76);self.assertEqual(result["reused_baseline_runs"],6)
                self.assertEqual(factory.call_count,76)
                checked=experiments.verify_and_summarize()
                self.assertEqual(checked["seed_stability_pairs"],24);self.assertEqual(checked["scenario_comparisons"],36)
                before=factory.call_count;again=experiments.run(actor="user");self.assertEqual(factory.call_count,before)
                self.assertEqual(again["completed_runs"],82)
                cp=Path(result["output_dir"])/(self.specs[0]["run_id"]+"_coordinates.csv")
                with cp.open('a',encoding='utf-8') as handle:handle.write('\n')
                with self.assertRaisesRegex(ValueError,"provenance"):
                    experiments.verify_and_summarize()


if __name__=="__main__":unittest.main(verbosity=2)
