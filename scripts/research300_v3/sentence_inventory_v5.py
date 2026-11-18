"""Fail closed on wording outside the reviewed public engineering grammar."""
import hashlib
import json
from pathlib import Path
import re


def inventory(text):
    source = Path(__file__).with_name('public-sentences-v35.json')
    grammar = json.loads(source.read_bytes())
    forms = set(grammar['forms'])
    rows = []
    for line in text.splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        for sentence in re.split(r'。|\.(?=\s|$)', line):
            sentence = sentence.strip()
            if not sentence:
                continue
            normalized = re.sub(r'\d+(?:\.\d+)?', '#', sentence)
            if normalized not in forms:
                raise ValueError('Unrecognized public engineering sentence: '+sentence)
            rows.append({'text': sentence, 'grammarId': hashlib.sha256(normalized.encode()).hexdigest(),
                         'normalized': normalized})
    return {'grammarSha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'sentences': rows, 'unrecognized': 0}
