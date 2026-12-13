"""Read-only archive aggregates; never retrieve media blobs or private metadata."""
import sqlite3
from pathlib import Path
from contextlib import closing

def archive_snapshot(path):
 with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as c:
  c.execute('BEGIN')
  total,unique,refs=c.execute("SELECT COUNT(*),COUNT(DISTINCT digest),COUNT(CASE WHEN length(trim(coalesce(json_extract(metadata,'$.asset_ref'),'')))>0 THEN 1 END) FROM evidence").fetchone()
  counts=dict(c.execute("SELECT coalesce(json_extract(metadata,'$.mode'),'unknown'),COUNT(*) FROM evidence GROUP BY 1"))
  status=dict(c.execute('SELECT status,COUNT(*) FROM evidence GROUP BY status'))
  n,distinct,lo,hi,mean=c.execute("""SELECT COUNT(*),COUNT(DISTINCT digest),MIN(json_extract(result,'$.estimated_loss_raw')),MAX(json_extract(result,'$.estimated_loss_raw')),AVG(json_extract(result,'$.estimated_loss_raw')) FROM evidence WHERE json_extract(metadata,'$.mode')='solar' AND status='completed' AND json_type(result,'$.estimated_loss_raw') IN ('real','integer')""").fetchone()
  recent=[{'evidence_id':i,'mode':m,'inference_status':s,'association_verified':False} for i,m,s in c.execute("SELECT id,json_extract(metadata,'$.mode'),status FROM evidence ORDER BY received_at DESC,id DESC LIMIT 8")]
 return {'recent_records':recent,'full_summary':{'total_records':total,'unique_input_hashes':unique,'counts_by_mode':counts,'status_counts':status,'asset_reference_present':refs,'verified_associations':0,'solar':{'records_with_estimates':n,'unique_input_hashes':distinct,'min':lo,'max':hi,'mean_record_weighted':mean}},'limitation':'No verified asset association; archive metadata alone cannot establish damage or ash causation.'}
