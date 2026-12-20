import json
import os
import unittest
from session_vault import seal, unseal, VaultError, MAX_PAYLOAD

class SessionVaultTests(unittest.TestCase):
    def setUp(self):
        self.key = os.urandom(32)
        self.scope = "synthetic-test"
        self.payload = b'{"fixture":"not-a-real-session"}'

    def test_round_trip(self):
        envelope = seal(self.payload,self.key,self.scope,1)
        self.assertEqual(unseal(envelope,self.key,self.scope,1),self.payload)
        self.assertNotIn("not-a-real-session",envelope)

    def test_nonce_changes(self):
        self.assertNotEqual(seal(self.payload,self.key,self.scope,1),seal(self.payload,self.key,self.scope,1))

    def test_wrong_key(self):
        with self.assertRaises(VaultError):
            unseal(seal(self.payload,self.key,self.scope,1),os.urandom(32),self.scope,1)

    def test_wrong_scope(self):
        with self.assertRaises(VaultError):
            unseal(seal(self.payload,self.key,self.scope,1),self.key,"another-scope",1)

    def test_replay_revision(self):
        with self.assertRaises(VaultError):
            unseal(seal(self.payload,self.key,self.scope,1),self.key,self.scope,2)

    def test_tamper(self):
        data=json.loads(seal(self.payload,self.key,self.scope,1))
        data["cipher"]=("A" if data["cipher"][0]!="A" else "B")+data["cipher"][1:]
        with self.assertRaises(VaultError):
            unseal(json.dumps(data),self.key,self.scope,1)

    def test_malformed(self):
        for value in ["{}", "not-json", "x"*8001]:
            with self.assertRaises(VaultError):
                unseal(value,self.key,self.scope,1)

    def test_limits(self):
        with self.assertRaises(VaultError):
            seal(b"x"*(MAX_PAYLOAD+1),self.key,self.scope,1)
        with self.assertRaises(VaultError):
            seal(self.payload,b"bad",self.scope,1)
        with self.assertRaises(VaultError):
            seal(self.payload,self.key,self.scope,0)

    def test_recovery_after_restart(self):
        original = seal(self.payload,self.key,self.scope,1)
        restored = unseal(original,self.key,self.scope,1)
        updated = seal(restored+b"-updated",self.key,self.scope,2)
        self.assertEqual(unseal(updated,self.key,self.scope,2),self.payload+b"-updated")
        with self.assertRaises(VaultError):
            unseal(original,self.key,self.scope,2)

    def test_non_canonical_rejected(self):
        original = seal(self.payload,self.key,self.scope,1)
        data = json.loads(original)
        reordered = json.dumps({"cipher":data["cipher"],"nonce":data["nonce"],"rev":data["rev"],"v":data["v"]},separators=(",",":"))
        for variant in (original+" ", reordered, original.replace("{", '{"v":1,', 1)):
            with self.assertRaises(VaultError):
                unseal(variant,self.key,self.scope,1)
