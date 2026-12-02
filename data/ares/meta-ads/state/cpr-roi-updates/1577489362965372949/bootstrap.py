import subprocess,json,os,sys
from pathlib import Path
h=Path('/root/.hermes/profiles/ares');runner_argv=[str(h/'scripts/shein-g004-cpr-roi-20261201.py')]+sys.argv[1:]
a=json.loads(subprocess.check_output(['/root/.local/bin/hermes','--print-runtime-command'],text=True))
old="runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)"
assert a[-1].endswith(old)
a[-1]=a[-1][:-len(old)]+"sys.argv="+repr(runner_argv)+"; runpy.run_path("+repr(runner_argv[0])+",run_name='__main__')"
os.environ['HERMES_HOME']=str(h);os.environ['HERMES_PROFILE']='ares';os.execv(a[0],a)
