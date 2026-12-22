#!/usr/bin/env python3
"""Friday VPS audit: evidence and estimates only; no deletion/apply interface."""
import argparse
from collections import Counter
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import time
from zoneinfo import ZoneInfo

REPO=Path('/root/mgs-agent')
HOME=Path('/root/.hermes/profiles/zeus')
ROOT=HOME/'artifacts/storage-weekly-audit-1585048129915322539'
GAM=HOME/'artifacts/storage-daily-1582420351898619915-final'
NATIVE=HOME/'artifacts/storage-consolidated-preview-1582428115634749512/preview.py'
SEALED='8c94a219bc162e4c651d096c7a8eab7f212ca54a974a56ea57cac28b0784f6b1'
NATIVE_SHA='21f074a88fe72f5421c7b0b378405b16a29cf6982006491f8aebdb3e9ed9e47a'
AUTH='1585048129915322539'
ZONE=ZoneInfo('America/New_York')
GIB=2**30

def load(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write_new(path,data):
    with path.open('x') as f:
        f.write(json.dumps(data,indent=2,ensure_ascii=False)+'\n'); f.flush(); os.fsync(f.fileno())
    if load(path)!=data: raise RuntimeError('RECEIPT_READBACK')

def summarize_gam(result):
    if result['status']!='preview' or any(result[k]!=0 for k in ('deletions','remote_writes','scheduler_changes','production_financial_writes')) or result['removed']:
        raise ValueError('GAM_NOT_PREVIEW')
    rows=result['rows']; cand=[x for x in rows if x['reason']=='ELIGIBLE_LOCAL_COPY']
    if len({r['run'] for r in rows})!=len(rows) or len(cand)!=result['candidate_count'] or len(rows)!=result['count'] or len(rows)-len(cand)!=result['preserved']:
        raise ValueError('GAM_COUNTS')
    ids=set()
    for row in cand:
        f=row['fingerprint']; p=Path(row['path']); s=p.lstat()
        data={k:getattr(s,'st_'+k) for k in ('dev','ino','mode','uid','gid','size','mtime_ns','ctime_ns','nlink')}
        if not re.fullmatch(r'\d{8}T\d{6}-\d{4}',row['run']) or p!=REPO/'apps/finance-system/private/gam-email-runs'/row['run']/'mgs_finance-before.dump' or p.resolve()!=p or not stat.S_ISREG(s.st_mode) or f!=data or s.st_nlink!=1 or row['size']!=s.st_size or row['allocated']!=s.st_blocks*512 or (s.st_dev,s.st_ino) in ids:
            raise RuntimeError('GAM_LOCAL_DRIFT')
        ids.add((s.st_dev,s.st_ino))
        if row['complete'] is not True or not re.fullmatch('[a-f0-9]{64}',row['sha256']) or result['remote_proof'].get(row['remote'],{}).get('ok') is not True:
            raise RuntimeError('GAM_RECOVERY_NOT_PROVEN')
    return {'state':'preview','copies':len(rows),'candidates':len(cand),'candidate_allocated_bytes':sum(x['allocated'] for x in cand),'runs':[x['run'] for x in cand],'preserved':result['preserved'],'hold_reasons':dict(Counter(x['reason'] for x in rows if x not in cand)),'remote_checks_passed':sum(x['ok'] is True for x in result['remote_proof'].values())}

def audit_gam(w):
    m=GAM/'activation-manifest-v3.json'; d=load(m)
    if sha(m)!=SEALED or d['activation_authorized'] is not False or any(sha(Path(x['candidate']))!=x['after_sha256'] for x in d['files']): raise RuntimeError('GAM_SEAL_DRIFT')
    target=w/'gam-preview.json'; cmd=['/usr/bin/python3','-B',str(GAM/'candidate/finance-gam-storage-run.py'),'--preview','--policy',str(GAM/'candidate/gam-storage-policy.json'),'--output',str(target)]
    runs=[]
    for i in range(2):
        try:
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=65); e=json.loads(p.stdout); state=e.get('status','unknown'); code=e.get('error_code',state)
            if p.returncode==0 and state=='preview' and target.is_file():
                obj=summarize_gam(load(target)); return obj|{'preview_sha256':sha(target),'attempts':i+1}
            code=code if isinstance(code,str) and re.fullmatch('[A-Za-z0-9_]{1,80}',code) else 'INVALID_ENVELOPE'
            runs.append(code)
            if code=='PRODUCER_NOT_HEALTHY' or target.exists(): break
        except subprocess.TimeoutExpired: runs.append('TIMEOUT')
        except (ValueError,RuntimeError,FileNotFoundError):
            runs.append('PREVIEW_EVIDENCE_NOT_VERIFIED')
            if target.exists(): break
        if i==0: time.sleep(4)
    return {'state':'held','errors':runs,'candidates':None}

