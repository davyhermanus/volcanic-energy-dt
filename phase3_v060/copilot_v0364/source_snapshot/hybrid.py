"""Deterministic presentation and bounded generative interpretation."""
from collections import Counter
import re

# LLM chooses explanatory statements, never supplies operational numbers or free-form claims.
OPTIONS={
 'summary': {'readiness':'The snapshot describes infrastructure verification readiness, not measured electricity output.', 'weather':'Weather is the dominant modeled deferral reason.', 'progress':'Completed, active and pending missions describe simulation progress, not field verification.'},
 'priority': {'ranking':'Eligible pending assets are ranked by backend ordinal risk, not failure probability.', 'factors':'Alert strength multiplies the criticality adjustment; higher criticality alone does not guarantee higher priority.', 'ties':'Equal risk scores are ties; asset ID is only a display tie-break.'},
 'weather': {'endurance':'Endurance concerns modeled available flight duration, not the simulation observation clock.', 'weather':'Weather deferrals reflect modeled environmental restrictions, not actual flight clearance.'},
 'analytics': {'allocation':'Compare priority coverage and throughput separately; higher coverage of important assets need not imply more completed missions.', 'latency':'Latency includes all feasible missions, not only those completed within the horizon.', 'limits':'Fixed scenarios and queue/tie randomization yield conditional estimates, not field uncertainty. Risk-weighted metrics are aligned with the scheduling objective.'},
 'inspection': {'association':'Uploaded media and AI estimates do not establish verified association with a specific asset.', 'causation':'Archive metadata alone cannot establish physical damage or volcanic ash causation.'},
 'limitations': {'simulation':'No real UAV inspection missions during an actual volcanic eruption are established by this evidence. Fleet status and mission completions are simulated; there is no live telemetry, battery percentage or GPS position to confirm actual flights. A real-world success rate cannot be established.', 'authorization':'The research system cannot authorize flights; human review and applicable operational procedures are required.'}}
OPTIONS['unavailable']={'abstain':'Actual electrical power loss or output in MW cannot be determined from the available evidence. Verified real-time electricity generation or loss measurements are not supplied by this research system.', 'scope':'Simulation mission counts and image-based relative loss estimates do not establish measured citywide electrical power loss or its volcanic cause.'}
OPTIONS['unknown']={'abstain':'The requested information cannot be determined or the question is ambiguous within the available research scope. Please specify simulated mission status, risk ranking, weather deferrals, scheduling comparison, visual inspection archive, or simulation limitations.'}
SOURCE={'unknown':'LIMITATIONS','unavailable':'F4_01','summary':'F4_01','priority':'F3_01_F4_01_PENDING','weather':'F4_01','analytics':'F3_04','inspection':'UPLOAD_ARCHIVE','limitations':'F4_01'}

