import io
import unittest
import urllib.error
from unittest.mock import patch
import playlist_probe as p

ROOT = 'https://sg01.livestreaming.io.mi.com/hlstranscoder/demo/playlist.m3u8'
VARIANT = 'https://sg01.livestreaming.io.mi.com/hlstranscoder/demo/child.m3u8'
MASTER = b'#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=25000\nchild.m3u8\n'
MEDIA = b'#EXTM3U\n#EXTINF:6,\nchunk.ts\n'

class Opener:
    def __init__(self, *bodies):
        self.choices = list(bodies)
        self.calls = []
    def open(self, req, timeout):
        self.calls.append(req.full_url)
        value = self.choices.pop(0)
        if isinstance(value, Exception):
            raise value
        return io.BytesIO(value)

class TestProbe(unittest.TestCase):
    def test_root(self):
        o=Opener(MEDIA)
        self.assertEqual(p.check(ROOT,o),{'status':'MEDIA_PLAYLIST_READY','stage':'ROOT','segment_count':1})
        self.assertEqual(o.calls,[ROOT])
    def test_variant_no_video(self):
        o=Opener(MASTER,MEDIA)
        self.assertEqual(p.check(ROOT,o)['stage'],'VARIANT')
        self.assertEqual(o.calls,[ROOT,VARIANT])
    def test_root_http404(self):
        o=Opener(urllib.error.HTTPError(ROOT,404,'not found',{},None))
        self.assertEqual(p.check(ROOT,o),{'status':'HTTP_ERROR','stage':'ROOT','http':404})
    def test_variant_http404(self):
        o=Opener(MASTER,urllib.error.HTTPError(VARIANT,404,'not found',{},None))
        self.assertEqual(p.check(ROOT,o)['stage'],'VARIANT')
    def test_variant_rejection(self):
        o=Opener(MASTER.replace(b'child.m3u8',b'https://example.test/private.m3u8'))
        self.assertEqual(p.check(ROOT,o)['status'],'URL_REJECTED')
        self.assertEqual(o.calls,[ROOT])
    def test_url_validation(self):
        for u in (ROOT.replace('https','http'),ROOT.replace('sg01.','localhost.'), ROOT.replace('sg01.','u@sg01.'),ROOT.replace('.com/','.com:443/'),ROOT.replace('/demo/','/%2e%2e/'), ROOT+'#x', ROOT+'\n'):
            self.assertFalse(p.allowed_url(u))
        self.assertTrue(p.allowed_url(ROOT+'?token=synthetic'))
    def test_no_redirect(self):
        self.assertIsNone(p._NoRedirect().redirect_request(None,None,302,None,None,'https://example.test/'))
    def test_probe_budget(self):
        with patch.object(p,'_used',3), patch.object(p,'check',return_value={'status':'TEST'}):
            self.assertEqual(p.run({'url':ROOT})['status'],'TEST')
            self.assertEqual(p.run({'url':ROOT})['status'],'PROBE_BUDGET_EXHAUSTED')
            self.assertEqual(p.run({'url':ROOT,'flag':1})['status'],'URL_REJECTED')
