import ast,json,copy,unittest,runpy
from pathlib import Path
from datetime import datetime,timedelta
root=Path('/root/mgs-agent/data/ares/meta-ads/state/cpr-roi-updates/1577489362965372949')
t=ast.parse((root/'audit.py').read_text());body=[n for n in t.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.Assign)) or isinstance(n,ast.FunctionDef) and n.name in ('classify','exclude','sequence','valid_sequence')];ns={};exec(compile(ast.Module(body=body,type_ignores=[]),'audit-selected','exec'),ns)
class ScheduleTests(unittest.TestCase):
 def fixture(self):return {'source':'root','name':'monitor-mattei-uptime.py','schedule':'* * * * *','command':'flock /root/mgs-agent/data/mattei-uptime-run.lock python3 /root/mgs-agent/scripts/monitor-mattei-uptime.py'}
 def test_dense_independent(self):self.assertTrue(ns['classify'](self.fixture()))
 def test_sparse_not_baseline(self):e=self.fixture();e['schedule']='4 * * * *';self.assertFalse(ns['classify'](e))
 def test_unknown_dense_not_baseline(self):e=self.fixture();e['name']='campaign-operation.py';self.assertFalse(ns['classify'](e))
 def test_own_exact_exclusion(self):
  a={'scheduler_path':str(ns['HOME']/'cron/jobs.json'),'job_id':'one','script':'same'};b={**a,'job_id':'two'};entries,removed=ns['exclude']([a,b],'one');self.assertEqual(entries,[b]);self.assertEqual(removed,[a])
 def test_cadence_not_exceeded(self):
  a=datetime.fromisoformat('2026-12-01T20:00:00-05:00');m={'slots':['2026-12-01T20:31:00-05:00']}
  with self.assertRaises(AssertionError):ns['valid_sequence'](m,a)
 def test_replay_artifacts(self):
  import hashlib
  before=json.loads((root/'replay-before.json').read_text());after={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'runs/initial').rglob('*') if p.is_file()};self.assertEqual(before,after)
r=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(ScheduleTests));rec={'pass':r.wasSuccessful(),'tests_run':r.testsRun,'failures':len(r.failures),'errors':len(r.errors)};(root/'schedule-tests.json').write_text(json.dumps(rec));print(json.dumps(rec));raise SystemExit(not r.wasSuccessful())
