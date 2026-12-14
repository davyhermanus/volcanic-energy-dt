"""Adapters for frozen local research checkpoints. No downloads or retraining."""
import hashlib, io, os, sys, time, gc, base64, subprocess, math, shutil
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont

def annotate(im, boxes, tracking=False):
 im=im.copy(); d=ImageDraw.Draw(im); w,h=im.size; k=max(2,round(min(w,h)/180)); size=max(12,round(min(w,h)/36))
 try: font=ImageFont.truetype("DejaVuSans-Bold.ttf",size)
 except OSError: font=ImageFont.load_default(size=size)
 for i,b in enumerate(boxes,1):
  x1,y1,x2,y2=b["xyxy"]; x1=max(0,min(w-1,x1)); y1=max(0,min(h-1,y1)); x2=max(x1,min(w-1,x2)); y2=max(y1,min(h-1,y2)); label=("ID "+str(b["track_id"]) if b.get("track_id") is not None else "?") if tracking else str(i)
  d.rectangle((x1,y1,x2,y2),outline="#14202a",width=k+3);d.rectangle((x1,y1,x2,y2),outline="#ffdf38",width=k)
  bb=d.textbbox((0,0),label,font=font); tw=bb[2]+8; th=bb[3]+8; tx=min(x1,max(0,w-tw));ty=max(0,y1-th);d.rectangle((tx,ty,tx+tw,ty+th),fill="#ffdf38");d.text((tx+4,ty+2),label,font=font,fill="#101820")
 return im


CHECKPOINTS={
 'detection':('runs/F1A/E1_YOLOv8n_320_Full/weights/best.pt','65e9ffc255ee9a42219d787df7bbbbea09d180467ab2af71d2276cb58caef77d'),
 'segmentation':('models/VIGIA-PlumeNet/VIGIAPlumeNet_Dinov2_s14reg_6classes.pth','5627618a440a80a86f73525a53cb90a7f61e5c2e06a0c8926ae9600f79f561a1'),
 'solar':('results/F1B_05_06_training/P1_day_grouped_E2_rgb/best.pt','4984ccbf10b5309f03b0477e6ef5dfbe8a2afd5433f4ed8e51e17bcd2fd49079')}
NAMES=['background','eruption column','land','ash emissions','non-ash emissions','lava']
COLORS=[[31,119,180],[255,127,14],[44,160,44],[148,103,138],[162,161,78],[23,190,207]]
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def checkpoint(root,mode):
 rel,h=CHECKPOINTS['detection' if mode=='tracking' else mode];p=root/rel
 if sha(p)!=h:raise RuntimeError('Frozen checkpoint SHA-256 mismatch: '+rel)
 return p,h

def jpeg(im):
 im=im.copy();im.thumbnail((1280,1280));b=io.BytesIO();im.convert('RGB').save(b,'JPEG',quality=85);return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
def read_image(path):
 with Image.open(path) as im:
  if im.width*im.height>25_000_000:raise ValueError('Image exceeds 25 megapixels')
  return ImageOps.exif_transpose(im).convert('RGB')
