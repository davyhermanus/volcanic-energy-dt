"""Frozen C4 evidence extraction. No training, calibration or risk estimation."""
import argparse, csv, json, math, subprocess, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
import torch
from torch import nn
import torch.nn.functional as F
import F1C_04D_Frozen_Test as base

GROUPS={'ash_only':[3], 'column_plus_ash':[1,3], 'all_emissions':[1,3,4]}

def evidence(logits, size):
    if logits.shape != (1,6,74,74) or not torch.isfinite(logits).all():
        raise ValueError('Invalid logits')
    p=logits.float().softmax(1)[0].cpu().numpy()
    mask=p.argmax(0).astype(np.uint8)
    native=np.asarray(Image.fromarray(mask).resize(size,Image.Resampling.NEAREST))
    h=-(p*np.log(np.maximum(p,1e-12))).sum(0)/math.log(6)
    conf=p.max(0)
    fractions=np.bincount(native.ravel(),minlength=6)/native.size
    return native, {'class_fraction':dict(zip(base.NAMES,fractions.tolist())),
        'mean_normalized_entropy':float(h.mean()),'mean_max_softmax':float(conf.mean()),
        'per_predicted_class_mean_softmax':{name:float(conf[mask==i].mean()) if (mask==i).any() else None for i,name in enumerate(base.NAMES)},
        'visual_indicators':{name:{'hard_fraction_native':float(fractions[ids].sum()),'mean_softmax_grid':float(p[ids].sum(0).mean())} for name,ids in GROUPS.items()}}

