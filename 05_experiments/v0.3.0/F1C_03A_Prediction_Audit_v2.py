from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from PIL import Image
import numpy as np
import hashlib, json, re
from collections import Counter
ROOT=Path(r'D:\VolcanicEnergy-DT')
PRED=ROOT/'models/VIGIA-PlumeNet/results_VIGIAPlumeData_testset'
OUT=ROOT/'results/F1C/audit'; OUT.mkdir(parents=True,exist_ok=True)
def ident(name):
    m=re.fullmatch(r'(?:image|label)_(\d+)',Path(name.replace('\\','/')).stem,re.I)
    return int(m.group(1)) if m else None
def index(names):
    d={}
    for n in names:
        i=ident(str(n))
        if i is None or i in d: raise ValueError(f'Unrecognized or duplicate ID: {n}')
        d[i]=n
    return d
def inspect(raw):
    with Image.open(BytesIO(raw)) as im:
        a=np.asarray(im); mode=im.mode; size=list(im.size)
        palette=im.getpalette() if mode=='P' else None
        # Exact unique values for scalar masks; bounded sample for color images.
        if a.ndim==2:
            vals,counts=np.unique(a,return_counts=True)
            info={'unique_count':len(vals),'values':vals[:256].tolist(),'counts':counts[:256].tolist(),'palette':palette}
        else:
            flat=a.reshape(-1,a.shape[-1]); stride=max(1,len(flat)//100000)
            vals=np.unique(flat[::stride],axis=0)
            info={'sampled_unique_colors':len(vals),'sample_colors':vals[:32].tolist(),'sample_stride':stride}
        return {'mode':mode,'size':size,'shape':list(a.shape),'dtype':str(a.dtype),'sha256':hashlib.sha256(raw).hexdigest(),**info}
rows=[]
with ZipFile(ROOT/'datasets/VIGIA-PlumeData/test_set.zip') as z:
    gt=index([n for n in z.namelist() if '/labels/' in n.replace('\\','/').lower() and n.lower().endswith('.png')])
    pred=index(sorted(PRED.glob('*.png')))
    for i in sorted(gt.keys() & pred.keys()):
        g=inspect(z.read(gt[i])); p=inspect(pred[i].read_bytes())
        rows.append({'id':i,'ground_truth':g,'prediction':p,'same_size':g['size']==p['size']})
report={'ground_truth_count':len(gt),'prediction_count':len(pred),'paired_count':len(rows),'missing_prediction':sorted(gt.keys()-pred.keys()),'extra_prediction':sorted(pred.keys()-gt.keys()),'same_size_count':sum(r['same_size'] for r in rows),'prediction_modes':dict(Counter(r['prediction']['mode'] for r in rows)),'rows':rows,'note':'Format audit only. No semantic mapping, metrics, or model inference performed. Color uniqueness is sampled; palette indices are not assumed to be class IDs.'}
path=OUT/'F1C_03A_prediction_audit.json'; path.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2)); print('Saved:',path)
