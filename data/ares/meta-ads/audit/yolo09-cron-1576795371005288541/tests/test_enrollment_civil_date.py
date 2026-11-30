import importlib.util,json,sys,unittest,copy
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
HOME=Path('/root/.hermes/profiles/ares');ROOT=Path('/root/mgs-agent/data/ares/meta-ads/audit/yolo09-cron-1576795371005288541/live-smoke')
spec=importlib.util.spec_from_file_location('enrollment_boundary_layout',HOME/'scripts/shein-report-layout.py');assert spec and spec.loader
layout=importlib.util.module_from_spec(spec);sys.modules[spec.name]=layout;spec.loader.exec_module(layout)
class EnrollmentCivilDateTests(unittest.TestCase):
 def test_utc_rollover_keeps_local_report_day(self):
  at=datetime.fromisoformat('2026-11-30T03:10:00+00:00');self.assertEqual(at.astimezone(ZoneInfo('America/New_York')).date().isoformat(),'2026-11-29')
 def test_local_rollover_advances_report_day(self):
  at=datetime.fromisoformat('2026-11-30T05:10:00+00:00');self.assertEqual(at.astimezone(ZoneInfo('America/New_York')).date().isoformat(),'2026-11-30')
 def test_live_model_current_bu_profile(self):
  model=json.loads((ROOT/'2392553118185242/model.json').read_text());cfg=layout.policy();rule=cfg['account_budget_display_overrides']['2392553118185242'];local_date=datetime.fromisoformat(rule['effective_from_financial_snapshot']).astimezone(ZoneInfo(model['account']['timezone_name'])).date().isoformat()
  self.assertEqual(rule['effective_from_report_date'],local_date);self.assertTrue(layout.account_budget_used(model,cfg));self.assertIn('B.U.%',layout.render_model(model)['text'])
 def test_earlier_snapshot_not_retroactively_enrolled(self):
  model=json.loads((ROOT/'2392553118185242/model.json').read_text());model['source_timestamps']['insights']='2026-11-29T00:00:00-05:00';self.assertFalse(layout.account_budget_used(model,layout.policy()))
if __name__=='__main__':unittest.main()
