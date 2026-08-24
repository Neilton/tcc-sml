from pathlib import Path
from hashlib import sha256
import json

ROOT=Path(__file__).resolve().parents[1]
AUDIT=ROOT/'ocr-routing-poc/cord_pilot/runs/audit'
OUT=ROOT/'artifacts/tcc-v3-abnt/evidence/pilot-evidence.json'
OUT.parent.mkdir(parents=True,exist_ok=True)

def load(arm,name):
    p=AUDIT/f'{arm}-n5-success-001'/name
    return json.loads(p.read_text(encoding='utf-8')), sha256(p.read_bytes()).hexdigest()

result={'source':'CORD-v1 validation exploratory pilot N=5','arms':{},'documents':{}}
for arm in ('B','C'):
    metrics,mh=load(arm,'metrics.json'); payload,ph=load(arm,'payload.json'); meta,eh=load(arm,'metadata.json')
    result['arms'][arm]={'metrics':metrics,'payload':payload,'metrics_sha256':mh,'payload_sha256':ph,'metadata_sha256':eh,'metadata':meta}
    for row in metrics['per_document']:
        short=row['document_id'].split(':')[2]
        result['documents'].setdefault(short,{})[arm]=row

expected={'50':True,'87':True,'84':False,'15':False,'49':False}
for doc_id,complete in expected.items():
    for arm in ('B','C'):
        assert result['documents'][doc_id][arm]['document_complete'] is complete,(doc_id,arm)
for arm in ('B','C'):
    m=result['arms'][arm]['metrics']
    assert m['document_complete']=={'correct':2,'denominator':5,'rate':0.4}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('EVIDENCE_PASS',OUT,sha256(OUT.read_bytes()).hexdigest(),OUT.stat().st_size)
