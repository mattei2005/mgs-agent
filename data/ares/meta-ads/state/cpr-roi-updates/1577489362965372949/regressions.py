import unittest,json,sys,io
from pathlib import Path
root=Path('/root/mgs-agent/data/ares/meta-ads/state/cpr-roi-updates/1577489362965372949');tests=Path('/root/.hermes/profiles/ares/tests');rows=[]
for name in ['test_shein_report_financial_source.py','test_shein_report_layout.py','test_shein_report_intraday.py','test_shein_report_daily_d1.py']:
 suite=unittest.defaultTestLoader.discover(str(root if name=='test_shein_report_financial_source.py' else tests),pattern=name,top_level_dir=str(root if name=='test_shein_report_financial_source.py' else tests));out=io.StringIO();r=unittest.TextTestRunner(stream=out).run(suite);rows.append({'name':name,'tests_run':r.testsRun,'pass':r.wasSuccessful(),'failures':len(r.failures),'errors':len(r.errors)});(root/(name+'.log')).write_text(out.getvalue())
print(json.dumps(rows));(root/'financial-regressions.json').write_text(json.dumps(rows,indent=2));sys.exit(not all(x['pass'] for x in rows))
