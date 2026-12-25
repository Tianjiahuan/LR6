import csv,json,statistics as st
from pathlib import Path
folder=Path('runs')
multi=json.load(open('team.json'))['multi']
def save(name,rows):
    if not rows:return
    with open(folder/(name+'.csv'),'w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
rows={}
handoffs=[]
for path in sorted(folder.glob('*_*.json')):
    d=json.loads(path.read_text())
    i,m=d['id'],d['mode']
    model=[e for e in d['events'] if e['kind']=='model' and 'usage' in e]
    xs=[e['usage']['prompt_tokens'] for e in model]
    ys=[e['usage']['completion_tokens'] for e in model]
    r=dict(id=i,mode=m,group='multi' if i in multi else 'one',passed=int(d['passed']),reason=d['reason'],calls=len(model),tools=sum(e['kind']=='tool' for e in d['events']),input=sum(xs),output=sum(ys),tokens=sum(xs+ys),peak=max(xs,default=0),seconds=round(d['seconds'],2))
    for role in ['react','root','email','calendar','files']:r[role]=sum(e['phase']==role for e in model)
    rows[m,i]=r
    for e in d['events']:
        if e['kind']=='handoff':handoffs.append(dict(id=i,mode=m,no=e['assignment'],role=e['phase'],task=e['task'],summary=e.get('summary','[interrupted]')))
save('episodes',list(rows.values()));save('handoffs',handoffs)
(folder/'results.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows.values()))
pairs=[];costs=[]
for a,b in [('single','team'),('team','full')]:
    for g in ['all','multi','one']:
        ids=sorted(i for m,i in rows if m==b and (a,i) in rows and g in ('all',rows[m,i]['group']))
        if not ids:continue
        p=dict(comparison=a+'-'+b,group=g,n=len(ids))
        for m in [a,b]:p['first' if m==a else 'second']=sum(rows[m,i]['passed'] for i in ids)
        for x,y in [(1,1),(0,1),(1,0),(0,0)]:
            p[f'p{x}{y}']=sum((rows[a,i]['passed'],rows[b,i]['passed'])==(x,y) for i in ids)
        pairs.append(p)
        for key in list(rows[a,ids[0]])[5:]:
            l,t=[[rows[m,i][key] for i in ids] for m in [a,b]]
            u,v=st.median(l),st.median(t)
            costs.append(dict(comparison=p['comparison'],group=g,metric=key,min1=min(l),med1=u,max1=max(l),min2=min(t),med2=v,max2=max(t),ratio=round(v/u,3) if u else '',sum1=sum(l),sum2=sum(t)))
save('pairs',pairs);save('costs',costs)
print(len(rows),pairs)
