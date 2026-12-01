import json,re,subprocess,concurrent.futures
from pathlib import Path
R=Path(__file__).parent
argv=json.loads(subprocess.check_output(['/root/.local/bin/hermes','--print-runtime-command'],text=True));expected="runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)"
assert argv[-1].count(expected)==1
def run(name):
 testdir=str(R/'scoped-tests') if name=='test_shein_report_financial_source.py' and (R/'scoped-tests'/name).exists() else '/root/.hermes/profiles/ares/tests'
 cmd=list(argv);code="sys.argv=['unittest','discover','-s',"+repr(testdir)+",'-p',"+repr(name)+"];runpy.run_module('unittest',run_name='__main__',alter_sys=True)";cmd[-1]=cmd[-1].replace(expected,code,1)
 p=subprocess.run(cmd,capture_output=True,text=True);out=p.stdout+p.stderr;(R/(name+'.log')).write_text(out);match=re.search(r'Ran (\d+) tests?',out)
 result={'suite':name,'returncode':p.returncode,'tests_run':int(match[1]) if match else 0,'test_source':testdir};print(json.dumps(result),flush=True)
 if p.returncode:print(out)
 return result
names=['test_shein_report_financial_source.py','test_shein_report_layout.py','test_shein_report_intraday.py','test_shein_report_daily_d1.py']
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:suites=list(pool.map(run,names))
status='PASS' if all(x['returncode']==0 and x['tests_run']>0 for x in suites) else 'FAIL'
(R/'test-results.json').write_text(json.dumps({'status':status,'suites':suites},indent=2));raise SystemExit(0 if status=='PASS' else 1)
