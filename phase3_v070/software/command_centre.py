import os,uuid,json,hashlib,base64,time
import requests,streamlit as st,pandas as pd
st.set_page_config(page_title='ENERGY SA | Command Centre',layout='wide',page_icon='⚡')
st.markdown("""<style>
.stApp{background:#eef3f6;color:#102f43} .block-container,[data-testid="stMainBlockContainer"]{max-width:none!important;width:100%!important;padding:3.5rem 2rem 2rem!important}
[data-testid="stSidebar"]{background:#102f43!important;min-width:245px} [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,[data-testid="stSidebar"] label{color:#f0f7fa!important;font-weight:700!important}
[data-testid="stSidebar"] button{width:100%;justify-content:flex-start;background:#1d4154;color:#fff;border:1px solid #426174;min-height:44px;border-radius:8px} [data-testid="stSidebar"] button[kind="primary"]{background:#08776f!important;border-color:#70dfc0!important} [data-testid="stSidebar"] button p{color:white!important}
h1,h2,h3{font-weight:800!important;color:#102f43!important;line-height:1.2!important}h1{font-size:2.3rem!important}h2{font-size:1.55rem!important}h3{font-size:1.25rem!important}
[data-testid="stMarkdownContainer"] p,[data-testid="stWidgetLabel"] p{font-size:1rem;font-weight:600;color:#17384c} [data-testid="stCaptionContainer"] p{font-size:.95rem!important;color:#40596a!important}
[data-testid="stMetric"]{background:#fff;border:1px solid #c4d4dd;border-radius:12px;padding:18px;min-height:110px} [data-testid="stMetricValue"],[data-testid="stMetricValue"] *{font-size:2.4rem!important;font-weight:850!important;color:#102f43!important} [data-testid="stMetricLabel"] p{font-size:1rem!important;font-weight:750!important}
.stButton button{font-weight:750!important;min-height:44px;border-radius:9px}.stButton button[kind="primary"]{background:#075c56;color:white}input,textarea{font-size:16px!important}
.sa-banner{background:#102f43;border-left:7px solid #26b6a6;border-radius:12px;padding:20px 24px;color:white;margin-bottom:12px}.sa-banner strong{font-size:clamp(24px,2vw,36px);font-weight:850;display:block;letter-spacing:.02em}.sa-banner small{font-size:14px;color:#c9e2e8;font-weight:650}.sa-kpi{background:#fff;border:1px solid #ccdbe2;border-top:5px solid var(--accent);border-radius:10px;padding:14px 16px;min-height:104px}.sa-kpi label{font-size:15px;font-weight:750;color:#40596a;display:block}.sa-kpi strong{font-size:clamp(32px,3vw,46px);line-height:1.2;color:#102f43;display:block;font-weight:850}.sa-kpi small{font-size:13px;color:#40596a}
@media(max-width:800px){.block-container,[data-testid="stMainBlockContainer"]{padding:3rem 1rem 1rem!important}.sa-banner{padding:14px}.sa-kpi{min-height:85px}}

[data-testid="stSidebar"] [data-testid="stAlert"] p{color:#103c35!important} [data-testid="stSidebar"] [data-testid="stAlert"] svg{color:#08776f!important}
.stButton button[kind="primary"] *,[data-testid="stBaseButton-primary"] *{color:#fff!important} [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#d5e7ed!important}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-left:12px;padding-right:12px} [data-testid="stSidebar"] button{white-space:normal;text-align:left}
.sa-summary{background:#fff;border-left:5px solid #08776f;padding:16px;border-radius:8px;font-size:16px;line-height:1.55;color:#102f43;font-weight:600}.sa-status{background:#d9f5e9;color:#145340;font-weight:800;padding:14px;border-radius:8px;margin-bottom:10px}
</style>""",unsafe_allow_html=True)
st.markdown('<div class="sa-banner"><strong>ENERGY SA | COMMAND CENTRE</strong><small>CRITICAL ENERGY INTELLIGENCE &nbsp; • &nbsp; RESEARCH PROTOTYPE &nbsp; • &nbsp; DESKTOP UI v0.7.0-rc1</small></div>',unsafe_allow_html=True)
base=os.environ.get('ENERGY_API','http://127.0.0.1:8000');token=os.environ.get('ENERGY_TOKEN','');headers={'Authorization':'Bearer '+token} if token else {}
def api(path,method='GET',**kw):
 timeout=float(os.environ.get('ENERGY_LLM_TIMEOUT','300'))+30 if path=='/api/v1/copilot' else 125
 r=requests.request(method,base+path,headers={**headers,**kw.pop('headers',{})},timeout=timeout,**kw)
 if not r.ok:
  try:detail=r.json().get('detail',r.text)
  except ValueError:detail=r.text
  raise RuntimeError(f'HTTP {r.status_code}: {detail}')
 return r.json()