def computed(e,mode):
 s=e['F4_01']; n=s['candidate_assets']; f=s['feasible_missions']; c=s['counts']; d=s['defer_reasons']; total=c['deferred']
 out={'source':SOURCE[mode], 'tables':[], 'notes':[]}
 def table(title,rows):out['tables'].append({'title':title,'rows':rows})
 def pct(x,y):return round(100*x/y,3) if y else None
 if mode=='unknown':out['notes'].append('No numerical answer justified for an unresolved or out-of-scope question.')
 if mode=='unavailable':
  out['notes'].append('Requested actual electrical measurement is unavailable in the supplied evidence. No numerical estimate is justified.')
 if mode=='summary':
  table('Simulation snapshot',[{'Indicator':k,'Value':v} for k,v in [('Observation minute',s['sim_min']),('Candidate assets',n),('Feasible missions',f),*c.items(),('Weather deferrals',d.get('weather',0)),('Endurance deferrals',d.get('endurance',0)),('Feasible share (%)',pct(f,n)),('Completed share of feasible (%)',pct(c['simulated_completed'],f))]])
 if mode=='priority':
  p=e[SOURCE[mode]]; rows=[]
  for a in p['rows']:
   A=a.get('synthetic_alert_strength'); C=a.get('synthetic_criticality'); risk=float(a['risk']); check=None if A is None or C is None else float(A)*(.5+.5*float(C))
   rows.append({'Asset':a['asset_id'],'Type':a['asset_type'],'Alert':A,'Criticality':C,'Risk (backend)':risk,'Formula check':None if check is None else abs(check-risk)<1e-6,'State':a['state']})
  table('Pending feasible priorities',rows);out['notes'].append(f"{p['eligible_count']} eligible pending candidates; displaying {len(rows)}. Risk = alert × (0.5 + 0.5 × criticality). Equal scores are ties.")
  if any(r['Formula check'] is False for r in rows):out['notes'].append('WARNING: formula check mismatch; review source data.')
 if mode=='weather':table('Deferral causes',[{'Cause':k,'Count':v,'Share of deferred (%)':pct(v,total)} for k,v in d.items()]);out['notes'].append(f'Total deferred: {total}. Observation minute: {s["sim_min"]}; not an endurance limit.')
 if mode=='analytics':
  rows=e['F3_04']['rows']; metrics=['completed','high_alert_coverage','risk_weighted_coverage','risk_weighted_latency_min']; policies=['FIFO','Alert','Risk']; groups=sorted({(r['fleet'],r['horizon_min']) for r in rows})
  for fleet,horizon in groups:
   group=[r for r in rows if (r['fleet'],r['horizon_min'])==(fleet,horizon)]; lookup={(r['metric'],r['policy']):r['mean'] for r in group}; matrix=[]
   for m in metrics:
    vals={p:lookup.get((m,p)) for p in policies}; base=vals['FIFO']; risk=vals['Risk']; matrix.append({'Metric':m,'Unit':'%' if 'coverage' in m else 'min' if 'latency' in m else 'missions',**vals,'Risk minus FIFO':round(risk-base,3) if risk is not None and base is not None else None})
   table(f'{fleet} UAV / {horizon} min — means',matrix);table('Source confidence intervals (95%)',group)
  if not groups:out['notes'].append('No matching analytics rows; insufficient evidence.')
  out['notes'].append(e['F3_04']['limitations'])
 if mode=='inspection':
  records=e['UPLOAD_ARCHIVE']['recent_records']; counts=Counter(str(r['mode']) for r in records);table('Recent archive records by mode',[{'Mode':k,'Count':v} for k,v in sorted(counts.items())]);out['notes'].append(f'Recent records shown: {len(records)}; solar or segmentation: {counts["solar"]+counts["segmentation"]}. This is the recent subset, not the entire archive.')
 if mode=='limitations':
  table('Modeled fleet',[{'Indicator':k,'Value':s[k]} for k in ('modeled_fleet_size','simulated_active_uavs','simulated_idle_uavs')])
  table('Simulation snapshot',[{'Indicator':k,'Value':v} for k,v in [('Observation minute',s['sim_min']),('Synthetic candidate assets',n),('Feasible simulated missions',f),*c.items()]])
  out['notes'].append('No real UAV missions during an actual eruption are established by this evidence. All mission counts above are simulation-only. No actual flight authorization; no live UAV telemetry.')
 return out

def options(e,mode):
 opts=dict(OPTIONS[mode]);d=e['F4_01']['defer_reasons']
 if mode=='summary' and not (d.get('weather',0)>0 and d.get('weather',0)>max((v for k,v in d.items() if k!='weather'),default=0)):opts.pop('weather',None)
 return opts

def interpret(raw,finish,opts,source):
 # Strict allowlist. Preserve raw response separately for research; never publish it as trusted explanation.
 keys=[x.strip() for x in raw.strip().split(',')]; valid=finish=='stop' and bool(keys) and len(keys)==len(set(keys)) and all(k in opts for k in keys)
 # Required explanations are deterministic; LLM may order them, not omit them.
 valid=valid and set(keys)==set(opts)
 order=keys if valid else list(opts)
 text='\n\n'.join(opts[k]+f' [{source}]' for k in order)
 return text,valid
