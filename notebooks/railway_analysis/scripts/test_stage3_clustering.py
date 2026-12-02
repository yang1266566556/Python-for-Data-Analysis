"""Synthetic contracts only; never fit course-data clusters in tests."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from scipy.spatial.distance import pdist,squareform
from stage1_collect import write_csv,write_json
from stage1i_dated_schedule import sha
from stage3_algorithms import pam_swap,cluster_model,quality_metrics,partition_agreement
import stage3_clustering as cluster


class ClusteringContracts(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(7)
        self.x=np.vstack([rng.normal([v,0],.15,size=(12 if i==0 else 11,2)) for i,v in enumerate((0,5,10))])
        self.d=squareform(pdist(self.x))

    def test_pam_trace_is_monotone_deterministic_and_swap_local_optimum(self):
        before=self.d.copy();self.d.setflags(write=False)
        labels,details=pam_swap(self.d,3,seed=42);again,_=pam_swap(self.d,3,seed=42)
        np.testing.assert_array_equal(labels,again);np.testing.assert_array_equal(self.d,before)
        self.assertTrue(details["converged"]);self.assertTrue(np.all(np.diff(details["objective_trace"])<=0))
        medoids=details["medoid_indices"];cost=details["objective"]
        for old in medoids:
            for new in range(len(self.d)):
                if new in medoids:continue
                trial=[new if m==old else m for m in medoids]
                self.assertGreaterEqual(np.min(self.d[:,trial],axis=1).sum()+1e-8,cost)

    def test_three_mechanisms_support_precomputed_without_input_mutation(self):
        before=self.d.copy();self.d.setflags(write=False)
        for alg,params in (("HAC_average",dict(k=3)),("PAM",dict(k=3,seed=0)),("DBSCAN",dict(eps=.8,min_samples=3))):
            labels,info=cluster_model(alg,params,self.d);self.assertEqual(len(set(labels)),3)
            self.assertTrue(info["converged"]);np.testing.assert_array_equal(self.d,before)

    def test_noise_and_non_euclidean_indices_are_not_filled(self):
        all_noise=quality_metrics(self.d,np.full(34,-1),self.d,self.x)
        self.assertIsNone(all_noise["silhouette_input"]);self.assertEqual(all_noise["n_noise"],34)
        labels,_=pam_swap(self.d,3)
        raw=quality_metrics(self.d,labels,self.d,None);self.assertIsNone(raw["calinski_harabasz"])
        embedded=quality_metrics(self.d,labels,self.d,self.x);self.assertIsNotNone(embedded["calinski_harabasz"])
        keep=labels.copy();keep[0]=-1;partial=quality_metrics(self.d,keep,self.d,self.x)
        self.assertEqual(partial["assigned_count"],33);self.assertIsNotNone(partial["silhouette_input"])

    def test_partition_comparison_is_label_invariant_and_flags_trivial_noise(self):
        a=np.repeat([0,1,2],4);b=np.repeat([9,7,8],4);r=partition_agreement(a,b)
        self.assertAlmostEqual(r["ari_common_assigned"],1.)
        trivial=partition_agreement(np.full(12,-1),np.full(12,-1))
        self.assertEqual(trivial["ari_including_noise_as_label"],1.)
        self.assertIsNone(trivial["ari_common_assigned"]);self.assertFalse(trivial["nontrivial_all_nodes"])

    def test_saved_pipeline_resume_and_corruption_detection_on_fixtures(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);folder=root/"plan";folder.mkdir();inputs=root/"inputs";inputs.mkdir()
            ids=[f"N{i:02}" for i in range(1,35)];inventory={};reps=[];distances={}
            write_csv(inputs/"nodes_34.csv",[dict(node_id=n,representative_city="test_"+n) for n in ids],["node_id","representative_city"])
            datasets=[(f"access_{a}_alpha_{b}_n34",34) for a in (30,60,90) for b in (2,5,10)]+[(f"access_{a}_n33",33) for a in (30,60,90)]
            for dataset,n in datasets:
                rail=self.d[:n,:n];raw_path=inputs/(dataset+".csv");pd.DataFrame(rail,index=ids[:n],columns=ids[:n]).to_csv(raw_path,encoding="utf-8-sig")
                inventory[dataset]=dict(matrix_file=raw_path.name)
                variants=[("rail_time","raw",dataset in ("access_60_alpha_5_n34","access_60_n33"))]
                if dataset in ("access_60_alpha_5_n34","access_60_n33"):
                    variants.extend([("MDS","baseline",True)]+[(family,setting,setting=="baseline") for family in ("tSNE","UMAP") for setting in ("baseline","parameter_low","parameter_high","projection_seed0","projection_seed2026")])
                for family,variant,main in variants:
                    rid=family+"__"+dataset+"__"+variant;d,scale=cluster.normalize_distance(rail);matrix=rid+".csv"
                    pd.DataFrame(d,index=ids[:n],columns=ids[:n]).to_csv(folder/matrix,encoding="utf-8-sig");features=""
                    if family!="rail_time":
                        features=rid+"_features.csv";write_csv(folder/features,[dict(node_id=ids[i],x=float(self.x[i,0]/scale),y=float(self.x[i,1]/scale)) for i in range(n)],["node_id","x","y"])
                    reps.append(dict(representation_id=rid,dataset_id=dataset,family=family,node_count=n,matrix_file=matrix,features_file=features,matrix_sha256=sha(folder/matrix),main_parameter_input=main))
                    distances[rid]=d
            specs=cluster.build_specs(reps,distances);plan=dict(representations=reps,specs=specs);write_json(folder/"plan.json",plan)
            context=(folder,plan,inputs,inventory);real_model=cluster.cluster_model
            with patch.object(cluster,"ROOT",root),patch.object(cluster,"RUN_MARKER",root/"run_marker.json"),\
                 patch.object(cluster,"current_cluster_plan",return_value=context),patch.object(cluster,"code_hashes",return_value={"fixture":"synthetic"}),\
                 patch.object(cluster,"cluster_model",wraps=real_model) as factory,contextlib.redirect_stdout(io.StringIO()):
                result=cluster.run(actor="user");self.assertEqual(result["completed_runs"],len(specs));self.assertEqual(len(specs),198)
                checked=cluster.verify_and_summarize();self.assertTrue(checked["PAM_swap_local_optima_verified"])
                self.assertEqual(checked["representative_partitions"],102)
                self.assertEqual(checked["parameter_seed_stability_pairs"],176)
                self.assertEqual(checked["representation_comparisons"],183)
                calls=factory.call_count;cluster.run(actor="user");self.assertEqual(factory.call_count,calls)
                cp=Path(result["output_dir"])/(specs[0]["run_id"]+"_labels.csv")
                with cp.open('a',encoding='utf-8') as h:h.write('\n')
                with self.assertRaisesRegex(ValueError,"provenance"):cluster.verify_and_summarize()


if __name__=="__main__":unittest.main(verbosity=2)
