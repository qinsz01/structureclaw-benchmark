"""Static readiness with a fresh v3.4 closure; historical bindings stay frozen."""
import json
import subprocess

from . import prepare_readiness_v32 as legacy


def code_binding():
    return json.loads(subprocess.check_output([
        'node', '-e',
        "process.stdout.write(JSON.stringify(require('./scripts/research300_v3/code-closure-v34.cjs').codeBinding()))",
    ], cwd=legacy.ROOT))


if __name__ == '__main__':
    legacy.code_binding = code_binding
    legacy.main()
