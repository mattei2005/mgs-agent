import importlib.util,json,sys,hashlib,subprocess
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
H=Path('/root/.hermes/profiles/ares');B=Path('/root/mgs-agent');R=Path(__file__).parent
MID='1577370709985067049';ORIGIN='1570858183700910221';AID='1663268201836138';USER='1055570806945620030'
s=importlib.util.spec_from_file_location('daily_current',H/'scripts/shein-daily-report.py');d=importlib.util.module_from_spec(s);s.loader.exec_module(d)
def request():return d.load(R/'request.json')
def authenticate(dc):
 m=dc.call('GET',f'/channels/{ORIGIN}/messages/{MID}')
 assert (m['id'],m['channel_id'],m['author']['id'])==(MID,ORIGIN,USER) and not m['author'].get('bot')
 assert m['content'].strip().casefold()=='gere um intraday de agora'
 return m
class Runner(d.Runner):
 def validate_report_day(self,a):assert self.day==datetime.now(ZoneInfo(a['timezone_name'])).date().isoformat()
 def period_evidence(self):return {}
 def period_limitation(self):return 'Intraday parcial acumulado do dia; fontes com horários próprios; financeiro com investimento já ajustado SB, sem novo deslocamento; B.U.% e ROAS Meta.'
 def history_partial(self,dt):return dt==self.day
def runner():
 q=request();r=Runner({'policy_id':MID},R,q['bindings'],q['date'])
 if (R/'publishers.json').exists():r.publishers()
 return r
def init():
 dc=d.Discord();m=authenticate(dc)
 bs=[b for b in d.load(B/'data/ares/discord/shein-intraday-report-bindings.json')['bindings'] if b['account_id']==AID and b['thread_id']==ORIGIN]
 assert len(bs)==1
 cat=[c for c in d.load(B/'data/ares/meta-ads/operations/SHEIN-US-DIRECT-accounts.json')['accounts'] if c['account_id']==AID];assert len(cat)==1
 b=bs[0];c=cat[0];assert c['name']==b['account_name'] and c['manager_code'].casefold()==b['manager_code'].casefold()=='g006'
 for cmd in [['python3',str(B/'scripts/mgs-ares-asset-scope.py'),'check-account',AID,'--json'],['python3',str(B/'scripts/mgs-domain-scope.py'),'check','--agent','ares','yolokfx.com']]:
  p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0
 if not (R/'request.json').exists():d.save(R/'request.json',{'bindings':bs,'date':datetime.now(d.NY).date().isoformat(),'mode':'on_demand_read_only','source_message_id':MID,'source_thread_id':ORIGIN,'requester_discord_id':USER,'request_text':m['content'],'started_at':d.now(),'selection':'union Meta delivery and SB financial-day activity; retain paused with financial activity','meta_writes':0,'summary_required_all':False,'antecedent_request_id':'1577166993558216898','selection_source':'data/ares/discord/thread-scopes/1570858183700910221.json','next_step':'preflight'})
 d.save(R/'authorization.json',{'id':m['id'],'author_id':m['author']['id'],'channel_id':m['channel_id'],'content':m['content'],'timestamp':m['timestamp']})
 d.save(R/'destinations-readback.json',dc.verify(bs));print('INIT_OK exact account/thread authenticated')
def preflight():
 r=runner();b=r.bindings[0];a=r.source(R/AID,'account',lambda:r.graph('act_'+AID,{'fields':'id,name,currency,timezone_name,account_status'}))
 assert a['id'].removeprefix('act_')==AID and a['name']==b['account_name'] and a['currency']=='USD'
 day=datetime.now(ZoneInfo(a['timezone_name'])).date().isoformat();q=request();q.update(date=day,next_step='collect HTTP and isolated UI');d.save(R/'request.json',q)
 r=runner();r.publishers()
 source=Path('/root/.local/share/mgs/smartbidding_state_ares.json')
 if source.exists():
  state=d.load(source)
  for o in state.get('origins',[]):o['localStorage']=[v for v in o.get('localStorage',[]) if not v['name'].startswith('sb:cache:')]
  d.save(R/'session.json',state)
 d.save(R/'preflight.json',{'identities':[a],'day':day,'observed_at':d.now()});print(json.dumps({'status':'PREFLIGHT_OK','identity':a,'day':day}))
def collect():
 r=runner();r.collect();print('COLLECT_OK',d.load(R/'collection-progress.json'))
