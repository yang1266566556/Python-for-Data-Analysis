"""Assistant source feasibility check; preserves all responses, no retries."""
import hashlib
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urljoin
import requests

ROOT = Path(__file__).resolve().parents[1]
TZ = timezone(timedelta(hours=8))

def save(session, directory, name, url, params=None):
    rec = dict(source_id=name, url=url, params=params, actor="assistant",
               accessed_at=datetime.now(TZ).isoformat(), publication_date=None)
    try:
        r = session.get(url, params=params, timeout=(10, 20))
        p = directory / (name + ".bin")
        p.write_bytes(r.content)
        rec.update(http_status=r.status_code, final_url=r.url,
                   raw_path=str(p.relative_to(ROOT)), bytes=len(r.content),
                   sha256=hashlib.sha256(r.content).hexdigest(),
                   content_type=r.headers.get("Content-Type"),
                   server_date=r.headers.get("Date"))
        rec["status"] = "http_response_saved"
        r.encoding = "utf-8"
        return rec, r.text
    except requests.RequestException as e:
        rec.update(status="request_failed", error=f"{type(e).__name__}: {e}")
        return rec, ""

if __name__ == "__main__":
    directory = ROOT / "data/raw" / ("assistant_followup_" + datetime.now(TZ).strftime("%Y%m%d_%H%M%S_%f"))
    directory.mkdir(parents=True, exist_ok=False)
    records = []
    with requests.Session() as session:
        rec, page = save(session, directory, "query_page", "https://kyfw.12306.cn/otn/leftTicket/init")
        records.append(rec)
        match = re.search(r"var\s+CLeftTicketUrl\s*=\s*['\"](leftTicket/query[A-Za-z]*)['\"]", page)
        if match:
            endpoint = urljoin("https://kyfw.12306.cn/otn/", match.group(1))
            for name, a, b in [("beijing_shanghai", "VNP", "AOH"), ("guangzhou_hongkong", "IZQ", "XJA")]:
                rec, body = save(session, directory, name, endpoint, {
                    "leftTicketDTO.train_date": "2026-11-10",
                    "leftTicketDTO.from_station": a,
                    "leftTicketDTO.to_station": b,
                    "purpose_codes": "ADULT",
                })
                try:
                    obj = json.loads(body)
                    rec["response_keys"] = list(obj) if isinstance(obj, dict) else []
                    rec["preview"] = str(obj)[:650]
                except ValueError:
                    rec["preview"] = body[:220]
                records.append(rec)
                if rec.get("http_status") in (401, 403, 429) or not body.lstrip().startswith("{"):
                    break
        for name, url in [
            ("query_client_js", "https://kyfw.12306.cn/otn/resources/merged/queryLeftTicket_js.js?scriptVersion=1.95055"),
            ("macau_route", "https://www.mlm.com.mo/tc/route.html"),
            ("macau_questions", "https://www.mlm.com.mo/tc/questions.html"),
            ("hk_mtr_timetable", "https://www.highspeed.mtr.com.hk/tc/ticket/timetable.html"),
        ]:
            rec, body = save(session, directory, name, url)
            rec["title"] = re.findall(r"<title[^>]*>(.*?)</title>", body, re.S)
            if name.startswith("macau"):
                rec["relevant_links"] = [s for s in re.findall(r'(?:href|src)=["\']([^"\']+)', body) if any(k in s.lower() for k in ["heng", "station", "route", "pdf", "question"])][:45]
            records.append(rec)
    (directory / "manifest.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(records, ensure_ascii=False, indent=2))
