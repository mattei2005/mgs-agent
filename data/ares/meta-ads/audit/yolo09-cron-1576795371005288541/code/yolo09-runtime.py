import json, subprocess, sys
argv=json.loads(subprocess.check_output(['/root/.local/bin/hermes','--print-runtime-command'],text=True))
expected="runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)"
assert sum(expected in x for x in argv)==1
adapter=sys.argv[1]
for i,x in enumerate(argv):
 if expected in x:argv[i]=x.replace(expected,"sys.argv = "+repr([adapter]+sys.argv[2:])+"; runpy.run_path("+repr(adapter)+", run_name='__main__')")
raise SystemExit(subprocess.call(argv))
