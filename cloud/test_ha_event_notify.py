import json,tempfile,unittest,pathlib
from ha_event_notify import signed_event,queue_event,deliver_one,read_queue
E={'event_id':'1797924000000-11111111-1111-4111-8111-111111111111','captured_at':1000,'fingerprint':'a'*16}
class Resp:
 status=200
 def __init__(self,body):self.body=body
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def read(self,n):return json.dumps(self.body).encode()
class Opener:
 def __init__(self,body):self.body=body;self.calls=[]
 def open(self,req,timeout):self.calls.append(json.loads(req.data));return Resp(self.body)
class TestNotify(unittest.TestCase):
 def test_signing_and_staleness(self):
  cfg='a'*64
  s=signed_event(E,cfg,1001);self.assertEqual(len(s['sig']),64)
  self.assertNotEqual(s['sig'],signed_event(dict(E,fingerprint='b'*16),cfg,1001)['sig'])
  with self.assertRaises(ValueError):signed_event(E,cfg,1121)
 def test_retry_and_exact_ack(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'event.json';cfg={'url':'https://script.google.com/macros/s/fake123/exec','secret':'a'*64}
   queue_event(E,p,1001);queue_event(E,p,1001)
   with self.assertRaises(ValueError):queue_event(dict(E,fingerprint='b'*16),p,1001)
   bad=Opener(dict(event_id=E['event_id'],fingerprint='b'*16,status='EVENT_RECORDED'))
   self.assertEqual(deliver_one(cfg,p,1002,bad),'EVENT_RETRY');self.assertEqual(len(read_queue(p,1002)),1)
   good=Opener(dict(event_id=E['event_id'],fingerprint=E['fingerprint'],status='EVENT_RECORDED'))
   self.assertEqual(deliver_one(cfg,p,1003,good),'EVENT_RECORDED');self.assertEqual(read_queue(p,1003),[])
   self.assertEqual(bad.calls[0]['event_id'],good.calls[0]['event_id'])
 def test_expiry(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'event.json';queue_event(E,p,1000);self.assertEqual(read_queue(p,1121),[])
