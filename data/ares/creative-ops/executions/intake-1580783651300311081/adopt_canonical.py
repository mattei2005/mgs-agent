"""Adopt this recorded intake only from its already-dispatched canonical cron turn."""
import os,re,socket,sys
from pathlib import Path
import intake_task as task
PROFILE=Path('/root/.hermes/profiles/ares')
JOB='528c5710269d'

def live_fire():
 session=os.environ.get('HERMES_SESSION_ID','')
 assert os.environ.get('HERMES_CRON_SESSION')=='1' and re.fullmatch(r'[A-Za-z0-9_-]+',session),'NOT_A_CANONICAL_CRON_TURN'
 jobs=task.load(PROFILE/'cron/jobs.json')['jobs']; fire=next(x for x in jobs if x['id']==JOB).get('fire_claim') or {}
 host,pid=fire.get('adopted_by','').rsplit(':',1);assert host==socket.gethostname() and pid.isdecimal()
 cmd=(Path('/proc')/pid/'cmdline').read_bytes().split(b'\0');assert b'cron.scheduler' in cmd and b'--external-worker-file' in cmd
 dispatch=Path(os.fsdecode(cmd[cmd.index(b'--external-worker-file')+1])).stem;assert re.fullmatch(r'[a-f0-9]{32}',dispatch)
 assert fire.get('by');return (fire['by'],fire['adopted_by'],dispatch,session,pid)

def verify_dispatch():
 fire=live_fire();_,_,dispatch,session,pid=fire
 data=(PROFILE/'logs/agent.log').read_text().splitlines()
 launch=[i for i,x in enumerate(data) if f"Cron job '{JOB}' handed to restart-safe worker pid={pid} execution={dispatch} " in x]
 turn=[i for i,x in enumerate(data) if f'conversation turn: session={session} ' in x and 'platform=cron ' in x]
 assert len(launch)==len(turn)==1 and launch[0]<turn[0],'NO_CANONICAL_DISPATCH_PROOF'
 starts=[x for x in data[launch[0]:turn[0]] if 'INFO cron.scheduler: Running job ' in x]
 assert starts and starts[-1].endswith(f'(ID: {JOB})'),'DISPATCH_JOB_MISMATCH'
 return fire

if __name__=='__main__':
 fire=verify_dispatch(); rid=task.binding()['request_id']; assert rid=='0fb34ff28b8533a29bcfd8f9bee5c62f';assert len(sys.argv)==2
 batch_id=sys.argv[1];assert re.fullmatch(r'[a-f0-9]{32}',batch_id)
 batch=task.load(task.b.DATA/'intake-batches'/f'batch-{batch_id}.json'); task.flat.validate_batch_identity(batch);assert batch['flat_request_id']==rid
 current=task.working_batch(rid)[0]
 if current:assert current==batch_id
 else:
  tick=task.load(task.b.DATA/'intake-monitor-last-tick.json'); assert tick['owner_job_id']==JOB and tick['result']['batch_id']==batch_id and tick['result']['status']=='pending'
 def lane():
  assert live_fire()==fire,'CANONICAL_FIRE_CHANGED'
  cfg=task.load(task.ai.CONFIG); assert cfg['owner_job_id']==JOB and all(cfg.get(k) is True for k in ('enabled','live_treatment_enabled','archive_pipeline_enabled'))
  p=task.b.DATA/'.intake-state.lock'
  if p.exists():
   s=p.stat();key=f'{os.major(s.st_dev):02x}:{os.minor(s.st_dev):02x}:{s.st_ino}'
   assert not any(key in line.split() for line in Path('/proc/locks').read_text().splitlines()),'CANONICAL_LOCK_BUSY'
  return JOB
 task.lane=lane
 if current is None:
  # With the shared coordinator lock already held, consume the exact monitor
  # result once, not another monitor call or a replacement manifest.
  task.run(first_batch=batch_id)
 else:task.run()
