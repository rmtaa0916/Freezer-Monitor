"""Synthetic fixtures only; no real URLs, identifiers, or credentials."""
import json
import unittest
from hls_provisioning_contract import inspect_provisioning, classify_transport

NOW = 1_797_220_000
DID = "123"
URL = "https://example.livestreaming.io.mi.com/synthetic.m3u8?fixture=1"
RECEIVER = "synthetic-receiver"
TOKEN = "synthetic-token"


def run(out, **extra):
    now = extra.pop("now", NOW)
    return inspect_provisioning(dict(code=0, out=out, **extra), DID, received_at=NOW, now=now)


class ProvisioningTests(unittest.TestCase):
    def test_positional_and_secret_redaction(self):
        url, e = run([URL, RECEIVER, TOKEN, 3600])
        self.assertEqual(url, URL)
        self.assertEqual(e["response_shape"], "POSITIONAL")
        self.assertEqual(e["expiration_remaining_s"], 3600)
        self.assertEqual(e["provisioning_status"], "READY")
        s = json.dumps(e)
        for secret in (URL, RECEIVER, TOKEN):
            self.assertNotIn(secret, s)

    def test_tagged_unordered(self):
        url, e = run([{"piid":i,"value":v} for i,v in [(8,60),(7,TOKEN),(5,URL),(6,RECEIVER)]])
        self.assertEqual(url, URL)
        self.assertEqual(e["response_shape"], "TAGGED")
        self.assertEqual(e["expiration_kind"], "DURATION_SECONDS")

    def test_epoch_seconds_and_milliseconds(self):
        for expiry, kind in ((NOW+60,"UNIX_SECONDS"),((NOW+60)*1000,"UNIX_MILLISECONDS")):
            with self.subTest(kind=kind):
                url,e=run([URL,RECEIVER,TOKEN,expiry])
                self.assertEqual(url,URL)
                self.assertEqual(e["expiration_kind"],kind)
                self.assertEqual(e["expiration_remaining_s"],60)

    def test_expired_and_guard(self):
        for expiry in (0, 10, NOW-1, (NOW-1)*1000):
            with self.subTest(expiry=expiry):
                url,e=run([URL,RECEIVER,TOKEN,expiry])
                self.assertIsNone(url)
                self.assertEqual(e["provisioning_status"],"STREAM_EXPIRATION_GUARD")

    def test_time_elapsed(self):
        url,e=run([URL,RECEIVER,TOKEN,20],now=NOW+11)
        self.assertIsNone(url)
        self.assertEqual(e["expiration_remaining_s"],9)

    def test_legacy_unknown(self):
        url,e=run([URL])
        self.assertEqual(url,URL)
        self.assertEqual(e["expiration_state"],"UNVERIFIED")
        self.assertEqual(classify_transport(e,404,False,"UPSTREAM_NOT_FOUND"),"UPSTREAM_PLAYLIST_404_EXPIRATION_UNVERIFIED")

    def test_expiry_missing_full_shape(self):
        url,e=run([URL,RECEIVER,TOKEN,None])
        self.assertEqual(url,URL)
        self.assertEqual(e["provisioning_status"],"EXPIRATION_UNVERIFIED")

    def test_bad_expiry(self):
        for expiry in (True,-1,"60",3601,NOW+3601):
            with self.subTest(expiry=expiry):
                url,e=run([URL,RECEIVER,TOKEN,expiry])
                self.assertIsNone(url)
                self.assertEqual(e["provisioning_status"],"EXPIRATION_INVALID")

    def test_untrusted_url(self):
        for url in ("http://example.livestreaming.io.mi.com/a.m3u8",
                    "https://livestreaming.io.mi.com.evil.invalid/a.m3u8",
                    "https://user@livestreaming.io.mi.com/a.m3u8",
                    "https://livestreaming.io.mi.com:444/a.m3u8",
                    "https://livestreaming.io.mi.com/a.m3u8#fragment",
                    "https://livestreaming.io.mi.com/a b.m3u8"):
            with self.subTest(url=url):
                self.assertIsNone(run([url])[0])

    def test_mismatched_action_and_identity(self):
        for extra,status in (({"did":"456"},"TARGET_IDENTITY_MISMATCH"),({"siid":8},"ACTION_ID_MISMATCH"),({"aiid":2},"ACTION_ID_MISMATCH")):
            url,e=run([URL],**extra)
            self.assertIsNone(url)
            self.assertEqual(e["provisioning_status"],status)

    def test_duplicate_tag_and_ambiguous_url(self):
        url,e=run([{"piid":5,"value":URL},{"piid":5,"value":URL},{"piid":7,"value":TOKEN},{"piid":8,"value":60}])
        self.assertIsNone(url)
        self.assertEqual(e["provisioning_status"],"RESPONSE_SHAPE_REVIEW_REQUIRED")
        self.assertIsNone(run([URL,URL,TOKEN,60])[0])

    def test_invalid_result_code_and_bad_time(self):
        for obj in ({"code":False,"out":[URL]}, {"code":1,"out":[URL]}, None):
            self.assertIsNone(inspect_provisioning(obj,DID,received_at=NOW,now=NOW)[0])
        self.assertIsNone(run([URL],now=NOW-1)[0])

    def test_transport_distinguishes_playlist_and_decoder(self):
        _,e=run([URL,RECEIVER,TOKEN,60])
        self.assertEqual(classify_transport(e,404,False,"UPSTREAM_NOT_FOUND"),"UPSTREAM_PLAYLIST_404_FRESH_PROVISIONING")
        self.assertEqual(classify_transport(e,200,True,"FFMPEG_FAILED"),"PLAYLIST_OK_DECODER_NOT_VERIFIED")
        self.assertEqual(classify_transport(e,200,True,"JPEG_DECODED"),"PLAYLIST_AND_DECODER_OK_FRESHNESS_UNVERIFIED")
        self.assertEqual(classify_transport(e,403,False,"UPSTREAM_ACCESS_REJECTED"),"TRANSPORT_UNRESOLVED")
        _,bad=run([URL,RECEIVER,TOKEN,0])
        self.assertEqual(classify_transport(bad,None,False,"NOT_RUN"),"PROVISIONING_REJECTED")


if __name__ == "__main__":
    unittest.main()
