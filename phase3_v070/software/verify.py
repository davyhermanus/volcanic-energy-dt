from pathlib import Path
import json,sqlite3,importlib,sys
from ai_engine import checkpoint,sha
root=Path(__file__).resolve().parent.parent
r={}
for n in ['fastapi','uvicorn','multipart','streamlit','requests','PIL','torch','torchvision','ultralytics','cv2','lap']:
 try:m=importlib.import_module(n);r[n]={'status':'PASS','version':getattr(m,'__version__','installed')}
 except Exception as e:r[n]={'status':'FAIL','error':str(e)}
for mode in ['detection','segmentation','solar']:
 try:p,h=checkpoint(root,mode);r[mode]={'status':'PASS','sha256':h}
 except Exception as e:r[mode]={'status':'FAIL','error':str(e)}
try:
 p=root/'results/F4_01_digital_twin';report=json.loads((p/'F4_01_report.json').read_text());assert sha(p/'digital_twin.sqlite')==report['outputs']['digital_twin.sqlite'];c=sqlite3.connect((p/'digital_twin.sqlite').as_uri()+'?mode=ro',uri=True);assert c.execute('pragma integrity_check').fetchone()[0]=='ok';c.close();r['digital_twin']={'status':'PASS'}
except Exception as e:r['digital_twin']={'status':'FAIL','error':str(e)}
try:
 import requests
 a=requests.get('http://127.0.0.1:1234/v1/models',timeout=5);a.raise_for_status();r['llm_endpoint']={'status':'PASS','models':[x['id'] for x in a.json()['data']]}
except Exception as e:r['llm_endpoint']={'status':'FAIL','error':str(e)}
print(json.dumps(r,indent=2));out=root/'software_verification.json';out.write_text(json.dumps(r,indent=2));print('Report:',out)
