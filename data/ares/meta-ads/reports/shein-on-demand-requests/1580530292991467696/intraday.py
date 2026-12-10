import importlib.util, json, os, subprocess, sys
from datetime import datetime, date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
os.umask(0o077)
H=Path('/root/.hermes/profiles/ares'); B=Path('/root/mgs-agent'); R=Path(__file__).parent
MID='1580530292991467696'; THREAD='1570858183700910221'; PARENT='1558147364450074734'; USER='1055570806945620030'; AID='1663268201836138'; HOST='yolokfx.com'
sp=importlib.util.spec_from_file_location('scoped_daily',H/'scripts/shein-daily-report.py'); d=importlib.util.module_from_spec(sp); sp.loader.exec_module(d)
class Runner(d.Runner):
 def validate_report_day(self,a): assert self.day==datetime.now(ZoneInfo(a['timezone_name'])).date().isoformat()
 def period_evidence(self): return {}
 def period_limitation(self): return 'Intraday parcial do dia; financeiro com investimento ajustado SB, sem novo deslocamento; B.U.% e ROAS Meta.'
 def history_partial(self,dt): return dt==self.day

def request(): return d.load(R/'request.json')
def runner(cached=False):
 q=request(); r=Runner({'policy_id':MID},R,q['bindings'],q['date'],cached_only=cached)
 if (R/'publishers.json').is_file(): r.publishers()
 return r

def preflight():
 dc=d.Discord(); m=dc.call('GET',f'/channels/{THREAD}/messages/{MID}'); ch=dc.call('GET',f'/channels/{THREAD}')
 assert m['id']==MID and m['author']['id']==USER and not m['author'].get('bot') and m['channel_id']==THREAD
 assert m['content'].startswith('Gere um intraday') and 'acima de 25%' in m['content'] and ch['parent_id']==PARENT
 rows=d.load(B/'data/ares/discord/shein-intraday-report-bindings.json')['bindings']; bs=[b for b in rows if b['thread_id']==THREAD]; assert len(bs)==1
 b=bs[0]; assert b['channel_id']==PARENT and b['account_id']==AID and b['manager_code']=='g006'
 cs=[c for c in d.load(B/'data/ares/meta-ads/operations/SHEIN-US-DIRECT-accounts.json')['accounts'] if c['account_id']==AID]; assert len(cs)==1
 c=cs[0]; assert c['manager_discord_id']==USER and c['manager_code']=='G006' and c['name']==b['account_name'] and c['name'].split('-')[0].lower()+'.com'==HOST
 gate=subprocess.check_output(['python3',str(B/'scripts/mgs-ares-asset-scope.py'),'check-account',AID,'--json'],text=True); assert json.loads(gate)['allowed'] is True
 subprocess.run(['python3',str(B/'scripts/mgs-domain-scope.py'),'check','--agent','ares',HOST],check=True,capture_output=True)
 if not (R/'request.json').exists():
  d.save(R/'request.json',{'source_message_id':MID,'source_thread_id':THREAD,'requester_discord_id':USER,'request_text':m['content'],'source_timestamp':m['timestamp'],'started_at':d.now(),'bindings':bs,'date':datetime.now(d.NY).date().isoformat(),'mode':'on_demand_read_only','selection':'standard intraday plus currently PAUSED with ROI E >25% in the six prior closed dates','meta_writes':0,'next_step':'preflight'})
 q=request();r=runner();a=r.source(R/AID,'account',lambda:r.graph('act_'+AID,{'fields':'id,name,currency,timezone_name,account_status'}));assert a['id']=='act_'+AID and a['name']==b['account_name'] and a['currency']=='USD'
 q['date']=datetime.now(ZoneInfo(a['timezone_name'])).date().isoformat();q['next_step']='HTTP and RPS DOM collections';d.save(R/'request.json',q)
 r.publishers(); assert set(r.pub)=={HOST}
 src=next(x for x in (H/'cache/scratch/shein-intraday-rps-session.json',Path('/root/.local/share/mgs/smartbidding_state_ares.json')) if x.is_file()); state=d.load(src)
 for o in state.get('origins',[]):o['localStorage']=[v for v in o.get('localStorage',[]) if not v['name'].startswith('sb:cache:')]
 d.save(R/'session.json',state)
 producer=d.load(B/'data/ares/meta-ads/policies/shein-intraday-report.json')
 d.save(R/'preflight.json',{'identity':a,'date':q['date'],'observed_at':d.now(),'destination':dc.verify(bs),'producer_enabled':producer['enabled'],'producer_suspended':producer.get('temporary_suspension',{}).get('active')})
 print('Preflight confirmado:',a['name'],a['currency'],a['timezone_name'],q['date'])

