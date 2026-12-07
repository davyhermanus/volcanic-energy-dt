"""Frozen E1 evaluation. Run from CMD with the existing GPU environment.
No training. No tuning on holdout. Temporary copies protect dataset bytes.
"""
from pathlib import Path
import csv, json, hashlib, shutil, tempfile, time, gc
from collections import Counter
import cv2
import numpy as np
import yaml
import torch
import ultralytics
from ultralytics import YOLO

ROOT = Path(r'D:\VolcanicEnergy-DT')
DATA = ROOT / 'datasets/InsPLAD_YOLO_C_v1'
E1 = ROOT / 'runs/F1A/E1_YOLOv8n_320_Full'
OUT = ROOT / 'results/F1A_07_frozen_evaluation'
WEIGHT = E1 / 'weights/best.pt'
# All synthetic scenarios use JPEG quality 95, including the encoding control.
SCENARIOS = [
    ('S0_original', None, None),
    ('S0_jpeg_control', 0.0, 0.0),
    ('S1_light_haze', 0.15, 0.0),
    ('S2_medium_haze', 0.35, 0.0),
    ('S3_heavy_haze', 0.60, 0.0),
    ('S4_blur', 0.0, 2.0),
    ('S5_combined', 0.35, 2.0),
]
PARAMS = dict(imgsz=320, batch=2, device=0, workers=0, half=False,
              conf=0.001, iou=0.7, max_det=300, augment=False,
              rect=True, plots=True, split='val', verbose=False, seed=42)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save_json(p, value):
    p.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')

def write_csv(p, rows):
    with p.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

def transform(img, alpha, sigma):
    if alpha:
        img = np.rint((1-alpha)*img.astype(np.float32)+alpha*220).clip(0,255).astype(np.uint8)
    if sigma:
        img = cv2.GaussianBlur(img, (0,0), sigmaX=sigma, sigmaY=sigma)
    return img

