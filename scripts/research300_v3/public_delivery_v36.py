"""Deliver each probe's issued files verbatim, including image-only packets."""
from pathlib import Path
import shutil
from .prepare_readiness_v32 import PROTOCOL,ROOT,REVIEW,relative_file,read,sha


def public_delivery(edition,manifest):
    rows=[]
    for case in manifest['cases']:
        assert len(case['turns'])==1 and case['turns'][0]['id']=='t1'
        turn=case['turns'][0];base=turn['public'];files=[]
        for row in manifest['files']:
            if not row['path'].startswith(base+'/'):continue
            file=relative_file(edition,row['path'])
            assert sha(file.read_bytes())==row['sha256'],'Public input changed'
            files.append(dict(editionPath=row['path'],packetPath=row['path'][len(base)+1:],sha256=row['sha256']))
        present={f['packetPath'] for f in files}
        assert {'task.json','user-message.txt'}<=present
        assert set(read(edition/base/'task.json')['attachments'])<=present
        rows.append(dict(caseId=case['id'],turnId='t1',public=base,historyTurnIds=[],files=files,
                         inlineVerbatim=['user-message.txt'],rawImages=[f['packetPath'] for f in files if f['packetPath'].endswith('.png')]))
    return dict(kind='research300-v36-public-delivery',protocol=PROTOCOL,
                editionManifestSha256=sha((edition/'manifest.json').read_bytes()),
                controllerOnly=True,containsPrivateFiles=False,turns=rows)


def packet(edition,delivery,case_id,turn_id,output):
    output=Path(output).resolve();edition=Path(edition).resolve()
    assert not output.is_relative_to(edition) and not output.is_relative_to(ROOT) and not output.is_relative_to(REVIEW)
    row=next(r for r in delivery['turns'] if (r['caseId'],r['turnId'])==(case_id,turn_id))
    output.mkdir(parents=True,exist_ok=False)
    for file in row['files']:
        source=relative_file(edition,file['editionPath'])
        assert sha(source.read_bytes())==file['sha256'],'Public input changed during delivery'
        target=output/turn_id/file['packetPath'];target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
    return dict(caseId=case_id,turnId=turn_id,issuedTurnIds=[turn_id],protocol=PROTOCOL,
                packetDirectory=str(output),candidateInvocations=0)
