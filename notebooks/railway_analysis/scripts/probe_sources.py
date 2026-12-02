"""Small read-only official-source probe; not a railway experiment."""
import concurrent.futures
import hashlib
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "12306_home": "https://www.12306.cn/index/",
    "12306_query_page": "https://kyfw.12306.cn/otn/leftTicket/init",
    "12306_stations": "https://kyfw.12306.cn/otn/resources/js/framework/station_name.js",
    "hk_mtr_home": "https://www.highspeed.mtr.com.hk/tc/",
    "macau_lrt_home": "https://www.mlm.com.mo/tc/",
}


def fetch(item, directory):
    name, url = item
    record = {
        "source_id": name, "url": url, "actor": "assistant",
        "accessed_at": datetime.now(timezone(timedelta(hours=8))).isoformat(),
        "publication_date": None,
        "method": "HTTPS GET; default TLS verification; no login; no retries",
        "status": "not_attempted",
    }
    try:
        response = requests.get(url, timeout=(10, 25))
        path = directory / (name + ".bin")
        path.write_bytes(response.content)
        record.update(
            http_status=response.status_code, final_url=response.url,
            content_type=response.headers.get("Content-Type"),
            server_date=response.headers.get("Date"),
            raw_path=str(path.relative_to(ROOT)),
            sha256=hashlib.sha256(response.content).hexdigest(),
            bytes=len(response.content),
            status="http_response_saved",
        )
        response.encoding = "utf-8"
        # Inspection excerpt only: saved bytes are the authoritative response.
        record["title"] = re.findall(r"<title[^>]*>(.*?)</title>", response.text, re.S)
        record["links_preview"] = re.findall(r'(?:href|src)=["\']([^"\']+)', response.text)[:80]
    except requests.RequestException as exc:
        record.update(status="request_failed", error=f"{type(exc).__name__}: {exc}")
    return record


if __name__ == "__main__":
    run_id = datetime.now(timezone(timedelta(hours=8))).strftime("%Y%m%d_%H%M%S_%f")
    directory = ROOT / "data" / "raw" / ("assistant_source_probe_" + run_id)
    directory.mkdir(parents=True, exist_ok=False)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        records = list(executor.map(lambda item: fetch(item, directory), SOURCES.items()))
    (directory / "manifest.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(records, ensure_ascii=False, indent=2))
