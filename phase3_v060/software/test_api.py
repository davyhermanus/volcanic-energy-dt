"""Isolated API acceptance test using copied F4 database. No real inference or model outputs."""
import tempfile,pathlib,os,shutil,json,io,hashlib,asyncio
from PIL import Image
import httpx
root=pathlib.Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as temp:
 p=pathlib.Path(temp);s=p/'results/F4_01_digital_twin';s.mkdir(parents=True)
 for n in ['F4_01_report.json','digital_twin.sqlite']:shutil.copy(root/'results/F4_01_digital_twin'/n,s/n)
 os.environ['ENERGY_ROOT']=str(p);os.environ['ENERGY_RUNTIME']=str(p/'runtime');os.environ.pop('ENERGY_TOKEN',None)
 import server
 async def main():
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app,client=('127.0.0.1',123)),base_url='http://test') as c:
   assert (await c.get('/health')).status_code==200
   r=await c.get('/api/v1/twin?sim_min=60');assert r.json()['counts']==dict(deferred=91,pending=55,in_progress=5,simulated_completed=29);print('Twin replay PASS')
   assert (await c.get('/')).status_code==200
   def fail(*a):raise RuntimeError('TEST: model unavailable')
   server.infer=fail
   b=io.BytesIO();Image.new('RGB',(16,16)).save(b,'JPEG');raw=b.getvalue();id='test-evidence-123456789';m={'id':id,'mode':'detection','mime':'image/jpeg','size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
   async def post(m):return await c.post('/api/v1/inspections',headers={'Idempotency-Key':id},data={'metadata':json.dumps(m)},files={'media':('test.jpg',raw,'image/jpeg')})
   r=await post(m);assert r.status_code==200 and r.json()['accepted'];r=await c.get('/api/v1/inspections/'+id);assert r.json()['inference_status']=='failed';assert (await post(m)).status_code==200;assert len((await c.get('/api/v1/inspections')).json())==1;assert (await post({**m,'notes':'different'})).status_code==409;assert (await post({**m,'sha256':'bad'})).status_code==400;print('Durable receipt, failure, retry, duplicate, conflict, hash rejection PASS')
   assert server.sha(s/'digital_twin.sqlite')==server.REPORT['outputs']['digital_twin.sqlite'];print('Source unchanged PASS')
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app,client=('192.0.2.1',123)),base_url='http://test') as c:
   assert (await c.get('/api/v1/twin')).status_code==403;print('Remote access blocked without token PASS')
 asyncio.run(main())
