"""Policy-version boundaries over authenticated synthetic receipts; no runs."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from .prepare_readiness_v34 import sealed_json


class ReadinessPolicyVersion(unittest.TestCase):
    def receipt(self, root, revision, kind='research300-v3-policy-qualification'):
        value={'kind':kind,'revision':revision,'allPassed':True}
        data=json.dumps(value).encode();(root/'receipt.json').write_bytes(data)
        return value,data,{'path':'receipt.json','sha256':hashlib.sha256(data).hexdigest()}

    def test_v34_policy_reuses_frozen_checks_without_rewriting_the_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);original,data,pin=self.receipt(root,'v3.4')
            self.assertEqual(sealed_json(root,pin),{**original,'revision':'v3.2'})
            self.assertEqual((root/'receipt.json').read_bytes(),data)

    def test_old_policy_cannot_qualify_even_with_a_current_binding(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);_,_,pin=self.receipt(root,'v3.2')
            self.assertIsNone(sealed_json(root,pin)['revision'])

    def test_collector_protocol_version_is_independent_of_scoring_policy(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);original,_,pin=self.receipt(root,'v3.2','research300-v3-collector-qualification')
            self.assertEqual(sealed_json(root,pin),original)

    def test_hash_authentication_precedes_version_adaptation(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);_,_,pin=self.receipt(root,'v3.4')
            (root/'receipt.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'digest differs'):sealed_json(root,pin)
