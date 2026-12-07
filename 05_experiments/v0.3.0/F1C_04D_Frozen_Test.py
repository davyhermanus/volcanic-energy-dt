"""Frozen test evaluation of reconstructed VIGIA candidate; not original forward."""
from pathlib import Path
import argparse, hashlib, io, json, subprocess, sys, zipfile, re, time
import numpy as np
from PIL import Image
import torch
from torch import nn
import torch.nn.functional as F
ROOT=Path(__file__).resolve().parent
BASE=ROOT/'models'/'VIGIA-PlumeNet'
ZIP=ROOT/'datasets'/'VIGIA-PlumeData'/'test_set.zip'
OUT=ROOT/'results'/'F1C'/'F1C_04D_frozen_test'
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
    from PIL import ImageDraw
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((ROOT/'F1C_04C_frozen_config.json').read_text())
    expected=FROZEN
    if frozen!=expected: raise ValueError('Frozen configuration differs from recorded protocol')
    report={'status':'failed','protocol':frozen,'device':'cpu','torch':torch.__version__,'training':False,'test_used':True}
    try:
        w=BASE/'VIGIAPlumeNet_Dinov2_s14reg_6classes.pth'; source=BASE/'dinov2_source'
        assert sha(w)==frozen['checkpoint_sha256'] and sha(ZIP)==frozen['test_sha256']
        assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()==frozen['dinov2_commit']
        assert not subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True).strip()
        sys.path.insert(0,str(source)); from dinov2.hub.backbones import dinov2_vits14_reg
        torch.set_num_threads(4)
        model=nn.Module(); model.backbone=dinov2_vits14_reg(pretrained=False); model.l1=nn.Linear(384,512); model.out=nn.Conv2d(512,6,3,padding=1)
        state=torch.load(w,map_location='cpu',weights_only=True)
        assert len(state)==180 and all(k.startswith('module.') and torch.is_tensor(v) for k,v in state.items())
        model.load_state_dict({k.removeprefix('module.'):v for k,v in state.items()},strict=True); del state; model.eval()
        total=np.zeros((6,6),dtype=np.int64); rows=[]; start=time.perf_counter()
        (OUT/'masks').mkdir(exist_ok=True)
        with zipfile.ZipFile(ZIP) as z, torch.inference_mode():
            images=index(z,r'test_set/image_(\d+)\.jpg'); masks=index(z,r'test_set/labels/label_(\d+)\.png')
            assert set(images)==set(masks) and len(images)==56
            for i,k in enumerate(sorted(images),1):
                im=read(z,images[k]).convert('RGB'); mask=read(z,masks[k]); assert im.size==mask.size
                raw=np.asarray(mask); assert raw.ndim==2 and raw.min()>=0 and raw.max()<=7
                gt=LUT[raw]; x=torch.from_numpy(np.array(im.resize((518,518),Image.Resampling.BILINEAR))).permute(2,0,1).unsqueeze(0).float()/255
                inp=(x-torch.tensor([.485,.456,.406])[None,:,None,None])/torch.tensor([.229,.224,.225])[None,:,None,None]
                tokens=model.backbone.forward_features(inp)['x_norm_patchtokens']; assert tokens.shape==(1,1369,384) and torch.isfinite(tokens).all()
                p=predict(model,tokens,True,True); pred=np.asarray(Image.fromarray(p).resize(mask.size,Image.Resampling.NEAREST))
                cm=confusion(gt,pred); total+=cm
                Image.fromarray(pred).save(OUT/'masks'/f'label_{k}.png')
                fractions=cm.sum(0)/cm.sum(); actual=cm.sum(1)/cm.sum()
                rows.append({'id':k,**metrics(cm),'predicted_fraction':fractions.tolist(),'ground_truth_fraction':actual.tolist()})
                if k in [23,51,60]:
                    canvas=Image.new('RGB',(960,344),'white'); draw=ImageDraw.Draw(canvas)
                    for j,(name,panel) in enumerate([('Original',im),('Ground truth',Image.fromarray(COLORS[gt])),('Frozen prediction',Image.fromarray(COLORS[pred]))]):
                        panel.thumbnail((310,310),Image.Resampling.NEAREST if j else Image.Resampling.BILINEAR); canvas.paste(panel,(j*320,24)); draw.text((j*320,4),name,fill='black')
                    canvas.save(OUT/f'image_{k}_review.png')
                print(f'{i}/56 image {k}',flush=True)
        assert total.sum(1).tolist()==[87339920,3397139,78005643,13985150,2471336,10826]
        report.update(status='passed',image_count=len(rows),results=metrics(total),rows=rows,elapsed_seconds=time.perf_counter()-start)
    except Exception as e:
        report['error']=repr(e); raise
    finally:
        (OUT/'F1C_04D_test_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('Report:',OUT/'F1C_04D_test_report.json')
FROZEN = {'selected_config': 'C4_imagenet', 'selection_rule': 'pooled native-resolution macro IoU', 'validation_report_sha256': '3b0768490346dde72fc012038e109cafe2cc26990fb2c014b82fef53bf1ccf5c', 'validation_images': [5, 6, 7, 8, 17, 18, 19, 20, 21, 22, 38, 43, 49, 109, 111, 114, 118, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 142, 143, 144, 145, 146, 152, 164, 170, 171, 172, 173, 178, 183, 184, 185, 192, 196, 201, 218, 222, 226, 248, 252], 'validation_miou': 0.5484219853870941, 'checkpoint_sha256': '5627618a440a80a86f73525a53cb90a7f61e5c2e06a0c8926ae9600f79f561a1', 'dinov2_commit': '7764ea0f912e53c92e82eb78a2a1631e92725fc8', 'test_sha256': '40cd8ace4dcd6cac6ffab9ebd4abf5c90932d547fe0f3b4df4ebe332b493f471', 'raw_to_candidate': [0, 1, 2, 3, 3, 4, 4, 5], 'class_names': ['background', 'eruption column', 'land', 'ash emissions', 'non-ash emissions', 'lava'], 'configuration': {'input_size': [518, 518], 'input_resize': 'PIL bilinear square', 'normalization': 'imagenet', 'relu': True, 'feature_upsample': [74, 74], 'feature_interpolation': 'bilinear align_corners=False', 'conv_padding': 1, 'prediction_resize': 'nearest after argmax'}, 'original_forward_verified': False, 'channel_mapping_assumed': True, 'training': False, 'test_visualizations_previously_inspected': True}
if __name__=='__main__': main()
