import os,sys,shutil,json,subprocess
from pathlib import Path
B=Path(__file__).parent;R=Path(shutil.which('hermes')).resolve().parents[2];sys.path.insert(0,str(R))
from pm.environments import activate_dependencies
activate_dependencies(R)
os.environ['HERMES_CUA_DRIVER_CMD']='/root/mgs-agent/scripts/mgs-pc1-cua-driver-ssh.sh'
from tools.computer_use_tool import handle_computer_use,release_computer_use_session
from tools.computer_use import cua_backend
cua_backend._computer_use_max_image_dimension=lambda:3200
session=os.environ['HERMES_SESSION_ID'];lock='/root/mgs-agent/scripts/mgs-pc1-computer-use-lock.py'
a=subprocess.run([sys.executable,lock,'acquire','--agent','zeus','--session-id',session,'--thread-id','1563926766286803004','--ttl','180'],capture_output=True,text=True);assert a.returncode==0,a.stdout
try:
 def call(args):
  raw=handle_computer_use(args,session_id=session);return json.loads(raw) if isinstance(raw,str) else raw
 d=call({'action':'focus_app','app':'chrome.exe','raise_window':True});(B/'focus-action.json').write_text(json.dumps(d));print(json.dumps({k:v for k,v in d.items()if k in ['error','success','status','verdict']}))
 d=call({'action':'capture','pid':30276,'window_id':722154,'mode':'ax'});es=json.loads(Path(d['elements_file']).read_text())if d.get('elements_file')else d;(B/'focused-elements.json').write_text(json.dumps(es));labels='\n'.join(x.get('label','')for x in es.get('elements',[]))
 v=call({'action':'capture','pid':30276,'window_id':722154,'mode':'vision'});shutil.copy2(v['screenshot_path'],B/'focused.png');print(json.dumps({'screenshot':str(B/'focused.png'),'rodolfo':'Rodolfo'in labels,'accounts':'Accounts'in labels,'devtools':'DevTools'in labels}))
finally:
 release_computer_use_session(session);subprocess.run([sys.executable,lock,'release','--agent','zeus','--session-id',session],capture_output=True)
