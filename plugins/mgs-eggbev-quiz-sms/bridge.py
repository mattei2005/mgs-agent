#!/usr/bin/env python3
"""Remote spool RPC over the existing authenticated, host-key-pinned SSH channel."""
import contextlib,hashlib,json,os,re,sqlite3,sys,time
from pathlib import Path
STATE=Path('/var/lib/php/session/mgs-eggbev-quiz-sms')
SCHEMA="""CREATE TABLE queue(id TEXT PRIMARY KEY, created INTEGER NOT NULL, phone_hash TEXT NOT NULL,
ip_hash TEXT NOT NULL, cipher TEXT, status TEXT NOT NULL, consent TEXT NOT NULL, claimed INTEGER,
finished INTEGER, http INTEGER, provider_id TEXT, request_id TEXT, due INTEGER, template TEXT, clicked_at INTEGER, destination TEXT,
direct_link INTEGER NOT NULL DEFAULT 0 CHECK (direct_link IN (0,1)), retry_at INTEGER, retry_count INTEGER NOT NULL DEFAULT 0);
CREATE INDEX by_phone ON queue(phone_hash,created);
CREATE INDEX by_time ON queue(created);
CREATE INDEX by_status ON queue(status,created);
CREATE UNIQUE INDEX by_request_id ON queue(request_id);
CREATE INDEX by_due ON queue(status,due);"""
FINAL={'accepted','rejected','unknown','not_sent','blocked','fixture','expired'}
RETRY_DELAYS=(20,60,180)
MAX_LATE_SECONDS=3600
def pre_send_retryable(code):
    return type(code) is int and (code in (0,401,403,429) or 500<=code<=599)
def template_at(state):
    path=state/'spool'/'settings.json'
    if path.is_file():
        if path.is_symlink():raise ValueError('settings path')
        with path.open('rb') as stream:cfg=json.loads(stream.read(1024))
        data=cfg['message']
        if not isinstance(data,str) or not 0<len(data)<=160 or not data.isascii():raise ValueError('template')
        return data
    path=state/'spool'/'template.txt'
    if path.is_symlink():raise ValueError('template path')
    with path.open('rb') as stream:data=stream.read(161)
    if not 0<len(data)<=160:raise ValueError('template size')
    return data.decode('ascii')
def rpc(x, db, now, state=STATE):
    op=x.get('op')
    if op=='tick':
        with db:
            db.execute('BEGIN IMMEDIATE')
            db.execute("UPDATE queue SET status='expired',cipher=NULL,finished=? WHERE status='queued' AND COALESCE(due,created)<?",(now,now-MAX_LATE_SECONDS))
            db.execute("UPDATE queue SET status='unknown',cipher=NULL,finished=? WHERE status='claimed' AND claimed<?",(now,now-120))
            db.execute("DELETE FROM queue WHERE finished<?",(now-90*86400,))
            pending=db.execute("SELECT COUNT(*) FROM queue WHERE status='queued' AND COALESCE(due,created)<=? AND (retry_at IS NULL OR retry_at<=?)",(now,now)).fetchone()[0]
        digest=hashlib.sha256(template_at(state).encode('ascii')).hexdigest()
        (state/'spool'/'heartbeat').touch(mode=0o640)
        return {'pending':pending,'live':(state/'live').is_file(),'template_sha256':digest,'link_protocol':'direct-v1','recovery_protocol':'capture-v1'}
    if op=='claim':
        if not (state/'live').is_file(): return {'status':'idle'}
        with db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute("SELECT id,cipher,template,destination,direct_link FROM queue WHERE status='queued' AND COALESCE(due,created) BETWEEN ? AND ? AND (retry_at IS NULL OR retry_at<=?) ORDER BY COALESCE(retry_at,due,created),created,id LIMIT 1",(now-MAX_LATE_SECONDS,now,now)).fetchone()
            if row is None:return {'status':'idle'}
            template=row[2] if row[2] is not None else template_at(state)
            assert db.execute("UPDATE queue SET status='claimed',claimed=?,cipher=NULL WHERE id=? AND status='queued'",(now,row[0])).rowcount==1
        direct=row[4]==1
        result={'status':'claimed','id':row[0],'cipher':row[1],'template':template,'tracked':row[2] is not None and not direct}
        if direct:result['direct_url']=row[3] if isinstance(row[3],str) else ''
        return result
    if op=='retry_pre_send':
        assert re.fullmatch('[a-f0-9]{32}',x['id']) and pre_send_retryable(x['http']) and re.fullmatch('[A-Za-z0-9+/]{78}==',x['cipher'])
        with db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute("SELECT retry_count,COALESCE(due,created) FROM queue WHERE id=? AND status='claimed'",(x['id'],)).fetchone()
            assert row is not None
            tries,due=row
            if tries<len(RETRY_DELAYS) and now+RETRY_DELAYS[tries]<=due+MAX_LATE_SECONDS:
                db.execute("UPDATE queue SET status='queued',claimed=NULL,cipher=?,retry_at=?,retry_count=retry_count+1,http=? WHERE id=?",(x['cipher'],now+RETRY_DELAYS[tries],x['http'],x['id']))
                return {'status':'queued'}
            db.execute("UPDATE queue SET status='not_sent',finished=?,http=? WHERE id=?",(now,x['http'],x['id']))
            return {'status':'not_sent'}
    if op=='finish':
        assert re.fullmatch('[a-f0-9]{32}',x['id']) and x['status'] in FINAL
        code=x['http']; pid=x.get('provider_id'); assert type(code) is int and 0<=code<=599
        assert pid is None or (x['status']=='accepted' and re.fullmatch('[a-zA-Z0-9_-]{1,80}',pid))
        with db:
            assert db.execute("UPDATE queue SET status=?,finished=?,http=?,provider_id=? WHERE id=? AND status='claimed'",(x['status'],now,code,pid,x['id'])).rowcount==1
        return {'status':x['status']}
    raise ValueError('unsupported')

def main():
    os.umask(0o027)
    with contextlib.closing(sqlite3.connect(STATE/'spool'/'queue.sqlite',timeout=3)) as db:
        for raw in sys.stdin:
            try:
                if len(raw)>2048: raise ValueError('oversize')
                print(json.dumps(rpc(json.loads(raw),db,int(time.time()))),flush=True)
            except Exception:
                print('{"error":"queue"}',flush=True)
                return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
