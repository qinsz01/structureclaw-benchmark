"""Render every retained frontier problem at the human-pilot design strength."""
from copy import deepcopy
import json
from pathlib import Path

from .author import read,write
from .preflight import digest
from scripts.research300_v3.human_project_v6 import human_reference,marks,brief
from .l4_drawings import render


def one(payload):
    staging,output,case=payload
    staging,output=Path(staging),Path(output)
    rows=[]
    names={'frame':('框架支承结构','frame supporting structure'),
           'space_frame':('空间框架支承结构','space-frame supporting structure'),
           'truss':('桁架支承结构','truss supporting structure'),
           'space_truss':('空间桁架支承结构','space-truss supporting structure'),
           'mixed':('梁柱支撑体系','braced beam-column structure'),
           'beam':('梁柱支承结构','beam-column supporting structure')}
    display=deepcopy(case)
    display['title']=names.get(case['modelFamily'],('工程支承结构','engineered supporting structure'))[case['language']=='en']
    for ordinal,turn in enumerate(case['turns'],1):
        old=read(staging/turn['private'])
        ref=human_reference(old,ordinal);ref['humanMarks']=marks(ref)
        folder=output/turn['public'];folder.mkdir(parents=True,exist_ok=False)
        pages=render(folder,ref,case['language'])
        text=brief(display,ref,ordinal)
        contract=Path(__file__).with_name('tool-contract.md').read_text()
        (folder/'engineering-brief.md').write_text(text)
        (folder/'tool-contract.md').write_text(contract)
        (folder/'user-message.txt').write_text(text+'\n\n'+contract)
        (folder/'task.json').write_text('{}\n')
        # Unoptimized authoring state stays outside the publishable corpus.
        write(output/turn['private'],ref)
        rows.append(dict(caseId=case['id'],turnId=turn['id'],pages=pages,actualVisualReviewComplete=False))
    folder=output/'cases'/case['id']
    record=dict(caseId=case['id'],rows=rows,candidateCalls=0,
                files=[dict(path=p.relative_to(output).as_posix(),sha256=digest(p),bytes=p.stat().st_size)
                       for p in sorted(folder.rglob('*')) if p.is_file()])
    write(output/'completed'/f'{case["id"]}.json',record)
    return dict(caseId=case['id'],passed=True,turns=len(rows))
