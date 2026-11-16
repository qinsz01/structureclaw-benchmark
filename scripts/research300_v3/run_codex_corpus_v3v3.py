"""v3-v3 collection using the unchanged v3-v2 execution policy and v3.4 pins."""
import json
import os
from pathlib import Path
import subprocess

from . import run_codex_corpus_v3v2 as legacy

PYTHON, INSTALL = legacy.PYTHON, legacy.INSTALL
CLI_TMP = Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex'))) / 'tmp/arg0-linux'
_inherited_binding = legacy.full_binding


def full_binding(sut):
    binding = _inherited_binding(sut)
    binding['evaluationCode'] = json.loads(subprocess.check_output([
        'node', '-e',
        "process.stdout.write(JSON.stringify(require('./scripts/research300_v3/code-closure-v34.cjs').codeBinding()))",
    ], cwd=legacy.ROOT))
    files = [Path(__file__), legacy.HERE / 'grade_codex_corpus_v3v3.cjs']
    binding['controllerCode'].update({p.relative_to(legacy.ROOT).as_posix(): legacy.sha(p) for p in files})
    return binding


if __name__ == '__main__':
    legacy.CLI_TMP = CLI_TMP
    legacy.full_binding = full_binding
    raise SystemExit(legacy.main())