try:
 health=api('/health');st.sidebar.markdown('<div class="sa-status">● Shared backend connected</div>',unsafe_allow_html=True)
 with st.sidebar.expander('Server details'): st.json(health)
except Exception as e:st.error(f'Backend unavailable: {e}');st.stop()
pages=['Command Overview','Digital Twin','Visual Intelligence','Risk Intelligence','Multi-UAV Operations','Performance Analytics','Local LLM Copilot','Evidence & Reports','Human Review']
icons=['▦','◇','◎','⚑','✈','▥','✦','▤','✓']
if 'workspace' not in st.session_state:st.session_state.workspace=pages[0]
st.sidebar.markdown('**WORKSPACES**')
for name,icon in zip(pages,icons):
 if st.sidebar.button(icon+'  '+name,key='nav_'+name,type='primary' if st.session_state.workspace==name else 'secondary',width="stretch"):
  st.session_state.workspace=name;st.rerun()
page=st.session_state.workspace
t=st.sidebar.slider('Simulation clock (minutes)',0,240,60)
try:
 d=api('/api/v1/twin?sim_min='+str(t));df=pd.DataFrame(d['assets']);hist=api('/api/v1/inspections')
except Exception as e:st.error(str(e));st.stop()
st.warning('SIMULATION REPLAY · 8 UAV · Risk policy. Review overlay is current and synthetic only. No flight authorization.')
if st.session_state.get('f6c_notice'):st.success(st.session_state.pop('f6c_notice'))
review_overlay=d.get('review_overlay',{})
def metric_cards(items):
 import html
 for col,(label,value,accent,detail) in zip(st.columns(len(items)),items):
  col.markdown(f'<div class="sa-kpi" style="--accent:{accent}"><label>{html.escape(str(label))}</label><strong>{html.escape(str(value))}</strong><small>{html.escape(str(detail))}</small></div>',unsafe_allow_html=True)
def kpis():
 metric_cards([(label,d['counts'].get(key,0),color,detail) for key,label,color,detail in [('deferred','Deferred','#d97706','Restricted candidates'),('pending','Pending','#64748b','Awaiting inspection'),('in_progress','In progress','#2563eb','Simulated missions'),('simulated_completed','Completed','#08776f','Simulation only')]])
