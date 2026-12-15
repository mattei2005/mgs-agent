#!/usr/bin/env python3
"""Foreground coordinator for one existing flat intake request; no new scheduler."""
from pathlib import Path
import fcntl, os, sys
import intake_task as t
RID='7bf51b31913572cdc7f6245e3ee92adc'

def active_batch(reg, state):
    active=[x for x in state['claims'].values() if x['status']!='complete' or (x['batch'].get('flat_request_id')==RID and x['batch']['batch_id'] not in reg.get('completed_batches',{}))]
    if not active:return None
    assert len(active)==1 and active[0]['batch'].get('flat_request_id')==RID,'OTHER_ACTIVE_BATCH'
    return active[0]

def next_batch(reg, result, entry):
    status=result['status']
    if status=='idle':
        assert reg['status']=='complete','IDLE_BEFORE_REQUEST_COMPLETE'
        return None
    if status=='uploading':return 'uploading'
    assert status in ('pending','resume','archive_ready'),'MONITOR_BLOCKED:'+status
    m=t.load(Path(result['manifest'])); assert t.flat.validate_batch_identity(m) and m['flat_request_id']==RID and m['batch_id']==result['batch_id'],'FOREIGN_MANIFEST'
    return m['batch_id'],status=='archive_ready' or result.get('mechanical_only',False) or bool(entry and entry['status'] in ('treated_waiting_archive','complete'))

def run():
    with (t.O/'coordinator.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        t.lane(); plan=t.load(t.O/'registration-dry-run.json'); assert plan['request_id']==RID and plan['sources']==16
        seen=t.load(t.O/'frozen-discovery.json')['sources']
        if not (t.O/'request.json').exists():
            r=t.flat.register(t.OP,'Kelly','common',[x['id'] for x in seen],t.HUMAN,t.CH,t.THREAD,True)
            assert r['request_id']==RID and r['sources']==16 and r['status']=='registered'
            t.save(t.O/'request.json',r)
        reg=t.binding(); assert reg['request_id']==RID
        if not (t.O/'plan.json').exists():t.plan()
        p=t.load(t.O/'plan.json'); assert p['request_id']==RID and p['thread_id']==t.THREAD and len(p['items'])==16
        for _ in range(12):
            t.lane();reg=t.binding();state=t.load(t.ai.STATE);entry=active_batch(reg,state)
            if entry:
                batch_id=entry['batch']['batch_id']; mechanical=entry['status'] in ('treated_waiting_archive','complete')
            else:
                t.save(t.O/'coordinator-state.json',{'pid':os.getpid(),'request_id':RID,'phase':'monitor','at':t.b.now_iso()})
                result=t.canonical('monitor'); nxt=next_batch(reg,result,entry)
                if nxt=='uploading':continue
                if nxt is None:
                    print('CANONICAL_COMPLETE_AFTER_MAINTENANCE',RID,flush=True);return
                batch_id,mechanical=nxt
            t.save(t.O/'coordinator-state.json',{'pid':os.getpid(),'request_id':RID,'batch_id':batch_id,'phase':'complete' if mechanical else 'treat_then_complete','at':t.b.now_iso()})
            stability=t.load(t.O/f'stability-{batch_id}.json',{})
            if not mechanical and not (entry and entry['status']=='claimed' and stability.get('consecutive',0)>=3):t.treatment(batch_id)
            claim=t.load(t.ai.STATE)['claims'][batch_id];assert claim['batch']['flat_request_id']==RID
            assert claim['status'] in ('complete','treated_waiting_archive') or t.load(t.O/f'stability-{batch_id}.json',{}).get('consecutive',0)>=3
            result=t.canonical('complete',batch_id)
            if result.get('status')!='complete':
                print('CANONICAL_CHECKPOINT',batch_id,result.get('status'),result.get('reason'),flush=True);return
        raise RuntimeError('BOUNDED_CONTINUATION_EXHAUSTED')

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--selftest':
        assert active_batch({}, {'claims':{}}) is None
        assert next_batch({'status':'complete'},{'status':'idle'},None) is None
        assert next_batch({}, {'status':'uploading'},None)=='uploading'
        try:active_batch({}, {'claims':{'x':{'status':'claimed','batch':{'flat_request_id':'wrong'}}}})
        except AssertionError:pass
        else:raise RuntimeError('foreign claim accepted')
        print('scope and monitor negatives passed')
    else:run()
