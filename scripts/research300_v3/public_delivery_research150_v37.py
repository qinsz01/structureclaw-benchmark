"""Issue only the commission, drawings and uniform tool notes, for every turn."""
from pathlib import Path
import shutil
from .prepare_readiness_v32 import PROTOCOL,ROOT,REVIEW,relative_file,sha


def public_delivery(edition,manifest):
    rows=[]
    for case in manifest['cases']:
        history=[]
        for turn in case['turns']:
            base=turn['public'];files=[]
            for row in manifest['files']:
                if not row['path'].startswith(base+'/'):continue
                name=row['path'][len(base)+1:]
                if name=='task.json':continue
                source=relative_file(edition,row['path']);assert sha(source.read_bytes())==row['sha256']
                files.append(dict(editionPath=row['path'],packetPath=name,sha256=row['sha256']))
            assert {'engineering-brief.md','tool-contract.md','user-message.txt'}<={f['packetPath'] for f in files}
            assert all(f['packetPath'].endswith(('.png','.md','.txt','.csv')) for f in files)
            rows.append(dict(caseId=case['id'],turnId=turn['id'],public=base,historyTurnIds=history.copy(),
                files=files,inlineVerbatim=['user-message.txt'],rawImages=[f['packetPath'] for f in files if f['packetPath'].endswith('.png')]))
            history.append(turn['id'])
    return dict(kind='research150-v37-human-public-delivery',protocol=PROTOCOL,
        editionManifestSha256=sha((edition/'manifest.json').read_bytes()),controllerOnly=True,containsPrivateFiles=False,turns=rows)


def packet(edition,delivery,case_id,turn_id,output):
    output,edition=Path(output).resolve(),Path(edition).resolve()
    assert not output.is_relative_to(edition) and not output.is_relative_to(ROOT) and not output.is_relative_to(REVIEW)
    target=next(r for r in delivery['turns'] if (r['caseId'],r['turnId'])==(case_id,turn_id))
    output.mkdir(parents=True,exist_ok=False)
    for row in delivery['turns']:
        if row['caseId']!=case_id or row['turnId'] not in target['historyTurnIds']+[turn_id]:continue
        for file in row['files']:
            source=relative_file(edition,file['editionPath']);assert sha(source.read_bytes())==file['sha256']
            dest=output/row['turnId']/file['packetPath'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
    return dict(caseId=case_id,turnId=turn_id,issuedTurnIds=target['historyTurnIds']+[turn_id],
        protocol=PROTOCOL,packetDirectory=str(output),candidateInvocations=0)
