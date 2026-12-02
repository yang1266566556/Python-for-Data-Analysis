"""Independently audit saved pilot files without network access or re-collection.

Usage: python audit_pilot.py RUN_ID
Writes only a new, timestamped evidence directory; never modifies a user run.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TZ = timezone(timedelta(hours=8))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def audit(run_id):
    if Path(run_id).name != run_id or not run_id.startswith("user_pilot_"):
        raise ValueError("Expected a user_pilot_* directory name")
    raw, processed = ROOT / "data/raw" / run_id, ROOT / "data/processed" / run_id
    summary = json.loads((processed / "pilot_summary.json").read_text(encoding="utf-8"))
    manifest = json.loads((raw / "source_manifest.json").read_text(encoding="utf-8"))
    metadata = json.loads((raw / "run_metadata.json").read_text(encoding="utf-8"))
    trains = read_csv(processed / "pilot_train_records.csv")
    quality = read_csv(processed / "pilot_query_quality.csv")
    issues = read_csv(processed / "cleaning_issues.csv")
    checks, failures = [], []

    def check(name, condition):
        checks.append({"check": name, "passed": bool(condition)})
        if not condition:
            failures.append(name)

    check("run_id matches", summary["run_id"] == run_id)
    check("record count matches summary", len(trains) == summary["train_record_count"])
    check("issues count matches summary", len(issues) == summary["issue_count"])
    check("protocol snapshot hash matches", hashlib.sha256((raw / "research_protocol.json").read_bytes()).hexdigest() == metadata["protocol_sha256"])
    check("metadata summary matches processed summary", metadata["summary"] == summary)
    for entry in manifest:
        payload = (ROOT / entry["raw_file"]).read_bytes()
        check(entry["source_id"] + " raw SHA256", hashlib.sha256(payload).hexdigest() == entry["sha256"])
        check(entry["source_id"] + " raw byte length", len(payload) == entry["bytes"])
    expected_counts = Counter(row["query_id"] for row in trains)
    cases = []
    by_query = {}
    for entry in manifest:
        if entry["source_id"].startswith("P"):
            by_query[entry["source_id"]] = entry
    for query in quality:
        qid = query["query_id"]
        entry = by_query[qid]
        body = json.loads((ROOT / entry["raw_file"]).read_bytes())
        check(qid + " successful raw response", body["status"] is True and body["httpstatus"] == 200)
        raw_rows = body["data"]["result"]
        check(qid + " original result count", len(raw_rows) == int(query["raw_count"]))
        check(qid + " accepted CSV count", expected_counts[qid] == int(query["valid_count"]))
        selected = [row for row in trains if row["query_id"] == qid]
        keys = set()
        for row in selected:
            index = int(row["raw_row_index"])
            f = raw_rows[index].split("|")
            label = f"{qid}[{index}] "
            check(label + "source reference", row["raw_file"] == entry["raw_file"] and row["raw_sha256"] == entry["sha256"])
            check(label + "train and endpoints", (row["train_no"], row["train_code"], row["from_code"], row["to_code"]) == (f[2], f[3], f[6], f[7]))
            check(label + "clock fields", (row["departure_clock"], row["arrival_clock"], row["duration_text"]) == (f[8], f[9], f[10]))
            h, m = map(int, f[10].split(":"))
            check(label + "minutes", int(row["duration_min"]) == h * 60 + m > 0)
            departure = datetime.fromisoformat(row["departure_at"])
            arrival = datetime.fromisoformat(row["arrival_at"])
            check(label + "elapsed timestamp", (arrival - departure).total_seconds() == int(row["duration_min"]) * 60)
            check(label + "boarding date and departure clock", departure.date().isoformat() == entry["params"]["leftTicketDTO.train_date"] == row["query_date"] and departure.strftime("%H:%M") == f[8])
            check(label + "arrival clock and day offset", arrival.strftime("%H:%M") == f[9] and (arrival.date() - departure.date()).days == int(row["arrival_day_offset"]))
            check(label + "timezone", departure.utcoffset() == arrival.utcoffset() == timedelta(hours=8))
            check(label + "origin service date", row["origin_service_date"].replace("-", "") == f[13])
            check(label + "station matching indicator", (row["same_as_requested_stations"].lower() == "true") == (f[6] == entry["params"]["leftTicketDTO.from_station"] and f[7] == entry["params"]["leftTicketDTO.to_station"]))
            key = (row["train_no"], row["query_date"], row["from_code"], row["to_code"], row["departure_clock"])
            check(label + "unique within query", key not in keys)
            keys.add(key)
        cases.append(dict(query_id=qid, from_station=query["from_station"], to_station=query["to_station"],
                          status=query["status"], raw_count=len(raw_rows), valid_count=len(selected),
                          returned_city_pairs=sorted(set((r["from_dictionary_city"], r["to_dictionary_city"]) for r in selected)),
                          cross_day_rows=sum(int(r["arrival_day_offset"]) > 0 for r in selected),
                          earlier_origin_rows=sum(r["origin_service_date"] < r["query_date"] for r in selected),
                          related_station_rows=sum(r["same_as_requested_stations"].lower() == "false" for r in selected)))
    notebook = Path(r"D:\Python for Data Analysis\notebooks\railway_stage1.ipynb")
    nb = json.loads(notebook.read_text(encoding="utf-8"))
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    output_text = "\n".join("".join(o.get("text", [])) for c in code_cells for o in c["outputs"])
    check("notebook includes matching run ID", run_id in output_text)
    check("notebook has executed code and output", all(c["execution_count"] is not None and c["outputs"] for c in code_cells))
    check("notebook has no saved errors", not any(o["output_type"] == "error" for c in code_cells for o in c["outputs"]))
    result = dict(run_id=run_id, auditor="assistant", audited_at=datetime.now(TZ).isoformat(),
                  method="offline independent CSV/raw/timestamp comparison; no re-collection",
                  passed=not failures, check_count=len(checks), failures=failures,
                  raw_files_verified=len(manifest), train_records=len(trains), query_cases=cases,
                  related_station_rows=sum(c["related_station_rows"] for c in cases),
                  earlier_origin_rows=sum(c["earlier_origin_rows"] for c in cases),
                  cross_day_rows=sum(c["cross_day_rows"] for c in cases),
                  notebook_executed_cells=len(code_cells), matrix_ready=False,
                  limitation="Internal consistency is verified, not full timetable coverage, optimal journeys, ticket availability, physical connectivity or actual punctuality.")
    target = ROOT / "evidence" / ("audit_" + run_id + "_" + datetime.now(TZ).strftime("%Y%m%d_%H%M%S_%f"))
    target.mkdir(exist_ok=False)
    (target / "audit_summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (target / "audit_checks.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8")
    (target / "railway_stage1_executed.ipynb").write_bytes(notebook.read_bytes())
    print(json.dumps({**result, "audit_dir": str(target)}, ensure_ascii=False, indent=2))
    return target


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("run_id")
    audit(args.parse_args().run_id)
