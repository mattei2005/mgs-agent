#!/usr/bin/env python3
"""Exact-scope release transaction for t_d0268105; no scheduler or business writes."""
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path('/root/mgs-agent')
PKG = Path(__file__).resolve().parent
C = PKG / 'candidate'
ARES = Path('/root/.hermes/profiles/ares/scripts')
POL = ROOT / 'data/ares/meta-ads/policies'
RUN = ARES / 'shein-campaign-creation-daily.py'
WRAP = ARES / 'shein-campaign-creation-cron.py'
POLICY = POL / 'shein-campaign-creation-daily.json'
SELECTION = POL / 'shein-campaign-creation-approved-1582782753211023431.json'
ORDER = [SELECTION, RUN, POLICY]
STATE = ROOT / 'data/ares/meta-ads/state/shein-campaign-creation-daily'
DAY = '2026-12-16'
NY = ZoneInfo('America/New_York')
FROZEN = [WRAP, ARES/'campaign-creation-sheet.py', ARES/'campaign-creation-sheet-cron.py',
          ARES/'shein-campaign-creation-weekly.py', ARES/'shein-campaign-creation-weekly-cron.py',
          POL/'campaign-creation-sheet.json', POL/'shein-campaign-creation-weekly.json',
          POL/'shein-campaign-creation-approved-1572259669525659649.json']
FLAG = PKG/'zeus-deploy-readback.json'

def load(p): return json.loads(p.read_bytes())
def sha(b): return hashlib.sha256(b).hexdigest()
def digest(p):
    assert not p.is_symlink(), 'SYMLINK: '+p.name
    return sha(p.read_bytes()) if p.is_file() else None

def freeze():
    cron = subprocess.check_output(['crontab','-l'])
    timezone = 'America/New_York'
    lines = []
    for line in cron.decode().splitlines():
        if line.startswith('CRON_TZ='):
            timezone = line.split('=',1)[1].strip('"\'')
        if line.strip() and not line.lstrip().startswith('#') and WRAP.name in line:
            lines.append((timezone,line))
    assert len(lines)==1 and lines[0][0]=='America/New_York', 'SCHEDULER_DUPLICATE_OR_TZ'
    line=lines[0][1]
    assert line.startswith('59 21 * * * ') and 'sleep 25;' in line and 'timeout 900s' in line and str(WRAP)+' --scheduled' in line, 'SCHEDULER_DRIFT'
    others = {str(p):digest(p) for p in FROZEN}
    assert all(others.values()), 'FROZEN_PATH_MISSING'
    journals = {str(p.relative_to(STATE)):digest(p) for p in STATE.glob('*/*')
                if re.fullmatch(r'\d{4}-\d{2}-\d{2}', p.parent.name) and p.is_file()}
    assert not (STATE/DAY).exists(), 'TODAY_SCHEDULED_STATE_ALREADY_EXISTS'
    return {'crontab_sha256':sha(cron), 'frozen_files':others, 'scheduled_journal_sha256':sha(json.dumps(journals,sort_keys=True).encode()), 'scheduled_journal_files':len(journals)}

def manifest():
    assert digest(C/'manifest.json')=='a267a19ef0931e263863312ca47bb0f08abddacfab334e67421e97272033f4b9', 'MANIFEST_DIGEST'
    rows = {Path(x['live']):x for x in load(C/'manifest.json')['changes']}
    assert set(rows)==set(ORDER), 'UNEXPECTED_TARGET'
    for p,x in rows.items():
        assert x['candidate']==p.name
        assert digest(C/p.name)==x['after_sha256'], 'CANDIDATE_DRIFT'
        if x['before_sha256']:
            assert digest(C/(p.name+'.before'))==x['before_sha256'], 'ROLLBACK_DRIFT'
    return rows

def atomic(p, data, default_mode=0o644):
    current = p.stat() if p.exists() else None
    fd,temp = tempfile.mkstemp(prefix='.'+p.name+'.shein44-',dir=p.parent)
    with os.fdopen(fd,'wb') as f:
        if current:
            os.fchown(f.fileno(),current.st_uid,current.st_gid)
        os.fchmod(f.fileno(),stat.S_IMODE(current.st_mode) if current else default_mode)
        f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(temp,p)
    fd = os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def check_clock():
    at=datetime.now(NY)
    assert at.date().isoformat()==DAY and at.hour < 20, 'DEPLOY_OUTSIDE_APPROVED_FIRST_DAY_OR_SAFE_WINDOW'
    return at

def rollback(rows):
    # Old policy first. Keep the newly approved selection as immutable evidence.
    for p in [POLICY,RUN]:
        x=rows[p]; live=digest(p)
        if live==x['before_sha256']: continue
        assert live==x['after_sha256'], 'ROLLBACK_CAS_DRIFT: '+p.name
        atomic(p,(C/(p.name+'.before')).read_bytes())
        assert digest(p)==x['before_sha256'], 'ROLLBACK_READBACK'

def main(action):
    check_clock()
    rows=manifest()
    if action=='readback':
        receipt=load(FLAG)
        assert freeze()==receipt['unchanged'], 'FROZEN_SURFACE_DRIFT'
        ds={str(p):digest(p) for p in ORDER}
        assert all(ds[str(p)]==rows[p]['after_sha256'] for p in ORDER), 'ACTIVE_DIGEST_DRIFT'
        print(json.dumps({'active_sha256':ds,'unchanged':receipt['unchanged']}));return
    lock=STATE/'runner.lock'
    assert lock.is_file() and not lock.is_symlink()
    with lock.open('r+') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if action=='rollback':
            assert not (STATE/DAY).exists(), 'CANNOT_ROLL_BACK_WITHOUT_RECONCILING_SCHEDULED_STATE'
            rollback(rows); print('policy and runner rollback verified'); return
        assert action=='install' and not FLAG.exists()
        before=freeze()
        assert all(digest(p)==rows[p]['before_sha256'] for p in ORDER), 'PRODUCTION_CAS_DRIFT'
        compile((C/RUN.name).read_bytes(),str(RUN),'exec')
        started=check_clock().isoformat()
        try:
            for p in ORDER:
                x=rows[p]
                assert digest(p)==x['before_sha256'], 'PRODUCTION_CAS_DRIFT: '+p.name
                atomic(p,(C/p.name).read_bytes())
                assert digest(p)==x['after_sha256'], 'DEPLOY_READBACK'
            assert freeze()==before, 'FROZEN_SURFACE_DRIFT'
            assert all(digest(p)==rows[p]['after_sha256'] for p in ORDER)
            atomic(FLAG,(json.dumps({'status':'installed_digest_verified_pending_runtime', 'authority':'1582782753211023431','installed_at':started,'active_sha256':{str(p):digest(p) for p in ORDER},'unchanged':before},indent=2)+'\n').encode())
        except BaseException:
            rollback(rows)
            raise
        print('three target digests verified; root schedule, wrapper, weekly, Sheet and dated journal unchanged')

if __name__=='__main__': main(sys.argv[1])
