#!/usr/bin/env python3
"""Apply only this new, authenticated percentage request; no schedule or creation."""
import copy
import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zoneinfo import ZoneInfo

V = Path('/root/.hermes/profiles/ares/scripts/shein-budget-1583641811837260046.py')
spec = importlib.util.spec_from_file_location('budget_primitives', V)
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
p,u,m,need=b.p,b.u,b.m,b.require
ORDER='1583895344528359505'
OLD_OK='1583644496607060052'; OLD_DONE='1583646843609546753'
REQUEST='shein-budget-'+ORDER
ROOT=p.BASE/'data/ares/meta-ads/state/status-only'/REQUEST
PATH=ROOT/'budget.json'
REPORT_ID='1583876428364259420'
REPORT=p.BASE/'data/ares/meta-ads/reports/shein-on-demand-requests/1583875380010295510'/m.ACCOUNT
PRECEDENT=m.PATH
p.ROOT=ROOT
b.PATH=PATH
TEXT='Repita a acao.\nAumente em 30% o orcamento de todas as campanhas com o roi acima de 40%'


def auth(profile):
    items={}
    for mid, author, text in [(ORDER,m.ACTOR,TEXT),(OLD_OK,m.ACTOR,'roi estimado'),(OLD_DONE,b.BOT,None)]:
        msg=p.authority._get('/channels/'+m.THREAD+'/messages/'+mid)
        need((msg.get('id'),msg.get('channel_id'),msg.get('author',{}).get('id'),bool(msg.get('author',{}).get('bot')))==(mid,m.THREAD,author,author==b.BOT) and not msg.get('webhook_id') and not msg.get('edited_timestamp'),'message_identity_'+mid)
        need(msg['content'].strip()==text if text is not None else all(k in msg['content'] for k in ('+30%','ROI estimado acima de 40%','Yolokfx Conta 02')),'message_intent_'+mid)
        items[mid]={k:msg[k] for k in ('id','content','channel_id','timestamp','edited_timestamp')}
    need(items[OLD_OK]['timestamp']<items[OLD_DONE]['timestamp']<items[ORDER]['timestamp'],'message_order')
    recent=p.authority._get('/channels/'+m.THREAD+'/messages?limit=50')
    need(ORDER in {o['id'] for o in recent} and not any(int(o['id'])>int(ORDER) and not o.get('author',{}).get('bot') for o in recent),'newer_human_instruction_check')
    return items,p.authority.verify(m.SCOPE,profile,force=True)


def select(model, rendered, count):
    rows=model['rows']; by={str(row['number']):row for row in rows}
    need(len(rows)==len(by)==len({r['id'] for r in rows})==count,'report_coverage')
    shown={}; header=None
    for line in rendered.split('**Histórico ROI real',1)[0].splitlines():
        if ' | ' not in line:continue
        cols=[v.strip() for v in line.split('|')]
        if cols[0]=='R/E':header=cols;continue
        if not header or len(cols)!=len(header):continue
        number=re.match(r'^(\d+)(?:\s|$)',cols[header.index('Nº')]);
        if not number:continue
        n=number[1]; need(n not in shown,'duplicate_number')
        value=cols[header.index('ROI E.')];shown[n]=None if value=='n/d' else Decimal(value.rstrip('%').replace('.','').replace(',','.'))
    need(set(shown)==set(by),'render_coverage')
    chosen={n:r for n,r in by.items() if r.get('estimated_roi') is not None and Decimal(str(r['estimated_roi']))>40}
    need(set(chosen)=={n for n,v in shown.items() if v is not None and v>40},'threshold_disagreement')
    return dict(sorted(chosen.items(),key=lambda v:int(v[0])))


