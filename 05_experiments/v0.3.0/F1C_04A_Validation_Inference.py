"""Validation-only candidate reconstruction; not original VIGIA forward."""
from pathlib import Path
import argparse, hashlib, io, json, subprocess, sys, zipfile, re, time
import numpy as np
from PIL import Image
import torch
from torch import nn
import torch.nn.functional as F
ROOT=Path(__file__).resolve().parent
BASE=ROOT/'models'/'VIGIA-PlumeNet'
ZIP=ROOT/'datasets'/'VIGIA-PlumeData'/'valid_set.zip'
OUT=ROOT/'results'/'F1C'/'F1C_04A_validation'
LUT=np.array([0,1,2,3,3,4,4,5],dtype=np.uint8)
NAMES=['background','eruption column','land','ash emissions','non-ash emissions','lava']
COLORS=np.array([[31,119,180],[255,127,14],[44,160,44],[148,103,138],[162,161,78],[23,190,207]],dtype=np.uint8)
CONFIGS={f'{c}_{n}':(relu,up,n) for c,relu,up in [('C1',False,False),('C2',True,False),('C3',False,True),('C4',True,True)] for n in ['imagenet','unit']}
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def index(z,pattern):
    d={}
    for name in z.namelist():
        m=re.fullmatch(pattern,name.replace('\\','/'))
        if m:
            k=int(m[1]); assert k not in d; d[k]=name
    return d
def read(z,n):
    with Image.open(io.BytesIO(z.read(n))) as im: return im.copy()
def confusion(gt,pred):
    return np.bincount(gt.astype(np.int64).ravel()*6+pred.ravel(),minlength=36).reshape(6,6)
def metrics(cm):
    tp=np.diag(cm); gt=cm.sum(1); pr=cm.sum(0); union=gt+pr-tp
    iou=[float(t/u) if u else None for t,u in zip(tp,union)]
    dice=[float(2*t/u) if u else None for t,u in zip(tp,gt+pr)]
    return dict(miou=float(np.mean([x for x in iou if x is not None])),iou=iou,dice=dice,pixel_accuracy=float(tp.sum()/cm.sum()),support=gt.tolist(),confusion=cm.tolist())