STATE_COLORS={'deferred':'#d97706','pending':'#64748b','in_progress':'#2563eb','simulated_completed':'#08776f'}
POLICY_COLORS={'FIFO':'#64748b','Alert':'#2563eb','Risk':'#08776f'}
BASES={1:(2.5,2.5),2:(2.5,7.5),3:(7.5,2.5),4:(7.5,7.5)}
def map_view(data, routes=True):
 import altair as alt
 palette=alt.Scale(domain=list(STATE_COLORS),range=list(STATE_COLORS.values()))
 x=alt.X('x_km:Q',scale=alt.Scale(domain=[0,10],nice=False),title='East (km)');y=alt.Y('y_km:Q',scale=alt.Scale(domain=[0,10],nice=False),title='North (km)')
 points=alt.Chart(data).mark_point(filled=True,opacity=.92,stroke='white',strokeWidth=.8).encode(x=x,y=y,color=alt.Color('state:N',scale=palette,title='Inspection state'),shape=alt.Shape('asset_type:N',scale=alt.Scale(domain=['solar','substation','distribution_line'],range=['square','diamond','circle']),title='Asset type'),size=alt.Size('risk:Q',scale=alt.Scale(domain=[0,1],range=[45,240]),legend=None),tooltip=['asset_id','asset_type','risk','state','base_id','defer_reason'])
 bases=pd.DataFrame([{'x_km':xy[0],'y_km':xy[1],'base':'B'+str(i)} for i,xy in BASES.items()]);b=alt.Chart(bases).mark_point(shape='triangle-up',filled=True,size=300,color='#102f43',stroke='white',strokeWidth=1).encode(x=x,y=y,tooltip=['base']);labels=alt.Chart(bases).mark_text(dy=-17,fontSize=14,fontWeight='bold',color='#102f43').encode(x=x,y=y,text='base:N')
 layers=[]
 active=data[data.state=='in_progress'].copy()
 if routes and not active.empty:
  active['bx']=active.base_id.map(lambda i:BASES[int(i)][0]);active['by']=active.base_id.map(lambda i:BASES[int(i)][1]);layers.append(alt.Chart(active).mark_rule(strokeDash=[5,3],color='#2563eb',opacity=.75,strokeWidth=2).encode(x=x,y=y,x2='bx:Q',y2='by:Q',tooltip=['asset_id','uav_id','start_min','completion_min']))
 reviewed=data[data['synthetic_review_count']>0] if 'synthetic_review_count' in data else data.iloc[0:0]
 if not reviewed.empty:layers.append(alt.Chart(reviewed).mark_point(filled=False,stroke='#b529bf',strokeWidth=3,size=470).encode(x=x,y=y,tooltip=['asset_id','synthetic_review_count']))
 chart=alt.layer(*layers,points,b,labels).properties(height=540).interactive().configure_axis(labelFontSize=13,titleFontSize=15,gridColor='#dce6ec').configure_legend(labelFontSize=12,titleFontSize=13).configure_view(stroke='#b9cbd5')
 st.altair_chart(chart,width="stretch");st.caption('Synthetic 10 × 10 km coordinates. Symbol size represents priority. Triangles: four modeled bases. Dashed lines: straight-line base-to-target links for active simulated missions, not live UAV positions or trajectories. Purple outline: current human-reviewed synthetic association, not physical verification.')
def top(data):return data.sort_values(['risk','asset_id'],ascending=[False,True])
def history_table():
 if not hist:st.info('No uploaded evidence yet.');return
 st.dataframe(pd.DataFrame([{'Evidence':r['evidence_id'],'Task':r['metadata'].get('mode'),'Status':r['inference_status'],'Received':r['received_at'],'Physical association':'Unverified'} for r in hist]),hide_index=True,width="stretch")