def report(order):
    rec,delivery,model,parts=[json.loads((REPORT/(v+'.json')).read_text()) for v in ('receipt','delivery','model','report.parts')]
    md=(REPORT/'report.md').read_bytes()
    when=datetime.fromisoformat(order['timestamp']).astimezone(ZoneInfo(m.ZONE))
    sb=datetime.fromisoformat(model['source_timestamps']['financial'])
    need(rec['status']=='validated' and rec['account_id']=='act_'+m.ACCOUNT and rec['thread_id']==b.REPORT_THREAD==delivery['thread_id'] and delivery['account_id']==m.ACCOUNT and delivery['status']=='COMPLETE_GET_VERIFIED' and model['date']==when.date().isoformat()==sb.date().isoformat() and sb<when and model['account']['currency']=='USD','report_binding')
    need(b.sha256(json.dumps(model,ensure_ascii=False,sort_keys=True).encode()).hexdigest()==rec['model_sha256'] and b.sha256(md).hexdigest()==rec['report_sha256'],'report_integrity')
    recent=p.authority._get('/channels/'+b.REPORT_THREAD+'/messages?limit=50&before='+ORDER)
    actual={x['id']:x for x in recent}
    published=delivery['parts']; ids=[x['id'] for x in published]
    need(ids[0]==REPORT_ID and len(set(ids))==len(parts)==rec['parts']==len(published) and rec['main_rows']==delivery['campaigns'],'report_receipt')
    need(all(x['verified'] and x['part']==i and x['id'] in actual and actual[x['id']]['author']['id']==b.BOT and actual[x['id']]['content']==parts[i] for i,x in enumerate(published)),'report_live_parts')
    need(not any(int(x['id'])>int(REPORT_ID) and x['author']['id']==b.BOT and x['content'].startswith('## SHEIN · Yolokfx-US-SHEIN-EN-02-G006') for x in recent),'newer_intraday_found')
    return select(model,md.decode(),rec['main_rows']),{'financial':sb.isoformat(),'date':model['date'],'first_message':REPORT_ID,'thread_id':b.REPORT_THREAD,'report_sha256':rec['report_sha256'],'model_sha256':rec['model_sha256'],'parts':ids,'rows':rec['main_rows']}


def predecessor(when, ids):
    raw=PRECEDENT.read_bytes(); data=json.loads(raw)
    need(data['status']=='COMPLETE_ACTIVATED' and data['full_cohort_verified'] is True and datetime.fromisoformat(data['activate_at'])<when,'previous_activation_open')
    return {'closed_verified':True,'overlap_count':len(set(data['ids'].values())&set(ids.values())),'sha256':b.sha256(raw).hexdigest()}


def precheck(s,rows):
    need(set(rows)==set(s['plan'])==set(s['ids']),'budget_coverage')
    for n,row in rows.items():
        base=s['initial'][n]; plan=s['plan'][n]; op=s['operations'].get(n)
        b.check_identity(n,row,base)
        need(plan['id']==s['ids'][n]==base['id'] and plan['before']==b.money(base) and b.to_budget(plan['before'])==plan['after'],'frozen_plan_'+n)
        need(b.invariant(row)==b.invariant(base),'config_drift_'+n)
        if op is None:
            need(b.money(row)==plan['before'] and row.get('updated_time')==base.get('updated_time'),'base_budget_drift_'+n)
        else:
            need(op['id']==plan['id'] and op['payload']=={'daily_budget':plan['after']} and b.money(row) in ({plan['after']} if op['stage']=='verified' else {plan['before'],plan['after']}),'attempt_drift_'+n)


