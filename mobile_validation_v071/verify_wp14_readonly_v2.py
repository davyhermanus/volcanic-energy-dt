"""WP14 audit v2. Read-only SQLite, files and Git. No model calls or runtime writes."""
from pathlib import Path
import sqlite3, json, hashlib, subprocess, sys
from collections import Counter
from contextlib import closing
LIVE=Path(r'D:\VolcanicEnergy-DT')
REPO=Path(r'D:\VolcanicEnergy-GitHub')
BASE='v0.7.0'
EXPECTED_IDS={'1ef1a776-3b8a-48fc-a2a3-16c78172bb4e':'tracking','a61e1b77-ed22-4824-9b31-aa50d0c53efd':'solar','ff4f7b61-f1c6-457e-82cf-43b542f7a5e4':'segmentation','5b3a25b8-67a1-4c0a-8249-0fc63ee8e6d9':'detection'}
EVIDENCE_BASE='ad49b02b3a721dd3020be3745e166ffc315f92d786bb268f732de0deff367f7a'
TWIN_BASE='f8a6f9d869e9b21df10cf06fa667ee6b291440c174b937dad80fa260f27bd976'
BASE_MODES={'detection':14,'segmentation':4,'solar':5,'tracking':3}
EXPECTED_MODES={'detection':15,'segmentation':5,'solar':6,'tracking':4}

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def row_digest(rows):
    h=hashlib.sha256()
    for row in rows:
        h.update(json.dumps(list(row),ensure_ascii=False,separators=(',',':')).encode()); h.update(b'\n')
    return h.hexdigest()

def git(*args):
    return subprocess.check_output(['git','--no-pager',*args],cwd=REPO)

