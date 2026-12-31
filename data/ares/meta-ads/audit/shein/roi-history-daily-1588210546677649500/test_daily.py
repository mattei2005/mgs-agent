import importlib.util, json, os, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

here=Path(__file__).parent
spec=importlib.util.spec_from_file_location('runner',here/'shein-roi-history-daily.py')
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
policy=json.loads((here/'policy.json').read_text())

class HistoryScheduleTests(unittest.TestCase):
 def test_late_december_guard(self):
  for t, wanted in (('2026-12-31T09:58:00-05:00',False),('2027-01-01T09:57:59-05:00',False),('2027-01-01T09:58:00-05:00',True),('2027-01-01T10:17:59-05:00',True),('2027-01-01T10:18:00-05:00',False)):
   self.assertEqual(runner.in_window(datetime.fromisoformat(t),policy),wanted)
 def test_ny_dst_and_weekend(self):
  for t,wanted in (('2027-03-13T14:58:00+00:00',True),('2027-03-14T13:58:00+00:00',True),('2027-03-14T14:59:00+00:00',False),('2027-11-07T14:58:00+00:00',True)):
   self.assertEqual(runner.in_window(datetime.fromisoformat(t),policy),wanted)
 def test_lock_no_double_writer(self):
  with tempfile.TemporaryDirectory(dir=here) as d:
   p=Path(d)/'run.lock'
   with runner.lock(p):
    with self.assertRaises(BlockingIOError):
     with runner.lock(p): self.fail('duplicate writer')
   with runner.lock(p): self.assertTrue(p.exists())
 def test_readback_and_replay(self):
  with tempfile.TemporaryDirectory(dir=here) as d,patch.dict(os.environ,{'ARES_SHEIN_ROI_RUN_DIR':d,'DISCORD_BOT_TOKEN':'TEST_FIXTURE_ONLY'}):
   import publish7 as pub
   day=datetime.now(runner.NY).date().isoformat(); content=f'SHEIN {day} {datetime.fromisoformat(day):%d/%m}*'; seed={'qa':{'request':pub.REQ,'partial_day':day,'hashes':{},'totals':{'campaigns':1}},'plan':{'request':pub.REQ,'thread':pub.THREAD,'partial_day':day},'outbox':[{'key':'intro','content':content,'ids':['100']}],'rows':[{'id':'100'}]}; posts=[]; get_echo=[]
   def exchange(method,path,token,body):
    if method=='POST':
     self.assertEqual(path,pub.PATH);self.assertTrue(body['enforce_nonce']);self.assertFalse(body['allowed_mentions']['parse'])
     m={'id':'999','channel_id':pub.THREAD,'author':{'id':pub.BOT},'content':body['content'],'attachments':[],'mentions':[]};posts.append(m);return 200,m
    if path.endswith('/999'):get_echo.append(path);return 200,posts[0]
    return 200,posts.copy()
   with patch.multiple(pub,ROOT=Path(d),load=lambda n:seed[n],save=lambda n,v:seed.update({n:v}),exists=lambda n:n in seed,route=lambda _:None),patch.object(pub.runpy,'run_path',return_value={'load_env':lambda:None,'discord_request':exchange}):
    pub.main(); pub.main()
   self.assertEqual(len(posts),1);self.assertEqual(len(get_echo),2)
   self.assertEqual(seed['receipt']['report_day'],day);self.assertTrue(seed['publish-journal']['intro']['verified'])

if __name__=='__main__':unittest.main()
