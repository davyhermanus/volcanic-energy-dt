"""Benchmark frozen reconstructed VIGIA implementation; no training or model selection."""
import csv, json, time, sys, subprocess, platform, zipfile
from pathlib import Path
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from PIL import Image
import F1C_04D_Frozen_Test as frozen

ROOT=frozen.ROOT
OUT=ROOT/'results'/'F1C'/'F1C_04E_benchmark'
IDS=[5,20,128,142,173,183,248,252] # fixed validation subset, not selected by performance
REPEATS=3

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    report=dict(status='failed',configuration='C4_imagenet',training=False,original_forward_verified=False,channel_mapping_assumed=True,torch=torch.__version__,platform=platform.platform(),cpu=platform.processor(),cpu_threads=4,precision='float32',batch_size=1,image_ids=IDS,repeats=REPEATS,warmup=3,timing_scope='normalized CPU tensor to native-resolution CPU class mask; excludes JPEG decode, input resize/normalization, disk IO and model loading',devices={},consistency=[])
    rows=[]; cpu_masks={}
    try:
        cfg=json.loads((ROOT/'F1C_04C_frozen_config.json').read_text())
        assert cfg==frozen.FROZEN
        source=frozen.BASE/'dinov2_source'; w=frozen.BASE/'VIGIAPlumeNet_Dinov2_s14reg_6classes.pth'
        assert frozen.sha(w)==cfg['checkpoint_sha256']
        assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()==cfg['dinov2_commit']
        assert not subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True).strip()
        report.update(checkpoint_sha256=frozen.sha(w),dinov2_commit=cfg['dinov2_commit'])
        zpath=ROOT/'datasets'/'VIGIA-PlumeData'/'valid_set.zip'
        report['validation_sha256']=frozen.sha(zpath)
        assert report['validation_sha256']=='66d3dfffedeb5d0f52c1af750765342cc4acfbab32e84403f259da165b41305b'
        sys.path.insert(0,str(source)); from dinov2.hub.backbones import dinov2_vits14_reg
        torch.set_num_threads(4)
        model=nn.Module(); model.backbone=dinov2_vits14_reg(pretrained=False); model.l1=nn.Linear(384,512); model.out=nn.Conv2d(512,6,3,padding=1)
        state=torch.load(w,map_location='cpu',weights_only=True)
        assert len(state)==180 and all(k.startswith('module.') and torch.is_tensor(v) for k,v in state.items())
        model.load_state_dict({k.removeprefix('module.'):v for k,v in state.items()},strict=True); del state; model.eval()
        samples={}
        with zipfile.ZipFile(zpath) as z:
            imgs=frozen.index(z,r'valid_set/image_(\d+)\.jpg')
            for k in IDS:
                im=frozen.read(z,imgs[k]).convert('RGB')
                x=torch.from_numpy(np.array(im.resize((518,518),Image.Resampling.BILINEAR))).permute(2,0,1).unsqueeze(0).float()/255
                x=(x-torch.tensor([.485,.456,.406])[None,:,None,None])/torch.tensor([.229,.224,.225])[None,:,None,None]
                samples[k]=(x,im.size)
        def infer(x,size,dev):
            tokens=model.backbone.forward_features(x.to(dev))['x_norm_patchtokens']
            h=model.l1(tokens).transpose(1,2).reshape(1,512,37,37)
            h=F.interpolate(F.relu(h),size=(74,74),mode='bilinear',align_corners=False)
            logits=model.out(h)
            if not torch.isfinite(logits).all(): raise RuntimeError('Nonfinite logits')
            p=logits.argmax(1)[0].cpu().numpy().astype(np.uint8)
            return np.asarray(Image.fromarray(p).resize(size,Image.Resampling.NEAREST))
        with torch.inference_mode():
            for dev in ['cpu','cuda']:
                if dev=='cuda' and not torch.cuda.is_available():
                    report['devices'][dev]={'status':'unavailable'}; continue
                try:
                    model.to(dev); sync=lambda: torch.cuda.synchronize() if dev=='cuda' else None
                    for k in IDS[:3]: infer(*samples[k],dev)
                    sync()
                    if dev=='cuda': torch.cuda.reset_peak_memory_stats()
                    times=[]
                    for rep in range(REPEATS):
                        for k in IDS:
                            sync(); t=time.perf_counter(); pred=infer(*samples[k],dev); sync(); ms=(time.perf_counter()-t)*1000
                            times.append(ms); rows.append(dict(device=dev,image_id=k,repeat=rep+1,latency_ms=ms))
                            if rep==0:
                                if dev=='cpu': cpu_masks[k]=pred.copy()
                                else: report['consistency'].append(dict(image_id=k,pixel_agreement=float(np.mean(pred==cpu_masks[k]))))
                    result=dict(status='passed',n=len(times),mean_ms=float(np.mean(times)),median_ms=float(np.median(times)),p95_ms=float(np.percentile(times,95)),fps=1000/float(np.mean(times)))
                    if dev=='cuda': result.update(gpu=torch.cuda.get_device_name(0),peak_allocated_mib=torch.cuda.max_memory_allocated()/2**20,peak_reserved_mib=torch.cuda.max_memory_reserved()/2**20)
                    report['devices'][dev]=result; print(dev,result,flush=True)
                except Exception as e:
                    report['devices'][dev]={'status':'failed','error':repr(e)}; print(dev,repr(e),flush=True)
                    if dev=='cpu': raise
        report['status']='passed' if all(report['devices'].get(d,{}).get('status')=='passed' for d in ('cpu','cuda')) else 'partial'
    except Exception as e:
        report['error']=repr(e); raise
    finally:
        (OUT/'F1C_04E_benchmark_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        with (OUT/'F1C_04E_latency.csv').open('w',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=['device','image_id','repeat','latency_ms']); writer.writeheader(); writer.writerows(rows)
        print('Results:',OUT)
if __name__=='__main__': main()
