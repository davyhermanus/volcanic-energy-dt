"""Streamlit review workspace. Tokens are session inputs; writes use loaded event version."""
import json, hashlib
from urllib.parse import urlparse
import streamlit as st
import pandas as pd

def render_review(api,base,hist):
    st.header('Human review | synthetic evidence association')
    st.warning('Demonstration only. An accepted association is not physical verification, a risk update, or flight authorization.')
    u=urlparse(base)
    if u.scheme!='https' and not (u.scheme=='http' and u.hostname in ('127.0.0.1','localhost','::1')):
        st.error('Review credentials require a trusted HTTPS API or a local loopback API.');return
    if not u.hostname or u.username or u.password or u.query or u.fragment:
        st.error('Invalid API URL.');return
    try:
        overlay=api('/api/v1/review-context/overlay');assets=api('/api/v1/review-context/assets')['assets']
    except Exception as e:
        st.error(str(e));return
    if not overlay['available']:
        st.error('Review ledger unavailable. Run F6C.02 migration first.');return
    a,b,c=st.columns(3);a.metric('Audit events',overlay['event_count']);b.metric('Active synthetic links',overlay['active_association_count']);c.metric('Assets with links',overlay['active_asset_count'])
    if overlay['latest']:st.dataframe(pd.DataFrame(overlay['latest']),hide_index=True,width='stretch')
    st.caption('Current review time: '+overlay['as_of_utc']+' | Independent of simulation clock.')
    byid={r['evidence_id']:r for r in hist if r['inference_status']=='completed'}
    if not byid:st.info('No completed evidence in the recent server archive.');return
    eid=st.selectbox('Completed evidence',list(byid),format_func=lambda i: i+' · '+str(byid[i]['metadata'].get('mode','unknown')),key='f6c_eid')
    secret=st.text_input('Reviewer token (session only)',type='password',key='f6c_secret')
    h={'X-Review-Token':secret}
    path='/api/v1/reviews/'+eid
    def load():
        if not secret:raise ValueError('Enter reviewer token first.')
        status=api(path,headers=h)
        detail=api('/api/v1/inspections/'+eid)
        st.session_state.f6c_loaded={'eid':eid,'history':status,'detail':detail,'token_digest':hashlib.sha256(secret.encode()).hexdigest()}
    if st.button('Load / refresh evidence and review history',key='f6c_load'):
        st.session_state.pop('f6c_loaded',None)
        try:load()
        except Exception as e:st.error(str(e))
    loaded=st.session_state.get('f6c_loaded')
    if not loaded or loaded['eid']!=eid or loaded['token_digest']!=hashlib.sha256(secret.encode()).hexdigest():
        st.session_state.pop('f6c_loaded',None)
        st.info('Load the selected evidence and latest review before making a decision.');return
    status=loaded['history'];detail=loaded['detail'];last=status['latest_event'];active=status['synthetic_association_accepted']
    st.write('Evidence mode:',detail['metadata'].get('mode'),'| SHA-256:',detail['sha256'])
    st.write('Latest decision:',last['decision'] if last else 'unreviewed','| Active synthetic association:',active)
    v=detail.get('result') or {}
    for k in ('original_preview','preview','mask_preview','representative_preview'):
        if isinstance(v.get(k),str) and v[k].startswith(('data:image/jpeg;base64,','data:image/png;base64,')):
            import base64
            try:st.image(base64.b64decode(v[k].split(',',1)[1],validate=True),caption=k.replace('_',' ').title())
            except Exception:st.caption('Preview unavailable')
            break
    with st.expander('Inference result (without embedded images)'):
        st.json({k:x for k,x in v.items() if k not in ('preview','original_preview','mask_preview','representative_preview','frames')})
    with st.expander('Append-only review history',expanded=True):
        if status['events']:st.dataframe(pd.DataFrame(status['events']),hide_index=True,width='stretch')
        else:st.info('No review events yet.')
        st.download_button('Download review history',json.dumps(status,indent=2),eid+'-review.json',key='f6c_history_dl')
    choices={a['asset_id']:a for a in assets}
    if active:
        aid=last['asset_id'];st.write('Association to revoke:',aid)
        if aid not in choices:st.error('Current asset is no longer in the canonical inventory.');return
    elif not choices:st.error('No canonical assets available.');return
    else:
        aid=st.selectbox('Canonical Digital Twin asset',list(choices),index=None,format_func=lambda i: f"{choices[i]['scenario_id']} · {choices[i]['asset_type']} · {i}",key='f6c_asset_'+eid+'_'+str(last['event_id'] if last else 'new'))
    formkey='f6c_decision_'+eid+'_'+str(last['event_id'] if last else 'new')
    with st.form(formkey,clear_on_submit=False):
        decision=st.selectbox('Decision',['revoked'] if active else ['accepted','rejected'])
        reviewer=st.text_input('Reviewer name (self-reported)',max_chars=120)
        reason=st.text_area('Reason for synthetic demonstration decision',max_chars=2000)
        confirm=st.checkbox('I confirm this is a synthetic demonstration, not a physical verification.')
        submitted=st.form_submit_button('Record review decision',type='primary')
    if submitted:
        if not secret or not aid or not reviewer.strip() or not reason.strip() or not confirm:
            st.error('Reviewer token, canonical asset, name, reason and scope confirmation are required.');return
        try:
            api(path,'POST',headers=h,json={'asset_id':aid,'decision':decision,'reviewer':reviewer.strip(),'reason':reason.strip(),'scope':'synthetic_demo','expected_event_id':last['event_id'] if last else None})
        except Exception as e:
            st.session_state.pop('f6c_loaded',None);st.error(str(e)+' — load history before trying again.');return
        st.session_state.pop('f6c_loaded',None)
        st.session_state.f6c_notice='Review recorded. Refresh on other clients to see the current state.'
        st.rerun()
