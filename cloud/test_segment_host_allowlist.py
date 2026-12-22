import os,unittest
from unittest.mock import patch
from segment_shadow import enabled
class TestHostedAllowlist(unittest.TestCase):
 def test_stage_and_production(self):
  for service,flag,on,expected in [('srv-dcbcvkp7lnhs73ecbn80','0','1',True),('srv-dcl2smafngtc739tu160','1','1',True),('srv-dcl2smafngtc739tu160','0','1',False),('other','1','1',False),('srv-dcl2smafngtc739tu160','1','0',False)]:
   with patch.dict(os.environ,{'RENDER_SERVICE_ID':service,'FREEZER_ONNX_STAGING_ENABLED':flag,'FREEZER_ONNX_SHADOW':on}):
    self.assertEqual(enabled(),expected)