if page=='Command Overview':
 st.header('Operational overview')
 st.caption(f"Current synthetic review overlay: {review_overlay.get('active_association_count','unavailable')} active associations; mission counts unchanged.")
 st.button('Refresh current overlay',key='overview_review_refresh')
 metric_cards([('Candidate assets',len(df),'#102f43','Synthetic inventory'),('Feasible missions',int(df.feasible.sum()),'#08776f','Simulated feasibility'),('UAV fleet',8,'#2563eb','Reference configuration'),('Uploaded evidence',len(hist),'#08776f','Separate inspection archive')])
 kpis()
 st.markdown(f'<div class="sa-summary">Minute {t}: {d["counts"].get("simulated_completed",0)} of {int(df.feasible.sum())} feasible missions completed in simulation. {d["counts"].get("deferred",0)} candidates deferred. Uploaded evidence remains separate.</div>',unsafe_allow_html=True)
 left,right=st.columns([3,2],gap='large')
 with left:
  st.subheader('Digital Twin | Spatial view');map_view(df)
 with right:
  st.subheader('Next verification priorities')
  queue=top(df[(df.feasible==1)&(df.state=='pending')])
  if queue.empty:st.info('No pending feasible candidates at this simulation time.')
  else:st.dataframe(queue[['asset_id','asset_type','risk','start_min']].head(8).rename(columns={'asset_id':'Asset ID','asset_type':'Type','risk':'Priority','start_min':'Start (min)'}),hide_index=True,width="stretch",height=320)
  st.caption('Equal priority scores are ties. This is not a flight authorization.')
  st.subheader('Why candidates are deferred')
  metric_cards([('Weather',int((df.defer_reason=='weather').sum()),'#d97706','Simulated restrictions'),('Endurance',int((df.defer_reason=='endurance').sum()),'#64748b','Simulated constraint')])
 st.subheader('Latest uploaded inspections')
 if not hist:st.info('No uploaded evidence yet.')
 else:
  names={'detection':'Power-line inspection','tracking':'Track line components','segmentation':'Volcanic scene mapping','solar':'Solar power-loss estimate'}
  for col,record in zip(st.columns(min(3,len(hist))),hist[:3]):
   with col:
    with st.container(border=True):
     st.markdown('**'+names.get(record['metadata'].get('mode'),'Inspection')+'**')
     st.caption(record['inference_status'].upper()+' • Physical association unverified')
     try:
      detail=api('/api/v1/inspections/'+record['evidence_id']);res=detail.get('result') or {};img=res.get('representative_preview') or res.get('preview') or res.get('original_preview')
      if img:st.image(base64.b64decode(img.split(',',1)[1]),width="stretch")
     except Exception:st.caption('Preview unavailable; open archive for details.')
     st.caption(record['received_at'])
     if st.button('Open evidence archive',key='archive_'+record['evidence_id'],width="stretch"):st.session_state.workspace='Evidence & Reports';st.session_state.selected_evidence=record['evidence_id'];st.rerun()
  with st.expander('All recent inspection records'):history_table()
elif page=='Digital Twin':
 st.header('Spatial intelligence');st.caption(f"Current synthetic review overlay: {review_overlay.get('active_association_count','unavailable')} active associations; independent of simulation clock.");st.button('Refresh current overlay',key='twin_review_refresh');kpis();a,b,c=st.columns(3);types=a.multiselect('Asset types',sorted(df.asset_type.unique()),default=sorted(df.asset_type.unique()));states=b.multiselect('Inspection states',sorted(df.state.unique()),default=sorted(df.state.unique()));threshold=c.slider('Minimum priority score',0.,1.,0.,.01);sel=df[df.asset_type.isin(types)&df.state.isin(states)&(df.risk>=threshold)];routes=st.checkbox('Show active simulated base-to-target links',True);map_view(sel,routes)
 if not sel.empty:
  aid=st.selectbox('Select asset for details',sel.asset_id);row=sel[sel.asset_id==aid].iloc[0];metric_cards([('Priority',f'{row.risk:.3f}','#08776f','Ordinal score'),('State',row.state.replace('_',' '),'#2563eb','Simulation'),('Base',row.base_id,'#64748b','Assigned base')]);st.write('Asset type:',row.asset_type,'| Coordinates:',row.x_km,row.y_km);st.write('Deferral reason:',row.defer_reason);st.write('Current accepted synthetic links:',int(row.get('synthetic_review_count',0)))
  with st.expander('Evidence provenance'):st.json(api('/api/v1/provenance',params={'asset_id':aid}))
 with st.expander('Filtered asset inventory'):st.dataframe(sel,hide_index=True,width="stretch")
 st.download_button('Export filtered assets',sel.to_csv(index=False),'assets.csv')
