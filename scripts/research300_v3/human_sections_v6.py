"""Material-preserving choices for the original linked mixed primary group.

The 64 alternatives are the complete product of four RC widths, four depths,
and four standard H braces; each of these three decisions is independent.
"""
from copy import deepcopy
from .sections_v6 import steel_catalogue,rectangle


def mixed_catalogue(template):
    mats={m['id']:m['type'] for m in template['materials']}
    kinds={s['id']:{e['type'] for e in template['elements'] if e['section']==s['id']}
           for s in template['sections']}
    steel={e['section'] for e in template['elements'] if mats[e['material']]=='steel'}
    braces=[s for s in steel_catalogue() if s['id'] in
            ('HW-100x100x6x8','HW-150x150x7x10','HW-200x200x8x12','HW-250x250x9x14')]
    rows=[]
    for b in (250,300,350,400):
        for h in (400,450,500,550):
            for brace in braces:
                sections={}
                for sid,types in kinds.items():
                    if sid in steel:
                        sections[sid]=dict(shape=deepcopy(brace['shape']),properties=deepcopy(brace['properties']))
                    else:
                        B,H=(max(300,b),max(400,h)) if types=={'column'} else (b,h)
                        sections[sid]=dict(shape=dict(kind='rectangular',B=B,H=H),properties=rectangle(B,H))
                rows.append(dict(id=f'MIX-{b}x{h}-{brace["id"]}',material='mixed',sections=sections,
                                 widthMM=b,depthMM=h,brace=brace['id']))
    assert len(rows)==64
    return rows