def infer(root,mode,path,mime):
 import torch
 import numpy as np
 p,h=checkpoint(root,mode);dev=os.environ.get('ENERGY_DEVICE','cpu');start=time.perf_counter()
 if dev not in ('cpu','cuda:0'):raise ValueError('ENERGY_DEVICE must be cpu or cuda:0')
 if dev=='cuda:0' and not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
 result={'model_sha256':h,'device':dev,'mode':mode,'interpretation':'Unreviewed model output; not physical verification or flight authorization.'}
 try:
  if mode in ('detection','tracking'):
   os.environ.setdefault("YOLO_AUTOINSTALL", "false")
   if mode=="tracking":
    import lap  # ByteTrack dependency; install explicitly if absent.
   from ultralytics import YOLO
   # Only the hash-pinned, trusted locally trained checkpoint is loaded.
   model=YOLO(str(p)); kwargs=dict(imgsz=320,conf=.25,iou=.7,device=dev,verbose=False,max_det=300)
   def boxes(r):
    return [dict(class_id=int(b.cls.item()),label=r.names[int(b.cls.item())],confidence=float(b.conf.item()),xyxy=[float(x) for x in b.xyxy[0].tolist()],track_id=int(b.id.item()) if b.id is not None else None) for b in r.boxes]
   if mode=='detection':
    im=read_image(path);r=model.predict(im,**kwargs)[0];result.update(model='InsPLAD E1 YOLOv8n',boxes=boxes(r),image_size=list(im.size),preview=jpeg(annotate(im,boxes(r))),original_preview=jpeg(im),annotation_style="numbered",operating_confidence=.25)
   else:
    import cv2
    # Use a fresh tracker for each clip; do not persist identities across inspections.
    cap=cv2.VideoCapture(str(path));frames=[];last=None;best_preview=None;best_count=-1;fps=cap.get(cv2.CAP_PROP_FPS); writer=None; video_path=path.with_name(path.stem+"_tracked.mp4"); tmp_video=path.with_name(path.stem+"_tracked.tmp.mp4"); video_error=None; codec=None
    try:
     if not cap.isOpened():raise ValueError('Video cannot be decoded')
     for i in range(120):
      ok,frame=cap.read()
      if not ok:break
      if frame.shape[0]*frame.shape[1]>25_000_000:raise ValueError('Frame too large')
      r=model.track(frame,persist=True,tracker='bytetrack.yaml',**kwargs)[0];frames.append({'frame':i,'image_size':[frame.shape[1],frame.shape[0]],'boxes':boxes(r)});last=annotate(Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)),frames[-1]["boxes"],True)
      n_tracks=sum(b['track_id'] is not None for b in frames[-1]['boxes'])
      if n_tracks>best_count:best_count=n_tracks;best_preview=jpeg(last)
      if writer is None:
       w,h0=last.size; scale=min(1,1280/max(w,h0)); vw=max(2,int(w*scale)//2*2);vh=max(2,int(h0*scale)//2*2);writer=cv2.VideoWriter(str(tmp_video),cv2.VideoWriter_fourcc(*"mp4v"),fps if math.isfinite(fps) and fps>0 else 20,(vw,vh))
      if writer.isOpened():writer.write(cv2.cvtColor(np.asarray(last.resize((vw,vh))),cv2.COLOR_RGB2BGR))
     if not frames:raise ValueError('No decodable frames')
     more=cap.grab()
    finally:
     cap.release()
     if writer is not None:writer.release()
    if tmp_video.is_file() and tmp_video.stat().st_size>1024:
     os.replace(tmp_video,video_path)
     codec='mp4v'
     ffmpeg=shutil.which('ffmpeg')
     if not ffmpeg:
      try:
       import imageio_ffmpeg
       ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
      except (ImportError,RuntimeError):pass
     if ffmpeg:
      converted=video_path.with_name(video_path.stem+'_h264.tmp.mp4')
      try:
       subprocess.run([ffmpeg,'-nostdin','-y','-i',str(video_path),'-an','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(converted)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=120)
       os.replace(converted,video_path);codec='h264'
      except (OSError,subprocess.SubprocessError):pass
      finally:converted.unlink(missing_ok=True)
    else:video_error="Annotated video encoder unavailable; frame preview and tracking records retained."
    best_frame=max(frames,key=lambda f:len([b for b in f['boxes'] if b['track_id'] is not None]))
    result.update(tracking_ids=sorted({b['track_id'] for f in frames for b in f['boxes'] if b['track_id'] is not None}),frames_with_tracks=sum(any(b['track_id'] is not None for b in f['boxes']) for f in frames),best_frame_index=best_frame['frame'],representative_preview=best_preview)
    result.update(model='InsPLAD E1 + ByteTrack' ,frames=frames,frames_processed=len(frames),truncated=bool(more),source_fps=float(fps) if math.isfinite(fps) and fps>0 else None,preview=jpeg(last),operating_confidence=.25,tracking_scope='Session-local IDs; first 120 consecutive frames; not validated tracking accuracy',annotated_video=video_path.name if video_error is None else None,video_error=video_error,video_codec=codec)
   del model
  elif mode=='segmentation':
   from torch import nn
   import torch.nn.functional as F
   source=root/'models/VIGIA-PlumeNet/dinov2_source'
   commit=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
   if commit!='7764ea0f912e53c92e82eb78a2a1631e92725fc8' or subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True).strip():raise RuntimeError('DINOv2 source differs from frozen clean revision')
   sys.path.insert(0,str(source));from dinov2.hub.backbones import dinov2_vits14_reg
   model=nn.Module();model.backbone=dinov2_vits14_reg(pretrained=False);model.l1=nn.Linear(384,512);model.out=nn.Conv2d(512,6,3,padding=1)
   state=torch.load(p,map_location='cpu',weights_only=True);assert len(state)==180 and all(k.startswith('module.') and torch.is_tensor(v) for k,v in state.items());model.load_state_dict({k.removeprefix('module.'):v for k,v in state.items()},strict=True);del state;model.to(dev).eval()
   im=read_image(path);x=torch.from_numpy(np.array(im.resize((518,518),Image.Resampling.BILINEAR))).permute(2,0,1).unsqueeze(0).float()/255
   x=((x-torch.tensor([.485,.456,.406])[None,:,None,None])/torch.tensor([.229,.224,.225])[None,:,None,None]).to(dev)
   with torch.inference_mode():
    tok=model.backbone.forward_features(x)['x_norm_patchtokens'];assert tok.shape==(1,1369,384)
    h1=F.relu(model.l1(tok).transpose(1,2).reshape(1,512,37,37));logits=model.out(F.interpolate(h1,size=(74,74),mode='bilinear',align_corners=False));assert torch.isfinite(logits).all();pred=logits.argmax(1)[0].cpu().numpy().astype(np.uint8)
   mask=np.asarray(Image.fromarray(pred).resize(im.size,Image.Resampling.NEAREST));fractions=np.bincount(mask.ravel(),minlength=6)/mask.size;colored=Image.fromarray(np.array(COLORS,dtype=np.uint8)[mask]);result.update(model='Reconstructed VIGIA C4_imagenet',class_fractions=[{'class':n,'fraction':float(f),'rgb':c} for n,f,c in zip(NAMES,fractions,COLORS)],image_size=list(im.size),preview=jpeg(Image.blend(im,colored,.48)),original_preview=jpeg(im),mask_preview=jpeg(colored),limitation='Visual class fractions, not ash concentration; original forward equivalence unverified');del model
  elif mode=='solar':
   from torch import nn
   from torchvision import models,transforms
   model=nn.Module();model.backbone=models.resnet18(weights=None);model.backbone.fc=nn.Identity();model.head=nn.Linear(512,1)
   # This locally generated checkpoint has verified SHA; legacy metadata needs full load.
   saved=torch.load(p,map_location='cpu',weights_only=False);assert saved['protocol']=='P1_day_grouped' and saved['model']=='E2_rgb';model.load_state_dict(saved['state_dict'],strict=True);del saved;model.to(dev).eval();im=read_image(path)
   x=transforms.Compose([transforms.Resize((224,224)),transforms.ToTensor(),transforms.Normalize([.485,.456,.406],[.229,.224,.225])])(im).unsqueeze(0).to(dev)
   with torch.inference_mode():v=float(model.head(model.backbone(x)).item())
   if not math.isfinite(v):raise RuntimeError('Nonfinite solar prediction')
   result.update(model='DeepSolarEye P1 E2 RGB',estimated_loss_raw=v,unit='original label scale',preview=jpeg(im),limitation='Not measured electrical power loss; uncalibrated field estimate; no clipping');del model
  else:raise ValueError('Unsupported mode')
  result['processing_ms']=round((time.perf_counter()-start)*1000,2);return result
 finally:
  gc.collect()
  if torch.cuda.is_available():torch.cuda.empty_cache()
