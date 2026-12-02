"""Synthetic geographical contract tests, not course analysis results."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from stage1_collect import write_csv,write_json
import stage2_geography as geo


class GeographyContracts(unittest.TestCase):
    def test_haversine_degrees_dateline_and_zero_diagonal(self):
        d=geo.haversine_matrix([[0,0],[1,0],[179,0],[-179,0]])
        self.assertAlmostEqual(d[0,1],geo.EARTH_RADIUS_KM*np.pi/180,places=8)
        self.assertAlmostEqual(d[2,3],2*geo.EARTH_RADIUS_KM*np.pi/180,places=8)
        np.testing.assert_allclose(d,d.T);np.testing.assert_array_equal(np.diag(d),0)

    def test_aeqd_center_and_radial_distance(self):
        points=np.array([[105,35],[87,44],[121,25],[110,20]])
        xy=geo.project_aeqd(points);d=geo.haversine_matrix(points)
        np.testing.assert_allclose(xy[0],0,atol=1e-9)
        np.testing.assert_allclose(np.linalg.norm(xy,axis=1),d[0],rtol=1e-12,atol=1e-8)
        with self.assertRaisesRegex(ValueError,"antipode"):geo.project_aeqd([[-75,-35]])

    def test_similarity_recovers_scale_translation_rotation_and_reflection(self):
        a=np.random.default_rng(2).normal(size=(20,2));b=4*a@np.array([[0,1],[1,0]])+np.array([400,-200])
        aligned,residual,stats,transform=geo.similarity_alignment(a,b)
        np.testing.assert_allclose(aligned,b,atol=1e-10);self.assertLess(residual.max(),1e-10)
        self.assertTrue(transform["reflection_used"]);self.assertAlmostEqual(transform["scale_km_per_embedding_unit"],4.)

    def test_excluded_outlier_does_not_drive_network_alignment(self):
        rng=np.random.default_rng(4);a=rng.normal(size=(34,2));b=3*a+10;a[-1]=[500,900]
        mask=np.arange(34)<33;aligned,residual,stats,_=geo.similarity_alignment(a,b,mask)
        self.assertLess(stats["projected_rms_residual_km"],1e-10);self.assertGreater(residual[-1],100)

    def test_geographic_pipeline_roundtrip_12_alignments_and_tamper_check(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);inputs=root/"inputs";inputs.mkdir();ref=root/"reference";ref.mkdir();experiment=root/"experiments";experiment.mkdir()
            write_json(ref/"reference_manifest.json",dict(test_fixture=True));write_json(experiment/"protocol.json",dict(test_fixture=True))
            ids=[f"N{i:02}" for i in range(1,35)]
            ll=np.array([[85+i*1.1,22+(i%7)*2] for i in range(34)]);xy=geo.project_aeqd(ll);gd=geo.haversine_matrix(ll)
            nodes=[dict(node_id=n,representative_city="test_"+n,aeqd_x_km=str(xy[i,0]),aeqd_y_km=str(xy[i,1])) for i,n in enumerate(ids)]
            inventory=[];specs=[]
            for dataset,n in (("access_60_alpha_5_n34",34),("access_60_n33",33)):
                path=inputs/(dataset+".csv");pd.DataFrame(gd[:n,:n]/2+np.eye(n)*0,index=ids[:n],columns=ids[:n]).to_csv(path,encoding="utf-8-sig")
                inventory.append(dict(dataset_id=dataset,matrix_file=path.name))
                for model in ("MDS","MDS_nonmetric","tSNE","UMAP"):
                    name=dataset+"_"+model;points=xy[:n]/100+np.random.default_rng(len(specs)).normal(scale=.2,size=(n,2))
                    write_csv(experiment/(name+"_coordinates.csv"),[dict(node_id=ids[i],embedding_1=float(points[i,0]),embedding_2=float(points[i,1])) for i in range(n)],
                        ["node_id","embedding_1","embedding_2"])
                    specs.append(dict(run_id=name,dataset_id=dataset,algorithm="MDS" if model.startswith("MDS") else model,seed=42,
                        parameters=dict(metric_mds=model!="MDS_nonmetric"),tags=["representative_seeds"]))
            context=(root,dict(specs=specs),inputs,{},inventory)
            with patch.object(geo,"ROOT",root),patch.object(geo,"RESULT_MARKER",root/"result_marker.json"),\
                 patch.object(geo,"current_plan",return_value=context),\
                 patch.object(geo,"current_reference",return_value=(ref,{},nodes,gd)),\
                 patch.object(geo,"verify_and_summarize",return_value=dict(output_dir=str(experiment))):
                summary=geo.analyze(actor="user")
                self.assertEqual(summary["alignment_count"],12);self.assertEqual(summary["connected33_unique_pairs"],528)
                checked=geo.verify_results();self.assertEqual(checked["verified_coordinate_rows"],404)
                path=Path(summary["output_dir"])/"aligned_coordinates.csv"
                with path.open('a',encoding='utf-8') as handle:handle.write('\n')
                with self.assertRaisesRegex(ValueError,"output changed"):geo.verify_results()


if __name__=="__main__":unittest.main(verbosity=2)
