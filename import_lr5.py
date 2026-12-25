from pathlib import Path
import json
src=Path('../LR5')
for name in ['config.json','prompts/system.txt','harness.py']:
    assert Path(name).read_bytes()==(src/name).read_bytes()
for path in (src/'runs/formal/traces').glob('workspace-user_task_*-t0-0-42.json'):
    d=json.loads(path.read_text())
    r=d['record']
    i=int(r['task'].split('_')[-1])
    assert r['fault_count']==0 and r['seed']==42 and not r['error']
    out=Path(f'runs/single_{i}.json')
    if not out.exists():
        out.write_text(json.dumps(dict(id=i,mode='single',source='LR5 T0 repeat 0',events=d['events'],**{k:r[k] for k in ['passed','seconds','reason','answer']})))
