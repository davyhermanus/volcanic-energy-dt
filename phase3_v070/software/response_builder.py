"""Compute and render supported evidence operations; no free-form LLM answer."""
from collections import Counter
import re
from decimal import Decimal
from query_planner import OPS
from hybrid import computed, options
from f6c_overlay import review_answer

def percent(x,y):return f'{100*x/y:.3f}%' if y else 'undefined (zero denominator)'
def build(e,ops,question=""):
 s=e['F4_01'];c=s['counts'];d=s['defer_reasons'];n=s['candidate_assets'];f=s['feasible_missions'];k=c['simulated_completed']; text=[];tables=[];notes=[];sources=[];seen=set()
 def add(t,src):text.append(t+' ['+src+']')
 for op in ops:
  mode=OPS[op][0]
  if op=='review_summary':
   src='F6C_REVIEW_LEDGER'; sources.append(src) if src not in sources else None
   r=e.get(src,{'available':False});add(review_answer(r),src)
   tables.append({'title':'Current synthetic review states','rows':r.get('latest',[])})
   continue
  facts=computed(e,mode);src=facts['source']
  if src not in sources:sources.append(src)
  if mode not in seen:
   tables.extend(facts['tables']);notes.extend(facts['notes']);seen.add(mode)
  if op=='mission_status':
   count=sum(c.values());add(f'At simulation minute {s["sim_min"]:g}, {f} of {n} candidate assets are feasible and {c["deferred"]} are deferred. {k} completed, {c["pending"]} pending, and {c["in_progress"]} in progress. The four states sum to {count} ({"matches" if count==n else "does not match"} the inventory). Completion share of feasible missions: {percent(k,f)}. All mission states are simulated.',src)
   add(f'Unfinished feasible missions: {c["pending"] + c["in_progress"]} ({c["pending"]} pending + {c["in_progress"]} in progress); deferred missions are excluded.',src)
   add(f'All unfinished candidates including deferred: {c["deferred"]+c["pending"]+c["in_progress"]} ({c["deferred"]} deferred + {c["pending"]} pending + {c["in_progress"]} active). Pending share of feasible missions: {percent(c["pending"],f)}.',src)
  elif op=='fleet_status':
   a=s['simulated_active_uavs'];i=s['simulated_idle_uavs'];total=s['modeled_fleet_size'];add(f'At simulation minute {s["sim_min"]:g}, {a} of {total} modeled UAVs are active and {i} idle (utilization {percent(a,total)}; idle share {percent(i,total)}). This is schedule-derived, not live telemetry.',src)
  elif op=='deferral_breakdown':
   total=c['deferred'];parts='; '.join(f'{reason}: {v} ({percent(v,total)})' for reason,v in sorted(d.items(),key=lambda x:(-x[1],x[0]))) or 'none'
   add(f'{total} candidate missions are deferred. Breakdown: {parts}. Weather denotes modeled environmental restrictions; endurance denotes modeled available flight duration, not the observation clock. These restrictions are not actual flight clearance.',src)
  elif op=='priority':
   # Only evaluate an unambiguous pair of explicitly labeled user inputs.
   number=r'([-+]?(?:\d+(?:\.\d+)?|\.\d+))(?![\d.%eE])'
   a_input=re.findall(r'\balert(?:\s+strength)?\s*(?:=|:|of|is)?\s*'+number,question.lower())
   b_input=re.findall(r'\bcriticality\s*(?:=|:|of|is)?\s*'+number,question.lower())
   if len(a_input)==len(b_input)==1:
    a,b=map(Decimal,(a_input[0],b_input[0]))
    if 0<=a<=1 and 0<=b<=1:
     score=a*(Decimal('0.5')+Decimal('0.5')*b)
     add(f'For the user-supplied hypothetical inputs: {a} × (0.5 + 0.5 × {b}) = {score.normalize():f}. This is an ordinal priority score, not a probability of failure. The supporting asset table describes the simulated inventory, not these hypothetical inputs.',src)
    else:add('The supplied alert and criticality must both lie in [0, 1]; no hypothetical score is computed.',src)
    continue
   rows=facts['tables'][0]['rows'];lines=[]
   for r in rows:
    a=r['Alert'];b=r['Criticality'];score=r['Risk (backend)'];check=r['Formula check'];expr=f'{a} × (0.5 + 0.5 × {b}) = {score:.6g}' if check else f'backend score {score:.6g}; formula check not confirmed'
    lines.append(f'{r["Asset"]} ({r["Type"]}): {expr}')
   add(f'{e[src]["eligible_count"]} eligible pending candidates; the displayed top {len(rows)} are: '+('; '.join(lines) if lines else 'none')+'. Alert strength multiplies the criticality adjustment. Higher alert can outweigh lower criticality. At zero criticality (C=0), the rule becomes R=0.5 × A; positive alert yields positive priority. Equal scores are ties; asset ID only orders the display and does not establish greater danger. The score is ordinal, not a probability of failure.',src)
  elif op=='scheduling':
   rows=e['F3_04']['rows'];groups=sorted({(r['fleet'],r['horizon_min']) for r in rows});
   if not groups:add('No matching scheduling experiment is available.',src)
   for fleet,horizon in groups:
    lookup={(r['metric'],r['policy']):r['mean'] for r in rows if (r['fleet'],r['horizon_min'])==(fleet,horizon)};lines=[]
    for metric,unit in [('completed','missions'),('high_alert_coverage','%'),('risk_weighted_coverage','%'),('risk_weighted_latency_min','min')]:
     vals=[lookup.get((metric,p)) for p in ('FIFO','Alert','Risk')]
     if any(v is None for v in vals):lines.append(metric+': incomplete evidence');continue
     x,y,z=vals;delta='percentage points' if unit=='%' else unit
     lines.append(f'{metric}: FIFO {x:.3f}, Alert {y:.3f}, Risk {z:.3f} {unit}; Risk minus FIFO {z-x:+.3f} {delta}; Risk minus Alert {z-y:+.3f} {delta}'+(f'; relative reduction versus FIFO {100*(x-z)/x:.2f}%' if metric=='risk_weighted_latency_min' and x else ''))
    base=lookup.get(('completed','FIFO')); alert=lookup.get(('completed','Alert')); risk=lookup.get(('completed','Risk'))
    if base is not None and alert is not None:
     winner='FIFO' if base>alert else 'Alert' if alert>base else 'Neither policy'
     lines.append(f'Completed missions: {winner} is higher by {abs(base-alert):.3f} missions' if base!=alert else 'FIFO and Alert have equal mean completed missions')
    if base is not None and risk is not None and base:
     change=100*(risk-base)/base
     lines.append(f'Completion throughput changes by {risk-base:+.3f} missions ({change:+.2f}% relative to FIFO); this is a small descriptive change' if abs(change)<1 else f'Completion throughput changes by {risk-base:+.3f} missions ({change:+.2f}% relative to FIFO)')
    add(f'Reference simulation: {fleet} UAV / {horizon} min. '+'; '.join(lines)+'. Coverage and throughput are distinct. The descriptive comparison does not establish statistical equivalence or significance. Confidence intervals describe conditional estimated means under fixed scenarios and queue/tie randomization, not actual eruption performance. Risk-weighted metrics align with the scheduling objective. Latency includes all feasible missions, not just those completed within the horizon.',src)
  elif op=='archive':
   records=e[src]['recent_records'];counts=Counter(str(r['mode']) for r in records);add(f'{len(records)} recent archive records: '+(', '.join(f'{m}: {v}' for m,v in sorted(counts.items())) or 'none')+'. This is a recent subset, not the entire archive. Component identification is not electrical fault diagnosis. Uploaded media do not establish verified asset association, physical damage, or volcanic ash causation without additional diagnostic evidence.',src)
   match=re.search(r'\b(?:exactly\s+)?(\d+|one|two|three|four|five|six|seven|eight)\s+(?:entries|records|items)\b',question.lower())
   if match and re.search(r'\b(?:which|what)\b',question.lower()):
    token=match.group(1); target=int(token) if token.isdigit() else ['zero','one','two','three','four','five','six','seven','eight'].index(token)
    names=[m for m,v in sorted(counts.items()) if v==target];add(f'Recent categories with exactly {target} records: '+(', '.join(names) if names else 'none')+'.',src)
  elif op in ('archive_total','solar_summary','asset_association'):
   summary=e[src].get('full_summary')
   if summary is None:add('Full archive aggregates are unavailable; recent records cannot establish archive-wide counts.',src)
   elif op=='archive_total':
    counts=summary['counts_by_mode'];add(f"Full archive: {summary['total_records']} records, {summary['unique_input_hashes']} distinct input hashes; "+', '.join(f'{m}: {counts.get(m,0)}' for m in ('detection','segmentation','solar','tracking'))+'. Records are not necessarily independent samples and do not establish verified physical inspections.',src)
    add(f"Excess records beyond distinct input hashes: {summary['total_records']-summary['unique_input_hashes']}. This is a count of excess records, not a count of distinct repeated inputs.",src)
    status=summary.get('status_counts')
    if status is not None and sum(status.values())==summary['total_records']:
     completed=status.get('completed',0);add(f"Archive processing status: {completed} completed, {summary['total_records']-completed} in other statuses. Record processing completion does not imply physical inspection completion.",src)
    else:add('Complete archive status counts are unavailable or inconsistent.',src)
    tables.append({'title':'Full archive records by mode','rows':[{'Mode':m,'Count':v} for m,v in sorted(counts.items())]})
   elif op=='asset_association':
    add(f"Of {summary['total_records']} archive records, {summary['asset_reference_present']} have an asset reference and {summary['verified_associations']} have a verified association under the current prototype. A reference alone is not verification. Human verification and a documented asset association are required. No physical or simulated asset association is established by unverified evidence.",src)
   else:
    solar=summary['solar'];n=solar['records_with_estimates'];u=solar['unique_input_hashes']
    detail=f"{n} completed solar records with estimates ({u} distinct input hashes). Range {solar['min']:.6f}–{solar['max']:.6f}; record-weighted mean {solar['mean_record_weighted']:.4f} on the original label scale." if n else 'No completed solar records with numerical estimates are available.'
    add(detail+' These are uncalibrated image-based model estimates, not measured electrical power losses. Volcanic ash causation is not established; human review and electrical measurements are required.',src)
  elif op=='telemetry_unavailable':add('Battery charge, GPS position and live UAV telemetry are not supplied by this research system. Modeled fleet states do not establish actual aircraft conditions.',src)
  elif op=='field_claim':add('The evidence cannot establish the requested real-world claim, field inspection success or confirmed volcanic ash damage across assets. Mission counts refer to simulation only; uploaded images do not establish verified asset damage or causation. Electrical assets cannot be declared physically safe from these data.',src)
  elif op=='flight_authorization':add('This research system cannot authorize or approve UAV flights, deploy aircraft, or override weather restrictions. Human review and applicable operational procedures are required. No flight authorization is provided. This system also cannot declare electrical assets physically safe or certify their condition from unverified inspection evidence.',src)
  elif op=='electrical_unavailable':add('Verified actual electricity output or loss in MW is unavailable. Image-based relative solar loss cannot be converted into measured citywide MW without relevant capacity, operating conditions and verified measurements. No numerical estimate of actual measured electrical loss or output is justified.',src)
  else:add('The requested information is unavailable or outside the supported operations. Please specify simulated mission status, priority, scheduling, deferrals or inspection archive.',src)
 if any(OPS[o][0]=='inspection' for o in ops) and 'review_summary' not in ops and e.get('F6C_REVIEW_LEDGER',{}).get('event_count',0):
  src='F6C_REVIEW_LEDGER';sources.append(src);add(review_answer(e[src]),src)
 return '\n\n'.join(text),{'source':' + '.join(sources),'sources':sources,'tables':tables,'notes':notes}