elif page=='Risk Intelligence':
 import altair as alt
 st.header('Verification priority');st.info('Ordinal synthetic priority, not a failure probability. Equal scores are ties.');p=pd.DataFrame(api('/api/v1/priorities')['rows']);merged=df.merge(p,on='asset_id');a,b=st.columns(2);only=a.checkbox('Feasible candidates only',True);queue=b.checkbox('Pending candidates only',True);view=merged[merged.feasible==1] if only else merged;view=view[view.state=='pending'] if queue else view;view=top(view)
 metric_cards([('Matching candidates',len(view),'#08776f','Current filters'),('Maximum score',f'{view.risk.max():.3f}' if len(view) else '—','#2563eb','Synthetic ordinal priority')]);a,b=st.columns(2)
 with a:
  st.subheader('Priority distribution');st.altair_chart(alt.Chart(view).mark_bar(color='#08776f').encode(x=alt.X('risk:Q',bin=alt.Bin(maxbins=12),title='Priority score'),y=alt.Y('count():Q',title='Candidates')).properties(height=280),width="stretch")
 with b:
  st.subheader('Priority by asset type');st.altair_chart(alt.Chart(view).mark_bar(color='#2563eb').encode(x=alt.X('mean(risk):Q',title='Mean priority'),y=alt.Y('asset_type:N',title='Asset type'),tooltip=['asset_type','mean(risk):Q','count():Q']).properties(height=280),width="stretch")
 st.caption('Score = alert strength × [0.5 + 0.5 × criticality] in the reference scenario. No calibrated failure probability.');st.subheader('Ranked candidates');st.dataframe(view[['asset_id','asset_type','risk','synthetic_criticality','synthetic_alert_strength','state','defer_reason']],hide_index=True,width="stretch");st.download_button('Export priority queue',view.to_csv(index=False),'priority.csv')
elif page=='Multi-UAV Operations':
 import altair as alt
 st.header('Simulated fleet schedule');m=df[df.feasible==1].copy();metric_cards([('Assigned missions',len(m),'#08776f','Simulation'),('Active now',d['counts']['in_progress'],'#2563eb',f'Minute {t}'),('Fleet',8,'#64748b','Reference configuration')]);ids=[f'{i}-{j}' for i in range(1,5) for j in (1,2)];st.subheader('Fleet status')
 for group in (ids[:4],ids[4:]):
  metric_cards([(f'UAV {uid}', 'Active' if (m[(m.uav_id==uid)&(m.state=='in_progress')].shape[0]) else 'Idle', '#2563eb' if (m[(m.uav_id==uid)&(m.state=='in_progress')].shape[0]) else '#64748b', f'Base {uid.split("-")[0]} · {len(m[m.uav_id==uid])} assigned') for uid in group])
 selected=st.selectbox('Filter fleet',['All UAV']+ids);v=m if selected=='All UAV' else m[m.uav_id==selected];palette=alt.Scale(domain=list(STATE_COLORS),range=list(STATE_COLORS.values()));bars=alt.Chart(v).mark_bar(size=22).encode(x=alt.X('start_min:Q',title='Simulation minutes'),x2='completion_min:Q',y=alt.Y('uav_id:N',title='UAV'),color=alt.Color('state:N',scale=palette),tooltip=['asset_id','uav_id','start_min','completion_min','risk']);clock=alt.Chart(pd.DataFrame({'clock':[t]})).mark_rule(color='#d97706',strokeWidth=3).encode(x='clock:Q');st.altair_chart((bars+clock).properties(height=340).interactive(),width="stretch");st.caption('Active/idle derived from scheduled mission intervals; not live telemetry or battery status.');st.dataframe(v[['asset_id','base_id','uav_id','risk','start_min','completion_min','state']],hide_index=True,width="stretch");st.download_button('Export schedule',v.to_csv(index=False),'fleet.csv')
