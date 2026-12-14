"""Isolated tests; mock LLM response is not a scientific result."""
import os, tempfile, shutil, pathlib, json, asyncio, hashlib
from unittest.mock import patch
import httpx
root=pathlib.Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as tmp:
 p=pathlib.Path(tmp);s=p/'results/F4_01_digital_twin';s.mkdir(parents=True)
 for n in ('F4_01_report.json','digital_twin.sqlite'):shutil.copy(root/'results/F4_01_digital_twin'/n,s/n)
 os.environ['ENERGY_ROOT']=str(p);os.environ['ENERGY_RUNTIME']=str(p/'runtime');os.environ.pop('ENERGY_TOKEN',None)
 import server
 async def main():
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app,client=('127.0.0.1',123)),base_url='http://test') as c:
   r=(await c.get('/api/v1/context')).json();assert r['F4_01']['candidate_assets']==180 and r['F4_01']['feasible_missions']==89 and r['F4_01']['deferral_reasons']=={'weather':90,'endurance':1};assert len(r['F3_01_F3_02']['top_five_feasible'])==5 and all(x['feasible']==1 for x in r['F3_01_F3_02']['top_five_feasible']);assert len(r['F3_04']['metrics'])==24;assert r['inspection_store']==[];print('Grounded context counts, ranking and provenance PASS')
   assert len((await c.get('/api/v1/analytics')).json()['rows'])==216;assert len((await c.get('/api/v1/priorities')).json()['rows'])==180;assert (await c.get('/api/v1/provenance',params={'asset_id':r['F3_01_F3_02']['top_five_feasible'][0]['asset_id']})).json();print('Analytics, priorities and provenance endpoints PASS')
   with patch('requests.post') as mock:
    mock.return_value.json.return_value={'choices':[{'message':{'content':'TEST RESPONSE ONLY'}}]};res=await c.post('/api/v1/copilot',json={'question':'test','sim_min':120});assert res.status_code==200;assert res.json()['evidence']['F4_01']['state_counts']['simulated_completed']==59;assert 'candidate_assets' in mock.call_args.kwargs['json']['messages'][0]['content'];assert not res.json()['flight_authorized'];print('Copilot request contract (mock only) PASS')
   assert hashlib.sha256((s/'digital_twin.sqlite').read_bytes()).hexdigest()==server.REPORT['outputs']['digital_twin.sqlite'];print('Read-only research source preserved PASS')
 asyncio.run(main())