def predict(model,tokens,relu,up):
    h=model.l1(tokens).transpose(1,2).reshape(1,512,37,37)
    if relu: h=F.relu(h)
    # Explicit candidate: modest 2x feature upsampling, not claimed original scale.
    if up: h=F.interpolate(h,size=(74,74),mode='bilinear',align_corners=False)
    logits=model.out(h)
    if not torch.isfinite(logits).all(): raise RuntimeError('Nonfinite logits')
    return logits.argmax(1)[0].numpy().astype(np.uint8)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--pilot',action='store_true'); args=ap.parse_args()
    out=OUT/('pilot' if args.pilot else 'full'); out.mkdir(parents=True,exist_ok=True)
    report={'status':'failed','training':False,'test_used':False,'original_forward_verified':False,'channel_mapping_assumed':True,'class_names':NAMES,'raw_to_candidate':LUT.tolist(),'torch':torch.__version__,'device':'cpu','configs':CONFIGS,'selection_metric':'pooled native-resolution macro IoU','prediction_resize':'nearest after argmax','upsampling_candidate':'bilinear 37 to 74 before convolution','input_resize':'PIL bilinear square 518','excluded_ids':[151]}
    try:
        w=BASE/'VIGIAPlumeNet_Dinov2_s14reg_6classes.pth'; source=BASE/'dinov2_source'
        report['checkpoint_sha256']=sha(w); report['validation_sha256']=sha(ZIP)
        assert report['checkpoint_sha256']=='5627618a440a80a86f73525a53cb90a7f61e5c2e06a0c8926ae9600f79f561a1'
        assert report['validation_sha256']=='66d3dfffedeb5d0f52c1af750765342cc4acfbab32e84403f259da165b41305b'
        report['commit']=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
        assert report['commit']=='7764ea0f912e53c92e82eb78a2a1631e92725fc8'
        assert not subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True).strip()
        sys.path.insert(0,str(source)); from dinov2.hub.backbones import dinov2_vits14_reg
        torch.set_num_threads(4)
        model=nn.Module(); model.backbone=dinov2_vits14_reg(pretrained=False); model.l1=nn.Linear(384,512); model.out=nn.Conv2d(512,6,3,padding=1)
        state=torch.load(w,map_location='cpu',weights_only=True)
        assert all(k.startswith('module.') and torch.is_tensor(v) for k,v in state.items())
        model.load_state_dict({k.removeprefix('module.'):v for k,v in state.items()},strict=True); del state; model.eval()
        totals={k:np.zeros((6,6),dtype=np.int64) for k in CONFIGS}; rows=[]; start=time.perf_counter()
        with zipfile.ZipFile(ZIP) as z, torch.inference_mode():
            images=index(z,r'valid_set/image_(\d+)\.jpg'); masks=index(z,r'valid_set/labels/label_(\d+)\.png')
            assert set(images)==set(masks) and len(images)==53
            ids=[20,128,248] if args.pilot else sorted(set(images)-{151}); report['image_ids']=ids
            for i,k in enumerate(ids,1):
                im=read(z,images[k]).convert('RGB'); mask=read(z,masks[k]); assert im.size==mask.size
                raw=np.asarray(mask); assert raw.ndim==2 and raw.min()>=0 and raw.max()<=7
                gt=LUT[raw]; x=torch.from_numpy(np.array(im.resize((518,518),Image.Resampling.BILINEAR))).permute(2,0,1).unsqueeze(0).float()/255
                row={'id':k,'config_metrics':{}}
                previews=[]
                for norm in ['imagenet','unit']:
                    inp=(x-torch.tensor([.485,.456,.406])[None,:,None,None])/torch.tensor([.229,.224,.225])[None,:,None,None] if norm=='imagenet' else x
                    tokens=model.backbone.forward_features(inp)['x_norm_patchtokens']; assert tokens.shape==(1,1369,384) and torch.isfinite(tokens).all()
                    for name,(relu,up,n) in CONFIGS.items():
                        if n!=norm: continue
                        p=predict(model,tokens,relu,up); pred=np.asarray(Image.fromarray(p).resize(mask.size,Image.Resampling.NEAREST))
                        cm=confusion(gt,pred); totals[name]+=cm; row['config_metrics'][name]=metrics(cm)
                        if k in [20,128,248]: previews.append((name,p))
                if previews:
                    from PIL import ImageDraw
                    canvas=Image.new('RGB',(900,3*320),'white'); draw=ImageDraw.Draw(canvas)
                    panels=[('Original',im),('Ground truth',Image.fromarray(COLORS[gt]))]+[(n,Image.fromarray(COLORS[p])) for n,p in previews]
                    canvas=Image.new('RGB',(1000,3*270),'white'); draw=ImageDraw.Draw(canvas)
                    for j,(n,p) in enumerate(panels):
                        xx=(j%4)*250; yy=(j//4)*270; p=p.resize((240,240),Image.Resampling.NEAREST) if j>=2 else p.resize((240,240),Image.Resampling.BILINEAR if j==0 else Image.Resampling.NEAREST)
                        canvas.paste(p,(xx,yy+22)); draw.text((xx+4,yy+3),n,fill='black')
                    canvas.save(out/f'image_{k}_review.png')
                rows.append(row); print(f'{i}/{len(ids)} image {k}',flush=True)
        report['results']={k:metrics(v) for k,v in totals.items()}; report['ranking']=sorted(totals,key=lambda k:report['results'][k]['miou'],reverse=True); report['rows']=rows; report['elapsed_seconds']=time.perf_counter()-start; report['status']='passed'
    except Exception as e:
        report['error']=repr(e); raise
    finally:
        (out/'F1C_04A_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('Report:',out/'F1C_04A_report.json')
if __name__=='__main__': main()