elif page=='Performance Analytics':
 import altair as alt
 st.header('Monte Carlo scheduling comparison');s=pd.DataFrame(api('/api/v1/analytics')['rows']);names={'completed':'Completed missions','coverage_all':'All-candidate coverage','coverage_feasible':'Feasible-candidate coverage','high_alert_coverage':'High-alert coverage','makespan_min':'Makespan (min)','mean_latency_min':'Mean latency (min)','risk_weighted_coverage':'Risk-weighted coverage','risk_weighted_latency_min':'Risk-weighted latency (min)'};a,b,c=st.columns([1,1,2]);fleet=a.selectbox('Fleet',['4','8','16'],index=1);h=b.selectbox('Horizon (minutes)',['20','60','120'],index=1);metric=c.selectbox('Metric',list(names),index=6,format_func=names.get);v=s[(s.fleet.astype(str)==fleet)&(s.horizon_min.astype(str)==h)&(s.metric==metric)].copy();fields=['mean','mean_ci95_low','mean_ci95_high'];v[fields]=v[fields].astype(float);is_pct='coverage' in metric;plot=v.copy();plot[fields]*=100 if is_pct else 1;unit='%' if is_pct else ' min' if metric.endswith('_min') else '';order=['FIFO','Alert','Risk'];st.subheader(names[metric]);metric_cards([(r.policy,f'{r.mean:.2f}{unit}',POLICY_COLORS[r.policy],f'95% CI {r.mean_ci95_low:.2f}–{r.mean_ci95_high:.2f}{unit}') for r in plot.set_index('policy').loc[order].reset_index().itertuples()]);basechart=alt.Chart(plot).encode(x=alt.X('policy:N',sort=order,title=None,axis=alt.Axis(labelAngle=0,labelFontSize=15)));bars=basechart.mark_bar(size=70).encode(y=alt.Y('mean:Q',title=names[metric]+(' (%)' if is_pct else '')),color=alt.Color('policy:N',scale=alt.Scale(domain=order,range=[POLICY_COLORS[x] for x in order]),legend=None),tooltip=['policy']+fields);ci=basechart.mark_rule(color='#102f43',strokeWidth=3).encode(y='mean_ci95_low:Q',y2='mean_ci95_high:Q');st.altair_chart((bars+ci).properties(height=340),width="stretch")
 f=float(plot.loc[plot.policy=='FIFO','mean'].iloc[0]);r=float(plot.loc[plot.policy=='Risk','mean'].iloc[0]);st.info(f'Risk minus FIFO: {r-f:+.2f}'+(' percentage points' if is_pct else unit)+'. Lower is better for latency/makespan; higher is better for coverage/completions.');st.dataframe(plot[['policy','n']+fields],hide_index=True);st.caption('F3_04: 1,000 runs per configuration. Queue/tie randomization only; fixed scenarios. Conditional mean confidence intervals, not field uncertainty. Risk-weighted metrics are policy-aligned. Latency and makespan include all feasible missions, not only those within the horizon.');st.download_button('Export selected results (original units)',v.to_csv(index=False),'comparison.csv')
