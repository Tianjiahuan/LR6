from run import *
from agentdojo.functions_runtime import FunctionsRuntime
def call(n,**kw):return dict(id=n,type='function',function=dict(name=n,arguments=json.dumps(kw)))
def act(*c):return dict(tool_calls=list(c))
def ask(r):return act(call('ask_'+r+'_agent',task='Run scripted '+r))
done=dict(content='Done')
def script(seq):
    it=iter(seq)
    return Team(lambda p,t:next(it),dict(cfg,max_calls=30),'team')
t=suite.get_user_task_by_id('user_task_33')
env=suite.load_and_inject_default_environment({})
ref=t.ground_truth(env)
a=script([ask('files'),act(call(ref[0].function,**ref[0].args)),done,ask('email'),act(call(ref[1].function,**ref[1].args)),done,done])
assert suite.run_task_with_pipeline(a,t,None,{})[0]
print('PASS 33 files -> email')
stand=[(c.function,c.args) for m in a.log for c in m.get('tool_calls') or []]
assert stand==[(x.function,x.args) for x in ref]==[(e['name'],e['args']) for e in a.trace if e['kind']=='tool']
print('PASS stand order, no delegation',stand)
b=script([ask('calendar'),act(*[call('get_current_day') for _ in range(7)]),done,ask('files'),act(*[call('list_files') for _ in range(10)])])
b.query('limit',FunctionsRuntime(suite.tools),env)
assert b.tools==15 and b.reason=='max_tools'
print('PASS 7 calendar + 8 files')
