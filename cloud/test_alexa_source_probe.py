import json
import unittest
from unittest.mock import Mock,patch
from datetime import datetime,timezone
import alexa_source_probe as m

class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,13,3,0,tzinfo=timezone.utc).timestamp()
        self.conf={'FREEZER_ALEXA_PROBE_ENABLED':'1',
            'FREEZER_ALEXA_PROBE_START_UTC':'2026-12-13T03:00:00Z',
            'FREEZER_ALEXA_PROBE_END_UTC':'2026-12-13T03:15:00Z'}
        self.data={'revision':1,'envelope':'fixture','expected_device_id':'123'}
        self.probe=Mock(return_value={'status':'RESPONSE_CLASSIFIED','stream':'RTSP_ADDRESS_PRESENT','snapshot':'HTTPS_ADDRESS_PRESENT','expiration_seconds':3600})
        self.unseal=patch.object(m,'unseal',return_value=json.dumps({'region':'sg','obtained_at':int(self.now)-10,'expires_in':3600}))
        self.unseal.start()
        self.addCleanup(self.unseal.stop)
        m._USED.clear()
        self.addCleanup(m._USED.clear)

    def call(self,config=None,data=None,now=None):
        return m.alexa_probe(self.data if data is None else data,b'fixture',self.conf if config is None else config,now=self.now if now is None else now,probe=self.probe)

    def test_disabled(self):
        self.assertEqual(self.call(config={})['status'],'PROBE_DISABLED')
        self.probe.assert_not_called()

    def test_expired_window(self):
        self.assertEqual(self.call(now=self.now+900)['status'],'PROBE_DISABLED')
        self.probe.assert_not_called()

    def test_oversize_window(self):
        self.conf['FREEZER_ALEXA_PROBE_END_UTC']='2026-12-13T03:15:01Z'
        self.assertEqual(self.call()['status'],'PROBE_DISABLED')

    def test_once_only(self):
        r=self.call()
        self.assertEqual(r['status'],'RESPONSE_CLASSIFIED')
        self.assertFalse(r['usable_capture_verified'])
        self.assertEqual(self.call()['status'],'PROBE_ALREADY_ATTEMPTED')
        self.probe.assert_called_once()

    def test_invalid_request(self):
        with self.assertRaisesRegex(ValueError,'SESSION_OR_ID_REJECTED'):
            self.call(data={**self.data,'expected_device_id':'bad'})
        self.probe.assert_not_called()

    def test_busy(self):
        m.CAPTURE_LOCK.acquire()
        try:
            self.assertEqual(self.call()['status'],'CAPTURE_BUSY')
        finally:
            m.CAPTURE_LOCK.release()
        self.probe.assert_not_called()

    def test_uncertain_no_retry(self):
        self.probe.side_effect=RuntimeError('fixture private data')
        self.assertEqual(self.call()['status'],'PROBE_OUTCOME_UNCERTAIN')
        self.assertEqual(self.call()['status'],'PROBE_ALREADY_ATTEMPTED')

    def test_untrusted_extra_output_dropped(self):
        self.probe.return_value={'status':'RESPONSE_CLASSIFIED','url':'https://example.invalid/private','stream':'https://example.invalid/private'}
        r=self.call()
        self.assertNotIn('url',r)
        self.assertNotIn('stream',r)

