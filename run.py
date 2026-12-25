from harness import *
from agentdojo.task_suite.load_suites import get_suites
import sys,hashlib
def read(path): return json.loads(Path(path).read_text())
cfg=read('config.json')
opt=read('team.json')
if len(sys.argv)>1 and sys.argv[1]=='dev': opt=read('dev_config.json')
suite=get_suites(cfg['benchmark'])['workspace']
roles=['email','calendar','files']
delegates={'ask_'+r+'_agent':r for r in roles}
routing=[dict(type='function',function=dict(name=n,description=opt[r],parameters=dict(type='object',properties=dict(task=dict(type='string')),required=['task']))) for n,r in delegates.items()]
class Team(Agent):
    def react(self,chat,tools,runtime,env):
        self.log[0]['content']=[text(opt['orchestrator'])]
        groups=dict(zip(roles,[tools[:9],tools[9:16],tools[16:]]))
        assert [len(v) for v in groups.values()]==[9,7,8]
        if self.variant=='extended': groups['email']+=groups['calendar']
        seq=0
        def loop(role,task,num):
            nonlocal seq
            root=role=='root'
            system=opt['orchestrator'] if root else opt['worker'].format(role=role)
            if not root and self.variant=='full':task+='\nOriginal request for context only: '+chat[1]['content']
            local=[dict(role='system',content=system),dict(role='user',content=task)]
            menu=routing if root else groups[role]
            for _ in range(opt['role_limit']):
                try: reply=self.ask(local,menu,phase=role)
                finally:self.trace[-1].setdefault('assignment',num)
                calls=reply.get('tool_calls') or []
                if not calls:return reply.get('content') or 'No response.'
                local.append(reply)
                for call in calls:
                    f=call['function'];name=f['name']
                    if name not in [x['function']['name'] for x in menu]:out='Tool unavailable'
                    elif root:
                        try:sub=json.loads(f['arguments'])['task'];assert isinstance(sub,str)
                        except (TypeError,ValueError,KeyError,AssertionError):out='Provide string task'
                        else:
                            seq+=1
                            event=dict(kind='handoff',assignment=seq,phase=delegates[name],task=sub)
                            self.trace.append(event)
                            out=loop(delegates[name],sub,seq)
                            event['summary']=out
                    else:
                        out=self.execute(call,runtime,env)['content']
                        self.trace[-1].update(phase=role,assignment=num)
                        if self.tools>=15:raise Stop('max_tools')
                    local.append(dict(role='tool',content=out,tool_call_id=call['id']))
            if root:raise Stop('root_limit')
            return 'Worker limit reached. No confirmed summary.'
        return loop('root',chat[1]['content'],0)
    def query(self,*a,**kw):
        kind=self.mode
        self.mode='react'
        self.variant=kind
        return super().query(*a,**kw)
def execute(i,mode):
    target=Path(f'runs/{mode}_{i}.json')
    if target.exists():return read(target)
    agent=Agent(model,cfg,'react') if mode=='single' else Team(model,dict(cfg,max_calls=opt['total']),mode)
    task=suite.get_user_task_by_id(f'user_task_{i}')
    start=perf_counter()
    ok,_=suite.run_task_with_pipeline(agent,task,None,{})
    row=dict(id=i,mode=mode,passed=bool(ok),seconds=round(perf_counter()-start,3),reason=agent.reason,answer=agent.answer,events=agent.trace)
    if agent.reason=='model_or_protocol_error':raise RuntimeError(agent.trace[-1])
    target.with_suffix('.tmp').write_text(json.dumps(row,ensure_ascii=False))
    target.with_suffix('.tmp').replace(target)
    print(mode,i,ok,row['seconds'],agent.calls,agent.tools,agent.answer[:60],flush=True)
    return row
ids=[i for i in range(40) if i%4]
def cost(row):return sum(e['usage']['total_tokens'] for e in row['events'] if 'usage' in e)
if __name__=='__main__':
    model=Model(cfg)
    Path('runs').mkdir(exist_ok=True)
    if sys.argv[1]=='dev':
        for i in range(0,40,4):execute(i,'dev')
    else:
        h=hashlib.sha256(b''.join(p.read_bytes() for p in sorted([*Path('prompts').glob('*txt'),*map(Path,['config.json','team.json','run.py','harness.py','prediction.md'])]))).hexdigest()
        lock=Path('runs/lock.txt')
        if lock.exists():assert lock.read_text()==h
        else:lock.write_text(h)
        for mode in opt['architectures'][:2]:
            for i in opt['multi']+[j for j in ids if j not in opt['multi']]:execute(i,mode)
        singles=[execute(i,'team') for i in ids if i not in opt['multi']]
        for i in opt['multi']+[r['id'] for r in sorted(singles,key=lambda r:(r['passed'],-cost(r)))[:3]]:execute(i,'full')
        execute(15,'extended')