def main():
    manifest=json.loads(git('show',BASE+':phase3_v070/manifest.json'))
    software={k:v for k,v in manifest['files'].items() if k.startswith('software/')}
    mismatches=[k for k,v in software.items() if not (LIVE/k).is_file() or digest(LIVE/k)!=v]
    pwa='software/mobile_web/manifest.json'
    pwa_match=(LIVE/pwa).is_file() and (LIVE/pwa).read_bytes()==git('show',BASE+':phase3_v070/'+pwa)
    twin=LIVE/'results/F4_01_digital_twin/digital_twin.sqlite'
    report=json.loads((twin.parent/'F4_01_report.json').read_text(encoding='utf-8'))
    twin_hash=digest(twin)
    db=LIVE/'software_runtime/field_evidence.sqlite'
    with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True,timeout=10)) as c:
        c.row_factory=sqlite3.Row
        c.execute('PRAGMA query_only=ON'); c.execute('BEGIN')
        cols={r['name'] for r in c.execute('PRAGMA table_info(evidence)')}
        if not {'id','digest','status','metadata'}<=cols: raise RuntimeError('Unexpected evidence schema: '+', '.join(sorted(cols)))
        quick=[r[0] for r in c.execute('PRAGMA quick_check')]
        # Identical mode extraction and row serialization to tagged f6c_prepare.py.
        ev=list(c.execute("SELECT id,digest,status,json_extract(metadata,'$.mode') AS mode FROM evidence ORDER BY id"))
        raw=list(c.execute('SELECT * FROM evidence ORDER BY id'))
        old_raw=[r for r in raw if r['id'] not in EXPECTED_IDS]
        old_ev=[r for r in ev if r['id'] not in EXPECTED_IDS]
        old_hash=row_digest(old_raw); all_hash=row_digest(raw)
        events=list(c.execute('SELECT r.evidence_id,r.asset_id,r.decision,r.scope,r.evidence_digest,r.twin_digest,e.digest AS current_digest FROM f6c_review_events r LEFT JOIN evidence e ON e.id=r.evidence_id ORDER BY r.rowid'))
        triggers=sorted(r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='f6c_review_events'"))
        ids={r['id']:r for r in ev}; latest={r['evidence_id']:r for r in events}
        selected={k:{'present':k in ids,'mode':ids[k]['mode'] if k in ids else None,'status':ids[k]['status'] if k in ids else None} for k in EXPECTED_IDS}
        counts=dict(Counter(r['mode'] for r in ev)); statuses=dict(Counter(r['status'] for r in ev))
        old_counts=dict(Counter(r['mode'] for r in old_ev)); old_statuses=dict(Counter(r['status'] for r in old_ev))
        decision_sequence=[r['decision'] for r in events]; active=[r for r in latest.values() if r['decision']=='accepted']
        digest_mismatch=sum(r['current_digest'] is None or r['evidence_digest']!=r['current_digest'] for r in events)
        recorded_twin_mismatch=sum(r['twin_digest']!=twin_hash for r in events)
        track=latest.get('1ef1a776-3b8a-48fc-a2a3-16c78172bb4e')
        checks={
          'runtime_quick_check_ok':quick==['ok'],
          'live_software_matches_release_manifest':bool(software) and not mismatches,
          'pwa_matches_tag':pwa_match,
          'evidence_total_30':len(ev)==30,
          'mode_counts_expected':counts==EXPECTED_MODES,
          'all_completed':statuses=={'completed':30},
          'four_smartphone_ids_match':all(selected[k]['present'] and selected[k]['mode']==v and selected[k]['status']=='completed' for k,v in EXPECTED_IDS.items()),
          'original_26_rows_unchanged':len(old_raw)==26 and old_hash==EVIDENCE_BASE,
          'original_26_modes_statuses_hash_count':old_counts==BASE_MODES and old_statuses=={'completed':26} and len({r['digest'] for r in old_ev})==16,
          'replay_file_matches_baseline_and_report':twin_hash==TWIN_BASE and report['status']=='passed' and report['outputs']['digital_twin.sqlite']==twin_hash,
          'six_events':len(events)==6,
          'three_reviewed_records':len(latest)==3,
          'one_active_association':len(active)==1,
          'expected_decision_sequence':decision_sequence==['accepted','revoked','rejected','accepted','revoked','accepted'],
          'latest_tracking_accepted_on_expected_asset':track is not None and track['decision']=='accepted' and track['asset_id']=='SYN-ASSET-SYN-0001',
          'scope_synthetic_only':all(r['scope']=='synthetic_demo' for r in events),
          'ledger_evidence_digests_match':digest_mismatch==0,
          'recorded_twin_digests_match_actual_replay':recorded_twin_mismatch==0,
          'append_only_trigger_names_present':triggers==['f6c_review_no_delete','f6c_review_no_update']}
        result={'audit':'WP14 read-only verification v2','status':'PASS' if all(checks.values()) else 'CHECK REQUIRED','checks':checks,'live_software_files_checked':len(software),'software_mismatch_paths':mismatches,'evidence_total':len(ev),'distinct_evidence_digests':len({r['digest'] for r in ev}),'modes':counts,'statuses':statuses,'selected_evidence':selected,'original_evidence_rows':len(old_raw),'original_evidence_rows_sha256':old_hash,'expected_original_rows_sha256':EVIDENCE_BASE,'all_evidence_rows_sha256':all_hash,'actual_twin_sha256':twin_hash,'expected_twin_sha256':TWIN_BASE,'review_events':len(events),'reviewed_evidence_records':len(latest),'active_associations':len(active),'active_asset_ids':[r['asset_id'] for r in active],'decision_sequence':decision_sequence,'ledger_evidence_digest_mismatches':digest_mismatch,'recorded_twin_digest_mismatches':recorded_twin_mismatch,'triggers':triggers,'limitations':'Ledger digests are compared to recorded evidence digests, not rehashed input media. Original 26 database rows and actual replay file are hashed; trigger names are checked, enforcement not retested. Inspection report values, image rights and full secret audit remain separate. Tracking-to-solar link is synthetic only. No writes to runtime or model runs.'}
    print(json.dumps(result,indent=2))
    return 0 if all(checks.values()) else 1
if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,KeyError,RuntimeError,sqlite3.Error,subprocess.CalledProcessError) as exc:
        print(json.dumps({'status':'STOP','error':str(exc)},indent=2));sys.exit(1)