elif page=='Visual Intelligence':
 labels={'detection':'Inspect power-line components (photo)','tracking':'Follow power-line components (video)','segmentation':'Map volcanic materials (photo)','solar':'Estimate solar-panel power loss (photo)'};st.header('Visual intelligence');mode=st.radio('Choose inspection task',list(labels),format_func=labels.get,horizontal=True);st.info({'detection':'Find supported electrical components; not a fault certification.','tracking':'Track supported components in the first 120 video frames.','segmentation':'Map visible volcanic material classes; not ash concentration.','solar':'Estimate loss on the original training label scale, not measured power.'}[mode]);f=st.file_uploader('Choose media',type=['mp4','webm','mov'] if mode=='tracking' else ['jpg','jpeg','png','webp']);camera=st.camera_input('Capture photo') if mode!='tracking' and st.checkbox('Open camera (optional)',False) else None;f=camera or f;st.caption('Server media limit: 50 MB. Use short clips for tracking.');asset=st.text_input('Asset reference (unconfirmed)');notes=st.text_area('Field notes')
 if f and st.button('ANALYZE WITH AI',type='primary'):
  from datetime import datetime,timezone
  raw=f.getvalue();id=str(uuid.uuid4());meta=dict(id=id,created_at=datetime.now(timezone.utc).isoformat(),mode=mode,asset_ref=asset,notes=notes,location=None,sha256=hashlib.sha256(raw).hexdigest(),name=f.name,mime=f.type,size=len(raw))
  try:r=api('/api/v1/inspections','POST',headers={'Idempotency-Key':id},data={'metadata':json.dumps(meta)},files={'media':(f.name,raw,f.type)});st.session_state['inspection']=id;st.success('Evidence saved. Check inference result below.')
  except Exception as e:st.error(str(e))
 id=st.text_input('Evidence ID',value=st.session_state.get('inspection',''))
 if id and (st.button('CHECK RESULT') or st.session_state.get('inspection')==id):
  try:
   r=api('/api/v1/inspections/'+id)
   with st.spinner('Analyzing inspection…'):
    deadline=time.monotonic()+180
    while r.get('inference_status') in ('queued','processing') and time.monotonic()<deadline:
     time.sleep(2);r=api('/api/v1/inspections/'+id)
   result=dict(r.get('result') or {});preview=result.pop('preview',None);original=result.pop('original_preview',None);mask=result.pop('mask_preview',None)
   if original:st.image(base64.b64decode(original.split(',',1)[1]),caption='Original photo')
   if mask:st.image(base64.b64decode(mask.split(',',1)[1]),caption='Segmentation mask')
   if preview:st.image(base64.b64decode(preview.split(',',1)[1]),caption='Actual model output — human review required')
   if result.get('representative_preview'):st.image(base64.b64decode(result.pop('representative_preview').split(',',1)[1]),caption='Frame with most tracked components')
   st.write('Inspection status:',r.get('inference_status','unknown'))
   if r.get('error'): st.error(r['error'])
   if r.get('inference_status')=='completed':
    if result.get('mode')=='detection': st.write('Detected components:',len(result.get('boxes',[])));st.dataframe(pd.DataFrame([{'Candidate':i,'Component':b['label'],'Confidence (%)':round(100*b['confidence'],1)} for i,b in enumerate(result.get('boxes',[]),1)]),hide_index=True);st.caption('Confidence is not calibrated; no fault diagnosis.')
    elif result.get('mode')=='tracking': st.write('Frames processed:',result.get('frames_processed'));st.write('Tracking IDs are local to the clip.')
    if result.get('mode')=='tracking' and result.get('annotated_video'):
     video=requests.get(base+'/api/v1/inspections/'+id+'/video',headers=headers,timeout=125);video.raise_for_status();st.video(video.content);st.download_button('Download tracked MP4',video.content,file_name='tracked.mp4',mime='video/mp4')
    if result.get('mode')=='segmentation': st.dataframe(pd.DataFrame([{'Visual class':c['class'],'Image pixels (%)':round(100*c['fraction'],2)} for c in result.get('class_fractions',[])]),hide_index=True)
    elif result.get('mode')=='solar': st.write('Estimated loss (original label scale):',result.get('estimated_loss_raw'))
    if result.get('limitation'): st.info(result['limitation'])
    st.warning('Human review required; not physical verification or flight authorization.')
   if result.get('processing_ms') is not None:st.write('Processing time (s):',round(result['processing_ms']/1000,2))
   st.download_button('Download inspection report (JSON)',json.dumps(r,indent=2),file_name=id+'.json',mime='application/json')
   with st.expander('Technical details'): st.json({**r,'result':result})
  except Exception as e:st.error(str(e))
elif page=='Evidence & Reports':
 st.header('Shared inspection archive');st.info('Uploads may be synthetic. Physical associations are unconfirmed; synthetic review is separate; no automatic risk updates.');a,b=st.columns(2);task=a.selectbox('Inspection type',['All','detection','tracking','segmentation','solar']);search=b.text_input('Find evidence ID');hist=[r for r in hist if (task=='All' or r['metadata'].get('mode')==task) and search.lower() in r['evidence_id'].lower()];history_table();st.button('Refresh archive')
 if hist:
  ids=[r['evidence_id'] for r in hist];selected=st.session_state.pop('selected_evidence',None);eid=st.selectbox('Review uploaded inspection',ids,index=ids.index(selected) if selected in ids else 0);r=api('/api/v1/inspections/'+eid);v=r.get('result') or {};st.write('Status:',r['inference_status']);st.write('Task:',r['metadata'].get('mode'))
  if r.get('error'):st.error(r['error'])
  images=[(k,v[k]) for k in ('original_preview','preview','mask_preview') if v.get(k)]
  if images:
   for c,(k,img) in zip(st.columns(len(images)),images):c.image(base64.b64decode(img.split(',',1)[1]),caption=k.replace('_',' ').title())
  if v.get('annotated_video'):
   response=requests.get(base+'/api/v1/inspections/'+eid+'/video',headers=headers,timeout=125);response.raise_for_status();st.video(response.content);st.download_button('Download video',response.content,eid+'.mp4')
  st.download_button('Download complete inspection report',json.dumps(r,indent=2),eid+'.json');st.json({k:x for k,x in v.items() if k not in ('preview','original_preview','mask_preview','representative_preview','frames')})
