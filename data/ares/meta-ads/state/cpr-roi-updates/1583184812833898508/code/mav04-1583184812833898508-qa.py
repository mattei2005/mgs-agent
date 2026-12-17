import runpy, unittest, re, json, hashlib, tempfile
from pathlib import Path
from datetime import datetime,timedelta
from collections import Counter
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
H=Path('/root/.hermes/profiles/ares'); S=H/'scripts'
x=runpy.run_path(str(S/'shein-g004-mavroa04-cpr-roi-1583184812833898508.py')); g=x['execute'].__globals__; root=x['ROOT']; live=x['load'](root/'manifest.json'); snap=x['load'](root/'runs/initial/snapshot.json'); cut=datetime.fromisoformat(live['selection_cutoff']); A=x['AID']; row0={'number':'001','group':'new','status':'ACTIVE','pending':None,'meta_spend':'2','results':'2','cpr':'1','roi':'1.25'}
fixture={**live,'slots':[],'campaigns':[{'id':'123','account_id':A,'created_time':cut.isoformat(),'reasons':['created_today'],'number':'001'}]}; sample=fixture['campaigns'][0]
def rows(parts): return Counter(re.findall(r'^C(\d+) +\|','\n'.join(parts),re.M))
class QA(unittest.TestCase):
 def test_cut_inclusive(self):self.assertTrue(x['candidate'](sample,fixture,cut))
 def test_future_same_day(self): self.assertFalse(x['candidate']({**sample,'created_time':(cut+timedelta(microseconds=1)).isoformat()},fixture,cut))
 def test_previous_and_next_day(self):
  for delta in (-1,1):self.assertFalse(x['candidate']({**sample,'created_time':(cut+timedelta(days=delta)).isoformat()},fixture,cut))
 def test_other_account(self):
  with self.assertRaises(AssertionError):x['candidate']({**sample,'account_id':'12'},fixture,cut)
 def test_frozen_batch_exact(self):
  def batch(token,requests):
   self.assertEqual([(y['path'],y['params']) for y in requests],[('123',{'fields':x['META_FIELDS']})]);return 200,[{'code':200,'body':json.dumps(sample)}],{}
  r=SimpleNamespace(meta=SimpleNamespace(graph_batch_get=batch),token=None,source=lambda p,n,fn:fn())
  members,current,missing=x['frozen'](r,fixture,None);self.assertEqual((list(members),list(current),missing),(['123'],['123'],[]))
 def test_empty_frozen_no_sources(self): self.assertEqual(x['frozen'](None,{**fixture,'campaigns':[]},None),({},{},[]))
 def test_missing_member_retained(self):
  def batch(token,req):return 200,[{'code':400,'body':'{}'}],{}
  r=SimpleNamespace(meta=SimpleNamespace(graph_batch_get=batch),token=None,source=lambda p,n,fn:fn()); m,c,p=x['frozen'](r,fixture,None);self.assertEqual((list(m),c,p),(['123'],{},['123']))
 def test_exact_action_not_alias(self):
  w=x['w']; a=w.ACTION; q=w.metric({'spend':'3.92','actions':[{'action_type':a,'value':'2'},{'action_type':'omni_add_to_wishlist','value':'200'}]});self.assertEqual(str(q['cpr']),'1.96');self.assertIsNone(w.metric({'spend':'3','actions':[{'action_type':'omni_add_to_wishlist','value':'20'}]})['cpr'])
 def test_roi_and_explicit_zero(self):
  f=x['f'];self.assertEqual(str(f.roi('0','2.35')),'-100');self.assertIsNone(f.roi(None,'2.35'));self.assertIsNone(f.roi('1','0'));self.assertEqual(str(f.roi('4.02','2')),'101.00')
 def test_destination(self):
  _,tr=x['helpers']();self.assertEqual((tr.TID,tr.USER),('1558147152528674957','1214246869484576890'))
 def test_pagination_no_duplicate(self):
  s={**snap,'rows':{str(i):{**row0,'number':str(i).zfill(3)} for i in range(105)}};parts=x['text'](s,fixture); self.assertGreater(len(parts),1); self.assertEqual(rows(parts),Counter(z['number'] for z in s['rows'].values()));self.assertTrue(all(len(p.encode('utf-16-le'))//2<=2000 and p.count('```')%2==0 for p in parts))
 def test_live_render_coverage(self): self.assertEqual(rows(x['text'](snap,live)),Counter(c['number'] for c in live['campaigns']))
 def test_expiry_and_replay_without_api(self):
  def fail(*args):self.fail('Unexpected scope/collection/delivery');
  with tempfile.TemporaryDirectory() as d,patch.dict(g,{'scope':fail,'helpers':fail,'ROOT':Path(d)}):
   p=Path(d); x['save'](p/'manifest.json',fixture); a=SimpleNamespace(initial=True,dry_run=False); self.assertEqual(x['execute'](a,datetime.fromisoformat(fixture['expires_at']))['status'],'EXPIRED'); receipt={'status':'COMPLETE_GET_VERIFIED'};x['save'](p/'runs/initial/complete.json',receipt);self.assertEqual(x['execute'](a,cut),receipt)
 def test_empty_text(self): self.assertIn('Nenhuma campanha',x['text']({**snap,'rows':{}},fixture)[0])
qa=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(QA)); x['save'](root/'tests.json',{'pass':qa.wasSuccessful(),'tests_run':qa.testsRun,'failures':len(qa.failures),'errors':len(qa.errors)});raise SystemExit(not qa.wasSuccessful())
