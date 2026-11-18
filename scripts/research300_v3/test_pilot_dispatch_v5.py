import json
from pathlib import Path
import tempfile
import unittest
from .pilot_dispatch_v5 import Dispatch, has_output, unavailable


class ServicePause(unittest.TestCase):
    def test_no_output_is_distinct_from_partial_reasoning_or_tools(self):
        self.assertFalse(has_output([{'type': 'thread.started'}, {'type': 'error'}]))
        for kind in ('item.started', 'item.updated', 'item.completed'):
            self.assertTrue(has_output([{'type': kind}]))
        self.assertTrue(unavailable('interrupted', [{'type': 'error', 'message': 'You no longer have access to this model'}]))
        self.assertTrue(unavailable('service_blocked', []))
        self.assertFalse(unavailable('candidate_failed', [{'type': 'turn.failed', 'message': 'context length exceeded'}]))

    def test_pause_is_global_persistent_and_requires_operator_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)/'run'; work.mkdir(); calls = []
            def operator_resume(_):
                calls.append(json.loads(gate.path.read_bytes())['paused'])
                data = json.loads(gate.path.read_bytes()); data['paused'] = False
                gate.path.write_text(json.dumps(data))
            gate = Dispatch(work, sleep=operator_resume)
            gate.pause('V3-INT-031', 't2', 'model_unavailable', 'same-thread', True)
            self.assertTrue(json.loads(gate.path.read_bytes())['paused'])
            self.assertIn('model_unavailable', (Path(temp)/'STATE.md').read_text())
            gate.wait(); self.assertEqual(calls, [True])
            event = json.loads(gate.path.read_bytes())['events'][0]
            self.assertFalse(event['automaticResume']); self.assertEqual(event['threadId'], 'same-thread')


if __name__ == '__main__': unittest.main()
