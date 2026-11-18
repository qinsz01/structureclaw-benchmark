"""Operator-controlled pause after an unavailable model; no hidden retries."""
import json
from pathlib import Path
import threading
import time
import re


class Dispatch:
    def __init__(self, work, sleep=time.sleep):
        self.work = Path(work); self.path = self.work/'dispatch-control.json'
        self.lock = threading.Lock(); self.sleep = sleep
        self.path.write_text(json.dumps({'paused': False, 'events': []})+'\n')

    def pause(self, case, turn, reason, thread, no_output):
        with self.lock:
            data = json.loads(self.path.read_bytes())
            event = {'time': time.time(), 'caseId': case, 'turnId': turn, 'reason': reason,
                     'threadId': thread, 'noModelOutput': no_output, 'automaticResume': False}
            data['paused'] = True; data['events'].append(event)
            temp = self.path.with_suffix('.new'); temp.write_text(json.dumps(data, indent=2)+'\n'); temp.replace(self.path)
            state = self.work.parent/'STATE.md'
            with state.open('a') as f:
                f.write('\n模型服务受阻：已立即暂停新派发。'+json.dumps(event, ensure_ascii=False)+'\n恢复后由控制端解除 dispatch-control.json 的 paused；仅无模型输出且有原线程的当前轮允许补跑。\n')

    def wait(self):
        start = time.monotonic()
        while json.loads(self.path.read_bytes())['paused']:
            self.sleep(1)
        return time.monotonic()-start


def has_output(events):
    return any(e.get('type') in ('item.started', 'item.updated', 'item.completed') for e in events)


def unavailable(status, events):
    if status == 'service_blocked': return True
    errors = [e for e in events if e.get('type') in ('error', 'turn.failed')]
    return bool(errors and re.search(r'model.*(?:unavailable|not.available|access|not.found|not.supported)|(?:access|available).*model|usage.limit|quota|capacity', json.dumps(errors), re.I))