def observations():
    if sha(NATIVE)!=NATIVE_SHA: raise RuntimeError('NATIVE_READER_DRIFT')
    m=runpy.run_path(str(NATIVE)); out={}
    fs={'Meta':lambda: m['with_native_lock'](m['D']/'meta-manual-payments/writer.lock',m['meta']),'Financeiro QA':m['finance'],'Atena':m['atena']}
    for name,fn in fs.items():
        for attempt in range(2):
            try:
                d=fn()
                if d.get('eligible_now')==0: out[name]=d; break
            except (OSError,RuntimeError,AssertionError,ValueError,KeyError): pass
            if attempt==0: time.sleep(1)
        else: out[name]={'state':'proof_not_verified','eligible_now':None}
    return out

def storage():
    s=os.statvfs('/'); used=(s.f_blocks-s.f_bfree)*s.f_frsize; avail=s.f_bavail*s.f_frsize
    b=load(REPO/'data/mgs-offsite-backup-state.json')['last_success']; req=None
    with (REPO/'logs/mgs-offsite-backup.jsonl').open('rb') as f:
        f.seek(max(0,os.fstat(f.fileno()).st_size-65536)); raw=f.read()
    for line in reversed(raw.splitlines()):
        try: r=json.loads(line)
        except ValueError: continue
        if r.get('mode')=='full' and r.get('event')=='backup_success': break
        if r.get('mode')=='full' and r.get('event')=='backup_failure':
            match=re.search(r'estimated_required_bytes=(\d+)',str(r.get('error','')))
            if match: req=int(match[1]); break
    return {'available_bytes':avail,'used_pct':(100*used+used+avail-1)//(used+avail),'full_required_bytes_at_last_space_failure':req,'last_full':b.get('full',{}).get('created_at_utc'),'last_quick':b.get('quick',{}).get('created_at_utc')}

def gib(n): return (f'{n/GIB:.2f}').replace('.',',')
def describe(report):
    g=report['GAM']; o=report['other']; v=report['disk']; key=report['audit_id']; date=key[:10].split('-'); stamp='/'.join(date[::-1]); n=g.get('candidates')
    lines=[f'**Auditoria da VPS — {stamp}**', f'Disco: **{v["used_pct"]}%**, com **{gib(v["available_bytes"])} GiB livres**.']
    if n:
        dates=', '.join(f'{r[6:8]}/{r[4:6]}' for r in g['runs']); lines.append(f'**GAM:** {n} de {g["copies"]} cópias locais elegíveis, **{gib(g["candidate_allocated_bytes"])} GiB** potenciais ({dates}). As réplicas remotas correspondentes foram verificadas e o backup de recuperação atual ficou fora do lote.')
    elif n==0: lines.append(f'**GAM:** nenhuma das {g["copies"]} cópias verificadas foi liberada para proposta.')
    else: lines.append('**GAM:** leitura não comprovada; nenhum lote proposto para essa frente.')
    for name,d in o.items():
        if d.get('eligible_now') is None: line='leitura não comprovada; preservado.'
        elif name=='Financeiro QA': line=f'{d["held"]} ambientes preservados.'
        elif name=='Meta': line='nenhuma retentativa com descarte comprovado.'
        else: line='nenhum clone novo elegível.'
        lines.append(f'**{name}:** {line}')
    need=v['full_required_bytes_at_last_space_failure']; possible=g.get('candidate_allocated_bytes',0)
    if need and v['available_bytes']<need:
        suffix=' O lote acima não cobre a diferença.' if n and v['available_bytes']+possible<need else ''
        lines.append(f'O backup completo exigiu **{gib(need)} GiB** no último bloqueio por espaço.{suffix}')
    lines.append(f'Nenhum arquivo apagado. Lote de auditoria: `{key}`.'+(f' Confirma excluir **somente as {n} cópias locais GAM desse lote**, após revalidação?' if n else ' Nenhuma exclusão para aprovar.'))
    return '\n\n'.join(lines)

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--json',action='store_true',help='emit an audit summary instead of Discord text'); args=ap.parse_args()
    os.umask(0o077); ROOT.mkdir(mode=0o700,exist_ok=True)
    with (ROOT/'audit.lock').open('a') as lease:
        try: fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print('Já há uma auditoria de limpeza em execução; nada foi apagado.'); return 0
        now=datetime.now(ZONE); key=now.strftime('%Y-%m-%d-%H%M%S-%f'); w=ROOT/key; w.mkdir(mode=0o700)
        try: gam=audit_gam(w)
        except (OSError,KeyError,ValueError,RuntimeError): gam={'state':'held','errors':['GAM_EVIDENCE_UNAVAILABLE'],'candidates':None}
        try: others=observations()
        except (OSError,KeyError,ValueError,RuntimeError): others={n:{'state':'proof_not_verified','eligible_now':None} for n in ('Meta','Financeiro QA','Atena')}
        report={'schema':1,'source_authority':AUTH,'audit_id':key,'at':now.isoformat(),'GAM':gam,'other':others,'disk':storage(),'scope':'read-only production; private audit receipts only','deletions':0,'deployment':False}
        p=w/'receipt.json'; write_new(p,report)
        print(json.dumps({'receipt':str(p),'receipt_sha256':sha(p),'report':report},ensure_ascii=False) if args.json else describe(report))
    return 0

if __name__=='__main__': raise SystemExit(main())
