"""Compare the same report regression suite against preserved pre-change files."""
import sys,json,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
ROOT=Path('/root/mgs-agent/data/ares/meta-ads/audit/yolo11-cron-1576795382598606849')
mode=sys.argv[1];assert mode in ('baseline','current','scoped','without_target')
read=Path.read_text
names=['shein-intraday-report-bindings.json','SHEIN-US-DIRECT-accounts.json','SHEIN-US-DIRECT.json','shein-intraday-report.json','shein-daily-report.json']
backup={str(Path(e['path'])):ROOT/'backup'/Path(e['path']).name for e in json.loads(read(ROOT/'before-manifest.json'))}
def baseline(self,*args,**kwargs):
 return read(backup.get(str(self),self),*args,**kwargs)
def run():
 suite=unittest.defaultTestLoader.discover('/root/.hermes/profiles/ares/tests',pattern='test_shein_report_*.py')
 if mode=='scoped':
  def flatten(s):
   for x in s:
    if isinstance(x,unittest.TestSuite):yield from flatten(x)
    else:yield x
  suite=unittest.TestSuite(x for x in flatten(suite) if any(w in x.id() for w in ['test_shein_report_intraday.','test_shein_report_intraday_enrollment.','test_shein_report_pagination.','test_shein_report_daily_d1.']))
 with (ROOT/(mode+'-regression.log')).open('w') as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
 obj={'mode':mode,'tests':result.testsRun,'success':result.wasSuccessful(),'failures':[t.id() for t,_ in result.failures],'errors':[t.id() for t,_ in result.errors]}
 (ROOT/(mode+'-regression.json')).write_text(json.dumps(obj,indent=2));print(json.dumps(obj))
if mode=='baseline':
 with patch.object(Path,'read_text',baseline):run()
elif mode=='without_target':
 from collections import Counter
 AID='1667350644977659';TID='1576794257233154060'
 def strip(x):
  if isinstance(x,dict):return {k:strip(v) for k,v in x.items() if k!=AID}
  if isinstance(x,list):return [strip(v) for v in x if not (isinstance(v,str) and v in (AID,TID)) and not (isinstance(v,dict) and v.get('account_id')==AID)]
  return x
 overlays={}
 for name in backup:
  d=strip(json.loads(read(Path(name))))
  if 'accounts' in d:
   d['account_count']=len(d['accounts']);d['counts_by_manager']=dict(Counter(a['manager_code'] for a in d['accounts']))
  if 'bindings' in d:d['binding_count']=len(d['bindings'])
  if name.endswith('shein-intraday-report.json'):
   d['expected_reports']=len(d['account_ids']);b=json.loads(read(Path('/root/mgs-agent/data/ares/discord/shein-intraday-report-bindings.json')))['bindings'];d['expected_reports_by_manager']=dict(Counter(x['manager_code'].casefold() for x in b if x['account_id'] in d['account_ids']))
  overlays[name]=json.dumps(d)
 def omit(self,*args,**kwargs):return overlays[str(self)] if str(self) in overlays else read(self,*args,**kwargs)
 with patch.object(Path,'read_text',omit):run()
else:run()
