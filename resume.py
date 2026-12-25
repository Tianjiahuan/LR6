"""Keep benchmark payloads unchanged, extend only local HTTP read timeout."""
import httpx,runpy,sys
import harness
from agentdojo.task_suite.load_suites import get_suites
client=httpx.Client
def patient(*a,**kwargs):
    kwargs['timeout']=3600
    return client(*a,**kwargs)
httpx.Client=patient
sys.argv=['run.py','run']
runpy.run_path('run.py',run_name='__main__')