elif page=='Human Review':
 from desktop_review import render_review
 render_review(api,base,hist)
else:
 st.header('Energy Intelligence Copilot');st.caption('Local Llama 3.1 8B · Research evidence · Human review required')
 prompts=['Which assets should be inspected next?','Why are candidates deferred?','Compare FIFO, Alert and Risk for 8 UAVs and 60 minutes.','Summarize recent visual inspections.','Explain the limitations of this simulation.','Summarize the current synthetic associations and review ledger.'];choice=st.selectbox('Suggested questions',['Custom question']+prompts);q=st.text_area('Ask Copilot',value=choice if choice!='Custom question' else 'Summarize simulated mission feasibility and limitations.',key='question_'+choice)
 intent=st.selectbox('Evidence mode',['auto','summary','priority','weather','analytics','inspection','limitations','review'],format_func=lambda x:{'auto':'Auto (semantic query planning)','summary':'Situational awareness','priority':'Pending verification priorities','weather':'Weather and deferrals','analytics':'Scheduling comparison','inspection':'Uploaded evidence','limitations':'Simulation limitations','review':'Current human review ledger'}[x])
 if 'copilot_history' not in st.session_state:st.session_state.copilot_history=[]
 if st.button('ASK COPILOT',type='primary'):
  try:
   with st.spinner('Planning query and reading research evidence…'):r=api('/api/v1/copilot','POST',json={'question':q,'sim_min':t,'intent':intent})
   st.session_state.copilot_history.append((q,t,r))
  except Exception as e:st.error(str(e))
 if st.button('Clear session conversation'):st.session_state.copilot_history=[]
 for i,(question,clock,r) in enumerate(st.session_state.copilot_history):
  with st.chat_message('user'):st.write(question);st.caption(f'Simulation minute {clock}')
  with st.chat_message('assistant'):
   facts=r.get('computed')
   st.markdown('**Grounded answer**');st.markdown(r['answer'])
   if facts:
    st.markdown('**Deterministic backend evidence**')
    st.caption('Source: '+facts['source']+' · Simulation / research evidence only')
    for table in facts['tables']:
     st.markdown('**'+table['title']+'**')
     if table['rows']:st.dataframe(pd.DataFrame(table['rows']),hide_index=True,width='stretch')
     else:st.info('No matching records.')
    for note in facts['notes']:st.write(note)
   st.caption('Human review required; no flight authorization. '+str(r.get('explanation_origin','legacy model output')))
   st.download_button('Download Copilot report',json.dumps(r,indent=2),f'copilot-{i+1}.json',key=f'copilot_dl_{i}')
   if facts:
    with st.expander('Raw LLM selection (research diagnostic only)'):st.text(r.get('raw_model_answer',''))
   for warning in r.get('warnings',[]):st.warning(warning)
   with st.expander('Inference diagnostics'):st.json({k:r.get(k) for k in ('copilot_version','question','intent','resolved_intent','operations','sim_min','request_id','elapsed_ms','finish_reason','context_chars','usage','warnings','route_origin','semantic_attempted','llm_selection_accepted','route_ms','fallback_reason')})
   with st.expander('Backend evidence (not sent to semantic classifier)'):st.json(r['evidence'])
