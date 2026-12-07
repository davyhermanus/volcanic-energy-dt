from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import re, json, hashlib
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parent
ZIP = ROOT / 'datasets/VIGIA-PlumeData/valid_set.zip'
OUT = ROOT / 'results/F1C/audit/label_mapping'
OUT.mkdir(parents=True, exist_ok=True)
# Diagnostic colors only; not the official semantic palette.
COLORS = np.array([(70,70,70),(255,120,0),(40,180,60),(180,60,200),(255,230,30),(0,190,220),(230,50,70),(150,110,45)], dtype=np.uint8)

def index(z, pattern):
    result = {}
    for name in z.namelist():
        m = re.fullmatch(pattern, name.replace('\\','/'), re.I)
        if m:
            i = int(m.group(1))
            if i in result: raise ValueError(f'Duplicate ID {i}: {name}')
            result[i] = name
    return result

def read(z, name):
    with Image.open(BytesIO(z.read(name))) as im:
        return im.copy()

def fit(im, size):
    return ImageOps.contain(im.convert('RGB'), size)

with ZipFile(ZIP) as z:
    masks = index(z, r'valid_set/labels/label_(\d+)\.png')
    images = index(z, r'valid_set/image_(\d+)\.jpg')
    vis = index(z, r'valid_set/visualizations/image_(\d+)\.png')
    ids = sorted(set(masks)&set(images)&set(vis))
    rows, totals = [], Counter()
    for i in ids:
        mask = read(z,masks[i]); a=np.asarray(mask)
        if a.ndim != 2: raise ValueError(f'Mask {i} not class-index format')
        vals,counts=np.unique(a,return_counts=True)
        if not set(map(int,vals)) <= set(range(8)): raise ValueError(f'Unexpected labels {i}: {vals}')
        counts=dict(zip(map(int,vals),map(int,counts))); totals.update(counts)
        rows.append(dict(id=i,mask_size=list(mask.size),image_size=list(read(z,images[i]).size),visualization_size=list(read(z,vis[i]).size),pixel_counts=counts))
    # Choose two examples per label using largest pixel fraction, matching dimensions only.
    selected={}
    for label in range(8):
        eligible=[r for r in rows if r['mask_size']==r['image_size'] and r['pixel_counts'].get(label,0)>0]
        eligible.sort(key=lambda r:(-r['pixel_counts'][label]/sum(r['pixel_counts'].values()),r['id']))
        selected[label]=[r['id'] for r in eligible[:2]]
    for label, chosen in selected.items():
        if not chosen: continue
        sheet=Image.new('RGB',(1200,80+len(chosen)*550),'white'); d=ImageDraw.Draw(sheet)
        d.text((20,10),f'RAW LABEL {label} - diagnostic highlight (magenta); official visualization below',fill='black')
        for j,i in enumerate(chosen):
            y=45+j*550
            original=read(z,images[i]); a=np.asarray(read(z,masks[i])); visual=read(z,vis[i])
            highlight=np.repeat(np.where(a==label,220,35).astype(np.uint8)[...,None],3,axis=2); highlight[a==label]=(255,0,180)
            d.text((20,y),f'ID {i} | Original | Raw label {label} highlighted | Diagnostic all-label mask',fill='black')
            for x,im in [(20,original),(410,Image.fromarray(highlight)),(800,Image.fromarray(COLORS[a]))]:
                sheet.paste(fit(im,(370,240)),(x,y+20))
            d.text((20,y+270),'Official visualization (unmodified except display resizing)',fill='black')
            sheet.paste(fit(visual,(1160,250)),(20,y+290))
        sheet.save(OUT/f'label_{label}_review.png')
    report=dict(zip_sha256=hashlib.sha256(ZIP.read_bytes()).hexdigest(),counts=dict(images=len(images),masks=len(masks),visualizations=len(vis),paired=len(ids)),unpaired_ids=sorted((set(images)|set(masks)|set(vis))-set(ids)),pixel_counts=dict(totals),selected_examples=selected,rows=rows,semantic_mapping_verified=False,notes='Diagnostic colors are arbitrary. Review official legend and highlighted regions manually. No model inference or test data used.')
    (OUT/'F1C_03E_label_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('Done:',OUT)
print('Paired:',len(ids),'Selected:',selected)
