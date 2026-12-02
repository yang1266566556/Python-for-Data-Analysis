"""Offline regression tests; temporary replay outputs are never research results."""
import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import stage1_collect as base
import stage1c_collect as collection
from stage1b_transfer import read_csv
from stage1c_review import conservative_bound

ROOT = base.ROOT


class Stage1CTest(unittest.TestCase):
    def test_lower_bound_proof_and_nonproof(self):
        latest = datetime.fromisoformat("2026-11-10T19:48:00+08:00")
        self.assertEqual(conservative_bound("2026-11-14", latest), 4572)
        self.assertGreater(conservative_bound("2026-11-14", latest), 2075)
        self.assertLess(conservative_bound("2026-11-11", latest), 2075)
        self.assertEqual(conservative_bound("2026-11-10", latest), 0)

    def test_plan_has_both_directions_no_core_self_pairs(self):
        cfg = json.loads(collection.CONFIG_PATH.read_text(encoding="utf-8"))
        plan = collection.make_plan(cfg, read_csv(ROOT / cfg["node_file"]))
        core = [q for q in plan if q["role"] == "core_direct_screen"]
        keys = {(q["from_node"], q["to_node"]) for q in core}
        self.assertEqual(len(keys), 992)
        self.assertTrue(all(a != b and (b, a) in keys for a, b in keys))
        self.assertTrue(all("N33" not in (a, b) and "N34" not in (a, b) for a, b in keys))
        self.assertEqual(len(plan), 995)

    def test_checkpoints_resume_and_tamper_detection(self):
        # Replay authenticated saved responses only inside an isolated temporary root.
        # No network, no user's production checkpoints modified or falsely relabeled.
        probe = ROOT / "data/raw/assistant_stage1c_20261111_174849_996644"
        cp1 = json.loads((probe / "checkpoints/N01_N09.json").read_text(encoding="utf-8"))
        cp2 = json.loads((probe / "checkpoints/N09_N01.json").read_text(encoding="utf-8"))
        initial_manifest = next((probe / "sessions").glob("*/source_manifest.json"))
        metadata = {e["source_id"]: e for e in json.loads(initial_manifest.read_text(encoding="utf-8"))}
        source_bytes = {k: (ROOT / v["raw_file"]).read_bytes() for k, v in metadata.items()}
        queries = []
        with tempfile.TemporaryDirectory(prefix="railway_stage1c_test_") as tmp:
            project = Path(tmp)
            cfg = json.loads(collection.CONFIG_PATH.read_text(encoding="utf-8"))
            for sub in ("config", "scripts", "data/raw", "data/processed"):
                (project / sub).mkdir(parents=True, exist_ok=True)
            for rel in (cfg["node_file"], cfg["candidate_station_file"]):
                (project / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / rel, project / rel)
            cfg_path = project / "config/test_config.json"
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            for name in ("stage1c_collect.py", "stage1_collect.py", "stage1b_transfer.py"):
                shutil.copy2(ROOT / "scripts" / name, project / "scripts" / name)

            def replay(client, source_id, url, params=None):
                queries.append(source_id)
                data = source_bytes[source_id]
                path = client.raw_dir / (source_id + ".bin")
                path.write_bytes(data)
                source = dict(metadata[source_id], raw_file=str(path.relative_to(project)), actor="test_fixture")
                source["sha256"] = hashlib.sha256(data).hexdigest()
                source["params"] = params
                client.manifest.append(source)
                base.write_json(client.raw_dir / "source_manifest.json", client.manifest)
                return data.decode("utf-8"), source

            with patch.object(collection, "ROOT", project), patch.object(base, "ROOT", project), patch.object(collection, "CONFIG_PATH", cfg_path), patch.object(base.SourceClient, "get", replay), contextlib.redirect_stdout(io.StringIO()):
                first = collection.collect(actor="assistant", max_queries=1)
                self.assertEqual(first["completed_queries"], 1)
                second = collection.collect(actor="assistant", job_dir=first["job_dir"], max_queries=1)
                self.assertEqual(second["completed_queries"], 2)
                self.assertEqual(queries.count("N01_N09"), 1)
                self.assertEqual(queries.count("N09_N01"), 1)
                long_rows = read_csv(Path(second["output_dir"]) / "direct_screen_34x34_long.csv")
                self.assertEqual(len(long_rows), 34 * 34)
                self.assertTrue(all(r["observed_direct_min_minutes"] == "0" for r in long_rows if r["from_node"] == r["to_node"]))
                self.assertTrue(any(r["status"] == "not_collected" and r["observed_direct_min_minutes"] == "" for r in long_rows))
                cp_path = Path(first["job_dir"]) / "checkpoints/N01_N09.json"
                cp = json.loads(cp_path.read_text(encoding="utf-8"))
                cp["records"][0]["duration_min"] += 1
                base.write_json(cp_path, cp)
                with self.assertRaisesRegex(ValueError, "differs from raw"):
                    collection.export_job(first["job_dir"])


if __name__ == "__main__":
    unittest.main()
