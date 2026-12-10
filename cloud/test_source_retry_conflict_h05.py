import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from source_decode_evidence import decode_with_evidence
from test_source_decode_evidence import fake_extract,DecodeError,URL

class ConflictTests(unittest.TestCase):
    def classify(self,stderr,code=1):
        report={};runner=Mock(return_value=SimpleNamespace(returncode=code,stdout=b'jpeg' if not code else b'',stderr=stderr))
        try:decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner)
        except DecodeError as e:return e.reason,report['attempt_details'][0]['failure_stage']
        return 'DECODED',report['attempt_details'][0]['failure_stage']
    def test_warning_conflict_suppresses_404_retry(self):
        for code in (403,429,503):
            with self.subTest(code=code):self.assertEqual(self.classify(f'[http @ 0x123] [warning] HTTP error {code}\n[error] HTTP error 404 Not Found'.encode()),('OTHER','AMBIGUOUS'))
    def test_unambiguous_error_preserved(self):self.assertEqual(self.classify(b'[error] HTTP error 404 Not Found'),('UPSTREAM_NOT_FOUND','UNKNOWN'))
    def test_info_only_conflict_ignored(self):self.assertEqual(self.classify(b'[info] HTTP error 403\n[error] HTTP error 404 Not Found'),('UPSTREAM_NOT_FOUND','UNKNOWN'))
    def test_success_not_changed(self):self.assertEqual(self.classify(b'[http @ 0x123] [warning] HTTP error 403\n[error] HTTP error 404 Not Found',0),('DECODED','UNKNOWN'))