def main():
    assert ultralytics.__version__ == '8.3.200', ultralytics.__version__
    assert torch.cuda.is_available()
    assert WEIGHT.is_file()
    assert shutil.disk_usage(ROOT).free >= 5*2**30, 'Need at least 5 GiB free on D:'
    assert not OUT.exists(), f'{OUT} already exists; preserve it before a new run.'
    e1report = json.loads((ROOT/'results/F1A_E1/E1_training_report.json').read_text())
    assert e1report['holdout_used'] is False
    assert Path(e1report['run']).resolve() == E1.resolve()
    args = yaml.safe_load((E1/'args.yaml').read_text())
    assert args['epochs']==50 and args['imgsz']==320 and args['seed']==42
    names = yaml.safe_load((DATA/'data_dev.yaml').read_text())['names']
    names = dict(enumerate(names)) if isinstance(names,list) else {int(k):v for k,v in names.items()}
    assert len(names)==18 and set(names)==set(range(18))
    OUT.mkdir(parents=True)
    weight_hash = sha(WEIGHT)
    protocol = dict(checkpoint=str(WEIGHT), checkpoint_sha256=weight_hash,
        source='same-source previously audited frozen holdout; no further model selection',
        scenarios=[dict(name=n,haze_alpha=a,blur_sigma_px=s) for n,a,s in SCENARIOS],
        haze_formula='I_out = round((1-alpha)*I + alpha*220), uint8; uniform veil, not physical ash model',
        blur='Gaussian blur at native resolution; applied after haze',
        jpeg_quality=95, settings=PARAMS, torch=torch.__version__, ultralytics=ultralytics.__version__,
        opencv=cv2.__version__, gpu=torch.cuda.get_device_name(0), training=False,
        precision_recall_note='Ultralytics reported P/R at scenario-specific mean-F1 operating point; not fixed-threshold operational recall.',
        limitations=['Synthetic visibility stress only, not real volcanic imagery','No cross-site validation','Single training seed','Latency is validator timing, not end-to-end UAV latency'])
    save_json(OUT/'evaluation_protocol.json',protocol)
    # Read holdout only after freezing protocol and checkpoint hash.
    images = sorted((DATA/'images/holdout').glob('*.jpg'))
    labels = {p.stem:p for p in (DATA/'labels/holdout').glob('*.txt')}
    assert len(images)==2626 and {p.stem for p in images}==set(labels)
    support=Counter(); manifest=[]
    with (ROOT/'results/F1A_03B_conversion/conversion_manifest.csv').open(encoding='utf-8-sig',newline='') as f:
        old={Path(r['image']).name:r for r in csv.DictReader(f) if r['partition']=='holdout'}
    assert set(old)=={p.name for p in images}
    for p in images:
        l=labels[p.stem]; ih,lh=sha(p),sha(l)
        assert ih==old[p.name]['image_sha256'] and lh==old[p.name]['label_sha256'], p
        for line in l.read_text().splitlines():
            c,*coords=line.split(); assert len(coords)==4 and int(c) in names
            support[int(c)]+=1
        manifest.append(dict(image=p.name,image_sha256=ih,label_sha256=lh))
    assert sum(support.values())==6323 and len(support)==17
    assert {names[c] for c in names if not support[c]}=={'sphere'}
    write_csv(OUT/'holdout_manifest.csv',manifest)
    write_csv(OUT/'class_support.csv',[dict(class_id=c,name=names[c],instances=support[c]) for c in names])
    shutil.copy2(ROOT/'results/F1A_E1/E1_training_report.json',OUT/'E1_training_report.json')
    shutil.copy2(E1/'args.yaml',OUT/'E1_args.yaml')
    shutil.copy2(E1/'results.csv',OUT/'E1_results.csv')
    summary=[]; per_class=[]
    for scenario, alpha, sigma in SCENARIOS:
        print('\n===',scenario,'===',flush=True)
        with tempfile.TemporaryDirectory(prefix='F1A_eval_',dir=ROOT/'datasets') as temp:
            stage=Path(temp); imdir=stage/'images/val'; ldir=stage/'labels/val'
            imdir.mkdir(parents=True); ldir.mkdir(parents=True)
            for k,p in enumerate(images,1):
                dest=imdir/p.name
                if alpha is None:
                    shutil.copy2(p,dest)
                else:
                    img=cv2.imread(str(p),cv2.IMREAD_COLOR)
                    assert img is not None,p
                    assert cv2.imwrite(str(dest),transform(img,alpha,sigma),[cv2.IMWRITE_JPEG_QUALITY,95]),dest
                shutil.copy2(labels[p.stem],ldir/(p.stem+'.txt'))
                if k%500==0: print('Prepared',k,'/',len(images),flush=True)
            cfg=dict(path=stage.as_posix(),train='images/val',val='images/val',nc=18,names=names)
            yp=stage/'eval.yaml'; yp.write_text(yaml.safe_dump(cfg,sort_keys=False),encoding='utf-8')
            gc.collect(); torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
            model=YOLO(str(WEIGHT)); t=time.perf_counter()
            m=model.val(data=str(yp),project=str(OUT/'plots'),name=scenario,exist_ok=False,**PARAMS)
            torch.cuda.synchronize(); elapsed=time.perf_counter()-t
            ids={int(c):i for i,c in enumerate(m.box.ap_class_index)}
            assert set(ids).issubset(support),ids
            # If no AP result is returned for a supported class, stop rather than silently invent metrics.
            assert set(ids)==set(support), 'Incomplete class metric coverage; inspect validator output.'
            row=dict(scenario=scenario,images=len(images),instances=sum(support.values()),classes=len(support),
                precision=float(m.box.mp),recall=float(m.box.mr),map50=float(m.box.map50),map50_95=float(m.box.map),
                preprocess_ms=float(m.speed['preprocess']),inference_ms=float(m.speed['inference']),postprocess_ms=float(m.speed['postprocess']),
                evaluation_seconds=elapsed,peak_allocated_mib=torch.cuda.max_memory_allocated()/2**20,
                peak_reserved_mib=torch.cuda.max_memory_reserved()/2**20)
            for c in names:
                p,r,ap,ap95=map(float,m.box.class_result(ids[c])) if c in ids else (None,)*4
                per_class.append(dict(scenario=scenario,class_id=c,name=names[c],instances=support[c],precision=p,recall=r,ap50=ap,ap50_95=ap95))
            summary.append(row); print(json.dumps(row,indent=2),flush=True)
            write_csv(OUT/'scenario_metrics.csv',summary)
            write_csv(OUT/'per_class_metrics.csv',per_class)
            del m,model; gc.collect(); torch.cuda.empty_cache()
    baseline=summary[1]
    for row in summary:
        row['map50_change_pp_vs_jpeg_control']=100*(row['map50']-baseline['map50'])
        row['map50_95_change_pp_vs_jpeg_control']=100*(row['map50_95']-baseline['map50_95'])
    write_csv(OUT/'scenario_metrics.csv',summary)
    assert sha(WEIGHT)==weight_hash
    save_json(OUT/'evaluation_report.json',dict(completed=True,checkpoint_sha256=weight_hash,training=False,holdout_used=True,scenario_count=len(summary),results=summary))
    print('DONE:',OUT,flush=True)

if __name__=='__main__':
    main()
