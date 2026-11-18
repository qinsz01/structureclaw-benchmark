"""Contextual writing checks for the new engineering vocabulary."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from .language_audit import ENGLISH_PROSE, SHARED_PROSE, INTERFACE_WORDS, TOKENS, visible_task


def audit(edition):
    manifest = json.loads((edition/'manifest.json').read_bytes())
    counts, hits = Counter(), []
    allowed = set(INTERFACE_WORDS) | set('''G3 scopeId elastic-normal-stress checking_nodes members
        two-way-45 one-way other_edges_external true false external-case-loads
        width_mm depth_mm A_m2 Iy_m4 Iz_m4 J_m4 B0 B1 B2 B3 S0 S1 S2 S3
        forward reverse referenceLengthM metricScopes analysisParameters
        Euler Bernoulli Saint-Venant MAC GB min max WIND kN.m I L3 L4 massTotal span'''.split())
    def hit(check, path, detail):
        counts[check] += 1
        hits.append({'check': check, 'path': path, 'detail': detail})
    for c in manifest['cases']:
        if c['level'] in ('L1', 'L2'):
            continue  # unchanged legacy grammar is checked separately
        for t in c['turns']:
            folder = edition/t['public']; task = json.loads((folder/'task.json').read_bytes())
            for p in sorted(folder.rglob('*')):
                if p.suffix not in ('.md', '.json', '.csv'):
                    continue
                text = p.read_text()
                if p.suffix == '.json':
                    data = json.loads(text)
                    # BRIEF-2 explicitly freezes the old catalogue title,
                    # including its historical spacing; audit newly authored prose.
                    if p.name == 'task.json': data.pop('title', None)
                    text = visible_task(data) if p.name == 'task.json' else ''
                path = p.relative_to(edition).as_posix()
                if c['language'] == 'en' and re.search(r'[\u3400-\u9fff]', text):
                    hit('english_han', path, text)
                if p.suffix == '.csv':
                    continue  # field names and categorical values are literal interfaces
                for name, pattern in {**SHARED_PROSE, **(ENGLISH_PROSE if c['language'] == 'en' else {})}.items():
                    for match in re.finditer(pattern, text):
                        hit(name, path, match[0])
                if c['language'] == 'zh':
                    body = re.sub(r'```[\s\S]*?```|`[^`]*`|https?://[^\s)]+', '', text)
                    body = re.sub(r'[A-Za-z0-9_./-]+\.(?:py|json|md|csv|png)', '', body)
                    for match in re.finditer(r'[\u3400-\u9fff][A-Za-z0-9]|[A-Za-z0-9][\u3400-\u9fff]', body):
                        hit('chinese_variable_space', path, match[0])
                    for token in TOKENS.findall(body):
                        if token not in allowed and not re.fullmatch(r'(?:[JMnUSGQCVB][0-9][A-Za-z0-9_.-]*|v[0-9.]+|[eE]-[0-9]+)', token):
                            hit('chinese_explanatory_english', path, token)
                if p.name.startswith('engineering-'):
                    for match in re.finditer(r'裸框架|签发|下发|作业证据|见证设计|<svg|ρAg/1000|ρALg/1000', text):
                        hit('procedural_or_internal_wording', path, match[0])
                    if c['family'] != 'INT' and task['kind'] != 'analysis' and re.search(r'后续 Q 分区|Later Q zoning', text):
                        hit('inapplicable_live_revision', path, 'single-turn problem has no Q revision')
                    if task['kind'] == 'project':
                        supports = re.search(r'^## (?:支座与连接|Supports and connections)\n(.*?)(?=^## |\Z)', text, re.M | re.S)
                        if supports:
                            upper = re.search(r'^### (?:上部梁|Upper beam)\n(.*?)(?=^### |\Z)', supports[1], re.M | re.S)
                            if upper and re.search(r'所有节点均约束|at every node', upper[1]):
                                hit('unscoped_upper_restraint', path, upper[1])
                    if re.search(r'按线性距离权重分配给.*接口|between the two adjacent interfaces', text):
                        hit('unclear_transfer_object', path, text)
    return {'passed': not hits, 'cases': sum(c['level'] in ('L3', 'L4') for c in manifest['cases']), 'counts': dict(counts), 'hitCount': len(hits), 'hits': hits,
            'referenceVectorRule': 'Required explicit axis choice in v5; the old unconditional prohibition is superseded by the task.',
            'legacyLowLevels': 'Byte-identical; audited using unchanged legacy writing and language checks.'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--edition', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); result = audit(a.edition)
    with a.output.open('x') as handle:
        handle.write(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False)); raise SystemExit(not result['passed'])
