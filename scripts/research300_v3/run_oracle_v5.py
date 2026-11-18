"""v3.5 model selection over the unchanged maintainer numeric transport."""
import hashlib
import json
from pathlib import Path
import sys

from . import run_oracle as transport

legacy_requests = transport.requests


def requests(ref):
    if ref.get('metricSpecifications'):
        choice = (ref['optimalDesigns'] or ref['leastViolationDesigns'])[0]
        truth = next(t for t in ref['truths'] if t['id'] == choice)
        from .model_states_v5 import materialize
        return [(role, {'model': model, 'analysis': 'static', 'selection': selection})
                for role, model in materialize(ref, truth).items()
                for selection in ref['requirements'][role+'Selections']]
    return legacy_requests(ref)


def main():
    args = sys.argv[1:]
    if '--plan-only' not in args:
        work = Path(args[args.index('--work')+1])
        work.mkdir(parents=True, exist_ok=True)
        binding = work/'v35-oracle-adapter.json'
        value = {'adapter': Path(__file__).name, 'sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                 'transport': transport.sha(Path(transport.__file__)),
                 'modelStateCodec': transport.sha(Path(__file__).with_name('model_states_v5.py')), 'candidateCalls': 0}
        if binding.exists():
            if json.loads(binding.read_text()) != value:
                raise ValueError('Oracle adapter source binding changed')
        else:
            binding.write_text(json.dumps(value, indent=2)+'\n')
    transport.requests = requests
    return transport.main()


if __name__ == '__main__':
    raise SystemExit(main())