def summary(rows):
    out={}
    for name,ids in GROUPS.items():
        cm=sum((np.asarray(r['confusion'],dtype=np.int64) for r in rows),np.zeros((6,6),dtype=np.int64))
        tp=int(cm[np.ix_(ids,ids)].sum()); gt=int(cm[ids,:].sum()); pr=int(cm[:,ids].sum())
        errors=np.array([r['visual_indicators'][name]['error_fraction'] for r in rows])
        out[name]={'binary_iou':tp/(gt+pr-tp) if gt+pr-tp else None,'recall':tp/gt if gt else None,'precision':tp/pr if pr else None,'area_mae_pp':float(abs(errors).mean()*100),'area_bias_pp':float(errors.mean()*100),'area_rmse_pp':float(np.sqrt((errors**2).mean())*100)}
    return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--device',choices=['cpu','cuda'],default='cuda'); args=ap.parse_args()
    root=base.ROOT; out=root/'results'/'F1C'/'F1C_05_evidence'; out.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((root/'F1C_04C_frozen_config.json').read_text()); assert frozen==base.FROZEN
    w=base.BASE/'VIGIAPlumeNet_Dinov2_s14reg_6classes.pth'; source=base.BASE/'dinov2_source'
    assert base.sha(w)==frozen['checkpoint_sha256']
    assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()==frozen['dinov2_commit']
    assert not subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True).strip()
    if args.device=='cuda' and not torch.cuda.is_available(): raise RuntimeError('CUDA unavailable; rerun with --device cpu')
    sys.path.insert(0,str(source)); from dinov2.hub.backbones import dinov2_vits14_reg
    torch.set_num_threads(4); device=torch.device(args.device)
    model=nn.Module(); model.backbone=dinov2_vits14_reg(pretrained=False); model.l1=nn.Linear(384,512); model.out=nn.Conv2d(512,6,3,padding=1)
    state=torch.load(w,map_location='cpu',weights_only=True); assert len(state)==180 and all(k.startswith('module.') and torch.is_tensor(v) for k,v in state.items())
    model.load_state_dict({k.removeprefix('module.'):v for k,v in state.items()},strict=True); del state; model.eval().to(device)
    report={'status':'passed','configuration':frozen,'device':args.device,'torch':torch.__version__,'training':False,'confidence_calibrated':False,'risk_estimated':False,'entropy_scope':'74x74 grid, normalized by ln(6)','grouped_indicators_status':'exploratory post-test analysis; not independent validation','splits':{}}
    test_report=json.loads((base.OUT/'F1C_04D_test_report.json').read_text()); assert test_report['status']=='passed' and test_report['protocol']==frozen
    old={r['id']:r for r in test_report['rows']}; records=[]
    for split,folder,hashval in [('validation','valid_set','66d3dfffedeb5d0f52c1af750765342cc4acfbab32e84403f259da165b41305b'),('test','test_set',frozen['test_sha256'])]:
        path=root/'datasets'/'VIGIA-PlumeData'/(folder+'.zip'); assert base.sha(path)==hashval
        rows=[]
        with zipfile.ZipFile(path) as z, torch.inference_mode():
            images=base.index(z,rf'{folder}/image_(\d+)\.jpg'); masks=base.index(z,rf'{folder}/labels/label_(\d+)\.png'); assert set(images)==set(masks)
            ids=sorted(set(images)-({151} if split=='validation' else set())); assert len(ids)==(52 if split=='validation' else 56)
            for k in ids:
                im=base.read(z,images[k]).convert('RGB'); raw=np.asarray(base.read(z,masks[k])); assert raw.shape==(im.height,im.width) and raw.min()>=0 and raw.max()<=7
                x=torch.from_numpy(np.array(im.resize((518,518),Image.Resampling.BILINEAR))).permute(2,0,1).unsqueeze(0).float()/255
                x=(x-torch.tensor([.485,.456,.406])[None,:,None,None])/torch.tensor([.229,.224,.225])[None,:,None,None]
                t=model.backbone.forward_features(x.to(device))['x_norm_patchtokens']; assert t.shape==(1,1369,384)
                h=F.relu(model.l1(t).transpose(1,2).reshape(1,512,37,37)); logits=model.out(F.interpolate(h,size=(74,74),mode='bilinear',align_corners=False))
                pred,ev=evidence(logits,im.size); cm=base.confusion(base.LUT[raw],pred); total=cm.sum()
                record={'schema_version':'1.0','source':'VIGIA-PlumeData','split':split,'image_id':k,'checkpoint_sha256':frozen['checkpoint_sha256'],'configuration':'C4_imagenet','channel_mapping_assumed':True,'confidence_calibrated':False,'location':None,'observation_timestamp':None,'risk_score':None,**ev}
                records.append(record); row={'id':k,'confusion':cm.tolist(),**ev}
                for name,g in GROUPS.items():
                    actual=float(cm[g,:].sum()/total); row['visual_indicators'][name]={**ev['visual_indicators'][name],'ground_truth_fraction':actual,'error_fraction':ev['visual_indicators'][name]['hard_fraction_native']-actual}
                # Keep ground truth out of operational evidence records.
                if split=='test':
                    with Image.open(base.OUT/'masks'/f'label_{k}.png') as previous: ref=np.asarray(previous); assert ref.shape==pred.shape; row['frozen_pixel_agreement']=float((ref==pred).mean())
                    row['frozen_confusion_equal']=bool(np.array_equal(cm,old[k]['confusion']))
                rows.append(row); print(f'{split}: {len(rows)}/{len(ids)} ID {k}',flush=True)
        report['splits'][split]={'image_count':len(rows),'summary':summary(rows),'mean_image_entropy':float(np.mean([r['mean_normalized_entropy'] for r in rows])),'rows':rows}
    report['test_min_frozen_pixel_agreement']=min(r['frozen_pixel_agreement'] for r in report['splits']['test']['rows'])
    (out/'F1C_05_evidence_report.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    (out/'F1C_05_observations.jsonl').write_text('\n'.join(json.dumps(r,allow_nan=False) for r in records)+'\n',encoding='utf-8')
    with (out/'F1C_05_area_errors.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f); writer.writerow(['split','image_id','indicator','predicted_fraction','ground_truth_fraction','error_fraction','mean_normalized_entropy','mean_max_softmax'])
        for split,data in report['splits'].items():
            for r in data['rows']:
                for name,v in r['visual_indicators'].items(): writer.writerow([split,r['id'],name,v['hard_fraction_native'],v['ground_truth_fraction'],v['error_fraction'],r['mean_normalized_entropy'],r['mean_max_softmax']])
    print('Completed:',out)
if __name__=='__main__': main()