def collect():
 r=runner(); b=r.bindings[0]; p=R/AID
 d.save(R/'collection-progress.json',[r.collect_account(b)])
 print('Coleta Meta/SB do Intraday concluída')

def paused(r):
 rows=r.paged('act_'+AID+'/campaigns',{'fields':d.CAMP_FIELDS+',configured_status','effective_status':json.dumps(['PAUSED']),'limit':100})
 assert len(rows)==len({x['id'] for x in rows}) and all(x['account_id']==AID and x.get('configured_status')==x.get('status')=='PAUSED' and x['effective_status']=='PAUSED' for x in rows)
 return rows

def inventory():
 r=runner();rows=r.source(R/AID,'paused-inventory',lambda:paused(r)); print('Inventário inicial de pausadas:',len(rows))

def refresh():
 r=runner(); p=R/AID
 r.source(p,'paused-final',lambda:paused(r)); r.refresh()
 f={x['id'] for x in d.load(p/'paused-final.json')}; c={x['id']:x for x in d.load(p/'campaigns.json')}
 assert all((c[cid]['status']=='PAUSED')==(cid in f) for cid in d.load(p/'selected.json')), 'Status changed between source reads'
 print('Status configurado atual reconciliado:',len(f),'pausadas')

def render():
 r=runner(True);p=R/AID;l=r.layout
 cap=d.load(R/'sb-visible-rps-capture.json');assert cap['complete'] and cap['data_date']==r.day and cap['currency']=='USD' and cap['identity_Ares_visible']
 pages=cap['pages'];assert pages and pages[0]['start']==1 and pages[-1]['end']==pages[-1]['total']
 assert all(x['number']==i and x['total']==pages[-1]['total'] and x['start']==(1 if i==1 else pages[i-2]['end']+1) for i,x in enumerate(pages,1))
 assert sum(x['matching_rows'] for x in pages)==len(cap['rows'])==len({(x['ACCOUNT_ID'],x['CAMPAIGN_ID']) for x in cap['rows']})
 r.materialize(); m=d.load(p/'model.json'); ids=d.load(p/'selected.json')
 assert len(ids)==len(set(ids))==len(m['rows']) and set(ids)=={x['id'] for x in m['rows']}
 assert m['source_timestamps']['financial']==m['source_timestamps']['sb'] and datetime.fromisoformat(m['source_timestamps']['financial'])>=datetime.fromisoformat(request()['started_at'])
 for x in m['rows']:
  assert [v['date'] for v in x['history']]==r.dates and [v['partial'] for v in x['history']]==[False]*6+[True] and x['roi']==x['history'][-1]['roi']
 assert 'closed_day_report' not in m
 if m['delay'].get('totalMinutes')==0 and m['delay'].get('currentFillTime') is None and m['delay'].get('confident') is False:
  m['delay']['totalMinutes']=None;m['configuration_limitations'].append('Atraso GAM/SB n/d: fonte sem horário de preenchimento nem confiança; zero não foi confirmado.')
  d.save(p/'model.json',m)
 l.validate_financial_source(m,l.policy()); out=l.render_model(m); l.register_report(out)
 (p/'report.md').write_text(out['text']); d.save(p/'report.parts.json',out['parts']); d.save(p/'receipt.json',l.validate_report(m,out['text'],THREAD))
 print('Intraday validado:',len(ids),'campanhas;',len(out['parts']),'partes')

if __name__=='__main__': globals()[sys.argv[1]]()
