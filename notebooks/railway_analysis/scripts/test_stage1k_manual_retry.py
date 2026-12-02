"""Local-only network behavior tests, with mocked responses in temporary files."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import requests
import stage1k_manual_retry as m


class ManualRetryTests(unittest.TestCase):
    def test_real_failure_is_reviewed_initialization_only(self):
        result = m.review_failure()
        self.assertTrue(result["initialization_timeout_verified"])
        self.assertEqual(result["old_completed_train_queries"], 0)
        self.assertFalse(result["automatic_retry"])

    def test_success_logs_timeout_tls_and_actual_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); raw=root/"raw";raw.mkdir()
            with patch.object(m,"ROOT",root):
                client=m.LongerTimeoutClient(raw,"test_only",0)
                response=Mock(status_code=200,url=m.INIT_URL,content=b"TEST_ONLY_BYTES",text="TEST_ONLY_BYTES",headers={})
                client.session.get=Mock(return_value=response)
                body,source=client.get("TEST_ONLY",m.INIT_URL)
                self.assertEqual(body,"TEST_ONLY_BYTES")
                client.session.get.assert_called_once_with(m.INIT_URL,params=None,timeout=(30,45),verify=True)
                self.assertEqual(source["sha256"],hashlib.sha256(response.content).hexdigest())
                self.assertEqual((raw/"TEST_ONLY.bin").read_bytes(),response.content)
                self.assertEqual(source["timeout_read_seconds"],45)
                client.close()

    def test_timeout_does_not_retry_and_preserves_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(m,"ROOT",root):
                client=m.LongerTimeoutClient(root,"test_only",0)
                client.session.get=Mock(side_effect=requests.ReadTimeout("TEST_ONLY_TIMEOUT"))
                with self.assertRaises(m.SourceError):client.get("TEST_ONLY",m.INIT_URL)
                self.assertEqual(client.session.get.call_count,1)
                saved=json.loads((root/"source_manifest.json").read_text(encoding="utf-8"))
                self.assertIn("ReadTimeout",saved[0]["error"])
                self.assertNotIn("http_status",saved[0])
                client.close()

    def test_http_denial_is_not_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(m,"ROOT",root):
                client=m.LongerTimeoutClient(root,"test_only",0)
                client.session.get=Mock(return_value=Mock(status_code=429,url=m.INIT_URL,content=b"TEST_ONLY_DENIAL",headers={}))
                with self.assertRaises(m.SourceError):client.get("TEST_ONLY",m.INIT_URL)
                self.assertEqual(client.session.get.call_count,1)
                self.assertEqual(json.loads((root/"source_manifest.json").read_text(encoding="utf-8"))[0]["http_status"],429)
                client.close()

    def test_no_transparent_transport_retries(self):
        with tempfile.TemporaryDirectory() as tmp:
            client=m.LongerTimeoutClient(Path(tmp),"test_only",0)
            self.assertEqual(client.session.get_adapter("https://").max_retries.total,0)
            client.close()

    def test_real_recovery_diagnostic_and_separate_marker(self):
        result=m.recovery_review()
        self.assertTrue(result["official_page_http200"])
        self.assertEqual(result["second_completed_train_queries"],0)
        self.assertNotEqual(m.marker_for(),m.marker_for(m.RECOVERY_MARKER))
        self.assertFalse(m.RECOVERY_MARKER.exists())

    def test_unknown_marker_is_rejected(self):
        with self.assertRaisesRegex(ValueError,"Unrecognized"):
            m.marker_for(m.ROOT/"evidence/unreviewed_branch.json")

    def test_diagnostic_http_denial_does_not_authorize_recovery(self):
        diagnostic=json.loads(m.NETWORK_DIAGNOSTIC.read_text(encoding="utf-8"))
        for row in diagnostic["checks"]:
            if row["stage"]=="GET_kyfw":row["detail"]="HTTP 403；TEST_ONLY_DENIAL"
        with tempfile.TemporaryDirectory() as tmp:
            fake=Path(tmp)/"TEST_ONLY_diagnostic.json"
            fake.write_text(json.dumps(diagnostic,ensure_ascii=False),encoding="utf-8")
            with patch.object(m,"NETWORK_DIAGNOSTIC",fake):
                with self.assertRaisesRegex(ValueError,"HTTP200"):
                    m.recovery_review()


if __name__=="__main__":unittest.main()