def render():
 r=runner();r.refresh();r.materialize();qa=[]
 for b in r.bindings:
  p=R/b['account_id'];m=d.load(p/'model.json');sel=d.load(p/'selected.json')
  assert set(sel)=={x['id'] for x in m['rows']} and len(sel)==len(m['rows']) and 'closed_day_report' not in m
  assert len(m['history_dates'])==7 and m['history_dates'][-1]==r.day
  assert m['source_timestamps']['financial']==m['source_timestamps']['sb']
  assert datetime.fromisoformat(m['source_timestamps']['financial'])>=datetime.fromisoformat(request()['started_at'])
  r.layout.validate_financial_source(m,r.layout.policy())
  for row in m['rows']:
   assert [x['partial'] for x in row['history']]==[False]*6+[True] and row['roi']==row['history'][-1]['roi']
  delay=m['delay']
  if delay.get('totalMinutes')==0 and delay.get('currentFillTime') is None and delay.get('confident') is False:
   delay['totalMinutes']=None;m['configuration_limitations'].append('Atraso GAM/SB n/d: leitura sem horário de preenchimento nem confiança; zero não comprova ausência de atraso.')
   d.save(p/'model.json',m);result=r.layout.render_model(m);d.save(p/'report.parts.json',result['parts']);(p/'report.md').write_text(result['text']);receipt=r.layout.validate_report(m,result['text'],b['thread_id']);r.layout.register_report(result);d.save(p/'receipt.json',receipt)
  qa.append({'account_id':b['account_id'],'thread_id':b['thread_id'],'campaigns':len(sel),'parts':len(d.load(p/'report.parts.json')),'cutoff':m['source_timestamps']['financial'],'delay':m['delay']})
 d.save(R/'prepublication-qa.json',{'status':'PASS','accounts':qa});print(json.dumps(qa))
def validate_review():
 v=d.load(R/'approved-review.json');assert v['request_id']==MID and v['status']=='APPROVED'
 assert v['bindings']==request()['bindings']
 required={str(Path(AID)/n) for n in ['model.json','report.md','report.parts.json','receipt.json']}|{'test-results.json','prepublication-qa.json','full-content-qa.json'}
 assert set(v['sha256'])==required
 for p,h in v['sha256'].items():assert hashlib.sha256((R/p).read_bytes()).hexdigest()==h
 t=d.load(R/'test-results.json');assert t['status']=='PASS' and all(x['returncode']==0 and x['tests_run']>0 for x in t['suites'])
 for name in ['full-content-qa.json','prepublication-qa.json']:assert d.load(R/name)['status']=='PASS'
def deliver():
 validate_review()
 gate=d.load(R/'gate-test-results.json');assert gate['status']=='PASS' and gate['request_id']==MID and gate['tests_run']==5 and all(x['passed'] for x in gate['fixtures'])
 assert gate['review_sha256']==hashlib.sha256((R/'approved-review.json').read_bytes()).hexdigest()
 r=runner();dc=d.Discord();authenticate(dc);dc.verify(r.bindings)
 out=[d.deliver_account(r,b,dc,run_key=MID) for b in r.bindings];d.save(R/'delivery-progress.json',out);print('DELIVERED_GET_VERIFIED')
def reconcile():
 r=runner();dc=d.Discord();ids=[];campaigns=0
 for b in r.bindings:
  p=R/b['account_id'];parts=d.load(p/'report.parts.json');delivery=d.load(p/'delivery.json');assert len(parts)==len(delivery['parts'])
  for i,text in enumerate(parts):
   it=d.load(p/f'delivery-intent-{i}.json');assert it['status']=='GET_VERIFIED' and it['message_id']==delivery['parts'][i]['id'];m=dc.call('GET',f"/channels/{b['thread_id']}/messages/{it['message_id']}");assert (m['author']['id'],m['channel_id'],m['content'])==(d.BOT_ID,b['thread_id'],text);ids.append(m['id'])
  campaigns+=len(d.load(p/'model.json')['rows'])
 assert len(ids)==len(set(ids))
 final={'status':'COMPLETE_GET_VERIFIED_AND_RECONCILED','request_id':MID,'accounts':1,'campaigns':campaigns,'integral_parts':len(ids),'message_ids':ids,'meta_writes':0,'completed_at':d.now()};d.save(R/'final-reconciliation.json',final);q=request();q['next_step']='complete; no replay';d.save(R/'request.json',q);print(json.dumps(final))
if __name__=='__main__':{'init':init,'preflight':preflight,'collect':collect,'render':render,'deliver':deliver,'reconcile':reconcile}[sys.argv[1]]()
