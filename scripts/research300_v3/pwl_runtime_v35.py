"""Explicit local PWL-fix pin; keep all historical runners and pins unchanged."""
import hashlib
import json
from pathlib import Path
import subprocess

BASE = 'db3c0b1da44fe668a6037a6c2e7f068d14354539'
PATCH_FILES = {
    'backend/src/skill-shared/python/structure_protocol/load_contract.py',
    'backend/src/skill-shared/python/structure_protocol/structure_model_v2.py',
    'backend/src/skill-shared/python/structure_protocol/regression/test_schema_v2.py',
    'backend/src/agent-skills/analysis/opensees-static/__tests__/test_solver_mesh.py',
}


def digest(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()


def git(sut, *args):
    return subprocess.check_output(['git', '-c', 'safe.directory=*', '-C', str(sut), *args], text=True).strip()


def verify(sut, pin, pin_sha):
    assert digest(pin) == pin_sha, 'External runtime pin required'
    value = json.loads(Path(pin).read_bytes())
    assert value['baseCommit'] == BASE and value['formalQualification'] is False
    assert git(sut, 'rev-parse', 'HEAD') == value['commit']
    assert git(sut, 'rev-parse', 'HEAD^') == BASE
    assert not git(sut, 'status', '--porcelain', '--untracked-files=no')
    assert set(git(sut, 'diff', '--name-only', BASE, 'HEAD').splitlines()) == PATCH_FILES
    assert set(value['patchedFiles']) == PATCH_FILES
    assert all(digest(Path(sut)/name) == sha for name, sha in value['patchedFiles'].items())
    return value


def install(base, sut, commit):
    """Regenerate generic tools, changing only the old installer's commit guard."""
    from .run_codex_v32 import ROOT, HERE
    file = ROOT/'scripts/pilot30/setup_public.py'
    source = file.read_text()
    assert source.count("assert commit=='"+BASE+"'") == 1
    source = source.replace("assert commit=='"+BASE+"'", 'assert commit=='+repr(commit))
    namespace = {'__name__':'pwl_public_installer', '__file__':str(file)}
    exec(compile(source, str(file), 'exec'), namespace)
    manifest = namespace['install'](base, sut)
    tools = Path(base)/'public-tools'
    (tools/'quantity-contract.md').write_bytes((ROOT/'scripts/research300_v2/tool-contract.md').read_bytes())
    (tools/'tool-contract.md').write_bytes((HERE/'tool-contract.md').read_bytes())
    (tools/'native-input-notes.md').write_bytes((ROOT/'scripts/research300_v2/native-input-notes.md').read_bytes())
    manifest.update(edition='research300-v3-v5', files=[{
        'path':p.relative_to(tools).as_posix(), 'sha256':digest(p), 'bytes':p.stat().st_size}
        for p in sorted(tools.rglob('*')) if p.is_file() and p.name != 'manifest.json'])
    (tools/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


def oracle_main(sut, pin, pin_sha):
    """Use unchanged numeric transport with an explicitly verified replacement pin."""
    value = verify(sut, pin, pin_sha)
    from . import run_oracle_v5 as adapter
    transport = adapter.transport
    source = Path(transport.__file__).read_text()
    old = "if commit != manifest['sutCommit']:"
    assert source.count(old) == 1
    source = source.replace(old, 'if commit != '+repr(value['commit'])+':')
    exec(compile(source, transport.__file__, 'exec'), transport.__dict__)
    return adapter.main()
