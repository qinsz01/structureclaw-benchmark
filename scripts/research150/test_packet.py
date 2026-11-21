import json
from pathlib import Path
import tempfile
import unittest

from .author import write
from .packet import build
from .overlay_packet import apply
from .preflight import digest


class PacketTests(unittest.TestCase):
    def test_public_export_and_repair_leave_bound_inputs_immutable(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);stage=root/'stage';draft=root/'draft';tools=root/'tools'
            case=dict(id='CASE',family='STD',language='en',level='L1',turns=[dict(id='t1',public='cases/CASE/public/t1',private='cases/CASE/private/t1.json')])
            write(stage/'catalogue.json',dict(cases=[case]))
            public=draft/case['turns'][0]['public'];public.mkdir(parents=True)
            for name in ('engineering-brief.md','tool-contract.md','user-message.txt','05-supports.png'):(public/name).write_text('public '+name)
            write(public/'task.json',{})
            private=draft/case['turns'][0]['private'];write(private,dict(secret='NEVER_EXPORT'))
            record=dict(caseId='CASE',files=[dict(path=p.relative_to(draft).as_posix(),sha256=digest(p),bytes=p.stat().st_size) for p in sorted((draft/'cases').rglob('*')) if p.is_file()])
            write(draft/'completed/CASE.json',record)
            write(tools/'manifest.json',dict(files=[]));(tools/'analyze.py').write_text('# public client\n')
            before={str(p):digest(p) for p in draft.rglob('*') if p.is_file()}
            packet=root/'packet';build(stage,[draft],packet,tools)
            files=[p for p in packet.rglob('*') if p.is_file()]
            self.assertFalse(any(p.name=='task.json' or 'private' in p.parts for p in files))
            self.assertFalse(any(b'NEVER_EXPORT' in p.read_bytes() for p in files))
            self.assertEqual(json.loads((packet/'TOOLS/manifest.json').read_text())['files'][0]['path'],'analyze.py')
            repair=root/'repair';replacement=repair/'cases/CASE/public/t1/05-supports.png';replacement.parent.mkdir(parents=True);replacement.write_text('clarified public support')
            write(repair/'REPAIR.json',dict(files=[dict(caseId='CASE',turnId='t1',path=replacement.relative_to(repair).as_posix(),sha256=digest(replacement),originalSha256=digest(public/'05-supports.png'))]))
            original_index=digest(packet/'PUBLIC-INDEX.json');repaired=root/'repaired';apply(packet,repair,repaired)
            self.assertEqual(digest(packet/'PUBLIC-INDEX.json'),original_index)
            self.assertEqual((packet/'STD/CASE/t1/05-supports.png').read_text(),'public 05-supports.png')
            self.assertEqual((repaired/'STD/CASE/t1/05-supports.png').read_text(),'clarified public support')
            self.assertEqual(before,{str(p):digest(p) for p in draft.rglob('*') if p.is_file()})


if __name__=='__main__':unittest.main()
