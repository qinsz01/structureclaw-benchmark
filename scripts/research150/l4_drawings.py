"""Research150 frontier sheets, retaining the original human-pilot details."""
from pathlib import Path
import hashlib
from scripts.research300_v3.drawings_v6 import Sheets
from .engineering_drawing import EngineeringDrawing


def render(folder,ref,language):
    out=EngineeringDrawing(folder,language=='en')
    for role in ('primary','upper'):
        m=ref[role+'Template'];ns=m['nodes']
        out.dimension_grids(m,role+'-setting-out-grids')
        for y in sorted({n['y'] for n in ns}):out.view(ref,role,('x','z'),'y',y,role+'-elevation')
        if m['coordinate_system']['dimension']=='3d':
            for x in sorted({n['x'] for n in ns}):out.view(ref,role,('y','z'),'x',x,role+'-section')
            for z in sorted({n['z'] for n in ns}):out.view(ref,role,('x','y'),'z',z,role+'-plan')
    out.seismic_details(ref)
    out.loading(ref);out.details(ref)
    # A section schedule is an ordinary engineer-facing material table.
    tables=Sheets(folder);steel=ref['designCatalogues']['G0']
    tables.table('sections',out.word('可选热轧H型钢 GB/T 11263-2017','AVAILABLE HOT-ROLLED H SECTIONS GB/T 11263-2017'),
        ['规格 / Designation','H mm','B mm','tw mm','tf mm','r mm','A cm²','I strong cm⁴','I weak cm⁴','J cm⁴'],
        [[o['id'].replace('-',''),*[o['shape'][k] for k in ('H','B','tw','tf','r')],
          f'{o["properties"]["A"]*1e4:.6g}',f'{o["properties"]["Iy"]*1e8:.6g}',f'{o["properties"]["Iz"]*1e8:.6g}',f'{o["properties"]["J"]*1e8:.6g}'] for o in steel],page_size=22)
    # Rename table output after the construction sheets to keep a stable index.
    for page in tables.labels:
        old=Path(folder)/page['path'];name=f'{len(out.pages)+1:02}-'+old.name;target=old.with_name(name);old.rename(target)
        out.pages.append(dict(path=name,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),size=page['size']))
    return out.pages