def checkpoint(state, detail):
    subprocess.run(['python3',str(p.BASE/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id','SHEIN-BUDGET-'+ORDER,'--agent','ares','--thread-id',m.THREAD,'--objective','Yolokfx 02 G006: +30% nos orçamentos diários USD com ROI estimado >40% no último Intraday anterior à ordem','--state',state,'--next-step',detail,'--source',str(PATH)],capture_output=True,check=True,timeout=30)


def summary(s):
    final=s.get('final',{}); plan=s['plan']; verified=sorted((n for n in final if b.money(final[n])==plan[n]['after'] and s['operations'][n]['stage']=='verified'),key=int)
    print(json.dumps(dict(status=s['status'], cohort=len(plan),count=len(verified),confirmed=verified,pending=sorted(set(plan)-set(verified),key=int),before_cents=sum(x['before'] for x in plan.values()),target_cents=sum(x['after'] for x in plan.values()),current_cents=sum(b.money(v) for v in final.values()) if final else None,delta_cents=sum(plan[n]['after']-plan[n]['before'] for n in verified),financial=s['report']['financial'],source=REPORT_ID,currency=s['currency'])),flush=True)


def run(mode):
    need(mode in ('inspect','apply','reconcile'),'invalid_mode')
    cfg,c,binding,profile=m.runtime(); msgs,grant=auth(profile)
    prior=json.loads(PATH.read_text()) if PATH.exists() else None
    token,_=c.get_token_from_1password(binding['token_item']);acc=m.account(c,token)
    need(acc['currency']=='USD','currency')
    chosen,receipt=report(msgs[ORDER]); ids={n:r['id'] for n,r in chosen.items()}
    prev=predecessor(datetime.fromisoformat(msgs[ORDER]['timestamp']),ids)
    if prior is None:
        need(mode=='inspect','dry_run_required')
        live=p.fetch_raw(c,token,{'initial':chosen},False,ids,'budget_dry_run')
        plan={}
        for n,row in live.items():
            b.check_identity(n,row,chosen[n]);need(chosen[n]['campaign_status']=='ACTIVE','report_status_'+n)
            old=b.money(row); plan[n]={'id':ids[n],'before':old,'after':b.to_budget(old)}
        s={**m.SCOPE,'request_id':REQUEST,'account_id':m.ACCOUNT,'currency':acc['currency'],'metric':'estimated_roi','threshold_strict':'40','percent':'30','messages':msgs,'authority':grant,'report':receipt,'predecessor':prev,'ids':ids,'initial':u.sanitize(live),'plan':plan,'operations':{},'status':'DRY_RUN_VERIFIED'}
        precheck(s,live); b.save(s);checkpoint('DRY_RUN_VERIFIED','Aplicar somente os valores diários pré-lidos no journal e fazer readback integral.');summary(s);return
    s=prior
    need((s['request_id'],s['account_id'],s['currency'],s['metric'],s['threshold_strict'],s['percent'])==(REQUEST,m.ACCOUNT,'USD','estimated_roi','40','30') and s['ids']==ids and s['messages']==msgs and s['report']==receipt and s['predecessor']==prev,'journal_scope')
    if mode=='inspect':summary(s);return
    with p.lane(cfg,s):
        new_msg,_=auth(profile);need(new_msg==msgs,'live_order_drift')
        m.account(c,token)
        lockread=b.fetch(c,token,s,'budget_locked');precheck(s,lockread)
        if mode=='apply' and s['status']!='COMPLETE':
            s['status']='APPLYING';b.save(s)
            b.apply_changes(c,token,s,lockread)
        final=b.fetch(c,token,s,'budget_final');precheck(s,final)
        changed={n for n,row in final.items() if b.money(row)==s['plan'][n]['after']}
        for n in changed:s['operations'][n].update(stage='verified',last_readback=u.sanitize(final[n]))
        s.update(final=u.sanitize(final),status='COMPLETE' if changed==set(ids) else 'RECOVERY_PENDING')
        b.save(s);summary(s)
        need(s['status']=='COMPLETE','remaining_readback')
    checkpoint('COMPLETE','Orçamentos exatos confirmados integralmente por GET Meta; único campo escrito: daily_budget.')


def offline():
    def reject(fn):
        try:fn()
        except u.GateError:return
        raise AssertionError('expected gate')
    model=json.loads((REPORT/'model.json').read_text()); md=(REPORT/'report.md').read_text(); count=len(model['rows'])
    chosen=select(model,md,count); assert chosen and len(chosen)<count and b.to_budget(4225)==5493
    changed=copy.deepcopy(model); next(r for r in changed['rows'] if r['number'] in chosen)['estimated_roi']='40.00';reject(lambda:select(changed,md,count))
    r1=next(iter(chosen.values()));n=r1['number'];cid=r1['id']; rows={n:dict(id=cid,name=r1['name'],account_id=m.ACCOUNT,status='ACTIVE',configured_status='ACTIVE',daily_budget='4225',start_time='unchanged')}
    s={'plan':{n:{'id':cid,'before':4225,'after':5493}},'ids':{n:cid},'initial':copy.deepcopy(rows),'operations':{}}
    precheck(s,rows)
    for variant in ({'daily_budget':'10'},{'start_time':'drift'},{'configured_status':'PAUSED'},{'id':'wrong'}):reject(lambda:precheck(s,{n:rows[n]|variant}))
    def forbidden(*args):raise AssertionError('unexpected operation')
    sent=[]
    def write(target,tok,payload):
        assert target==cid and tok=='fake' and payload=={'daily_budget':5493};sent.append(target);rows[n]['daily_budget']='5493';return 200,{'success':True},{}
    read=lambda cid: copy.deepcopy(rows[n]); s2=copy.deepcopy(s);s2['operations'][n]={'id':cid,'stage':'intent','payload':{'daily_budget':5493}}
    with patch.object(b,'save',return_value=None):
        assert b.apply_changes(SimpleNamespace(graph_post_once=forbidden),'fake',s2,rows,read,lambda _:None)==n
        assert b.apply_changes(SimpleNamespace(graph_post_once=write),'fake',s,copy.deepcopy(rows),read,forbidden) is None
        precheck(s,rows)
        assert b.apply_changes(SimpleNamespace(graph_post_once=forbidden),'fake',s,rows,read,forbidden) is None
        assert b.apply_changes(SimpleNamespace(graph_post_once=forbidden),'fake',s2,rows,read,forbidden) is None
        assert sent==[cid]
    print('PASS: selection, strict cutoff, HALF_UP, config/identity/budget drift, budget-only payload, replay and ambiguous-POST reconciliation (offline)')


if __name__=='__main__':
    try:
        if sys.argv[1]=='test':offline()
        else:run(sys.argv[1])
    except u.GateError as exc:
        print(str(exc),file=sys.stderr);sys.exit(2)
