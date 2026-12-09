#!/usr/bin/env python3
"""Take over the frozen task within the already-running canonical cron fire."""
import importlib.util
import os
import re
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('frozen_task', HERE/'intake_task.py')
assert spec is not None and spec.loader is not None
frozen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frozen)
task = frozen  # dynamically loaded request-local adapter
JOB = '528c5710269d'
RID = '6326b756f32e7341d437d3df653a933d'
BATCH = '8a3c55ea551026f2551bb55a2b43ed4e'
SESSION = 'local-e9e2c24390beb220e39b02399fef2e24065a433c6dcfb18882d27f5efc2de78e'
WORKER = 464641
DISPATCH = 'cc8a789abcf2444696d6824a61271dd9'
PROFILE = Path('/root/.hermes/profiles/ares')

def bound_fire():
    assert os.environ.get('HERMES_CRON_SESSION') == '1' and os.environ.get('HERMES_SESSION_ID') == SESSION, 'NOT_THIS_CANONICAL_TURN'
    jobs = task.load(PROFILE/'cron/jobs.json')['jobs']
    fire = next(x for x in jobs if x['id'] == JOB)['fire_claim']
    assert fire.get('adopted_by') == f'{socket.gethostname()}:{WORKER}', 'FOREIGN_FIRE_CLAIM'
    argv = (Path('/proc')/str(WORKER)/'cmdline').read_bytes().split(b'\0')
    assert b'cron.scheduler' in argv and b'--external-worker-file' in argv and any(a.endswith(f'/{DISPATCH}.json'.encode()) for a in argv), 'FIRE_WORKER_NOT_LIVE'
    # The scheduler renews `at` on heartbeat; it is not the dispatch identity.
    assert fire.get('by'), 'FIRE_CLAIM_ID_MISSING'
    return fire['by'], fire['adopted_by']


def verify_dispatch():
    data = (PROFILE/'logs/agent.log').read_text().splitlines()
    launch = [i for i,x in enumerate(data) if f"Cron job '{JOB}' handed to restart-safe worker pid={WORKER} execution={DISPATCH} " in x]
    turn = [i for i,x in enumerate(data) if f'conversation turn: session={SESSION} ' in x and 'platform=cron ' in x]
    assert len(launch) == len(turn) == 1 and launch[0] < turn[0], 'NO_DISPATCH_PROOF'
    starts = [x for x in data[launch[0]:turn[0]] if 'INFO cron.scheduler: Running job ' in x]
    assert starts and starts[-1].endswith(f'(ID: {JOB})'), 'SESSION_JOB_MISMATCH'
    return bound_fire()


def lane():
    assert bound_fire() == FIRE, 'FIRE_CLAIM_CHANGED'
    cfg=task.load(task.ai.CONFIG)
    assert cfg['owner_job_id']==JOB and all(cfg.get(k) is True for k in ('enabled','live_treatment_enabled','archive_pipeline_enabled'))
    p=task.b.DATA/'.intake-state.lock'
    if p.exists():
        s=p.stat()
        key=f'{os.major(s.st_dev):02x}:{os.minor(s.st_dev):02x}:{s.st_ino}'
        assert not any(key in line.split() for line in Path('/proc/locks').read_text().splitlines()), 'CANONICAL_LOCK_BUSY'
    return JOB


if __name__=='__main__':
    FIRE=verify_dispatch()
    setattr(task,'lane',lane)
    wanted=sys.argv[1] if len(sys.argv)==2 else BATCH
    assert re.fullmatch(r'[a-f0-9]{32}',wanted) and task.binding()['request_id']==RID and task.working_batch(RID)[0]==wanted
    task.run()
