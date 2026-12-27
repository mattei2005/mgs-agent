#!/usr/bin/env python3
"""Eggbev public single-article SMS. No plaintext lead or API secret in files/logs."""
import base64,ctypes,ctypes.util,fcntl,hashlib,json,os,re,select,subprocess,sys,time,urllib.error,urllib.request
from pathlib import Path
STATE=Path('/root/.hermes/profiles/zeus/state/eggbev-quiz-sms')
OP='/root/mgs-agent/scripts/mgs-op-with-service-account.sh'
BRIDGE='/var/lib/php/session/mgs-eggbev-quiz-sms/bridge.py'
HOST='https://api-app2.simpletexting.com/v2'
ORIGIN='https://eggbev.com'
SENDER='6144013508'
LINK='https://eggbev.com/rec-us-cc-bankamericard-card/'
TRACK_PREFIX='https://eggbev.com/s.php?k='
class SealedBox:
    def __init__(self, secret):
        self.lib=ctypes.CDLL(ctypes.util.find_library('sodium'))
        self.lib.crypto_scalarmult_base.argtypes=[ctypes.c_void_p,ctypes.c_char_p]
        self.lib.crypto_box_seal_open.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_ulonglong,ctypes.c_char_p,ctypes.c_char_p]
        if len(secret)!=32 or self.lib.sodium_init()<0:raise ValueError('queue key')
        public=ctypes.create_string_buffer(32)
        if self.lib.crypto_scalarmult_base(public,secret)!=0:raise ValueError('queue public key')
        self.public=public.raw; self.secret=secret
    def decrypt(self, cipher):
        if len(cipher)!=58:raise ValueError('ciphertext')
        plain=ctypes.create_string_buffer(10)
        if self.lib.crypto_box_seal_open(plain,cipher,len(cipher),self.public,self.secret)!=0:raise ValueError('ciphertext')
        return plain.raw
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def api(opener, token, path, payload=None):
    data=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(HOST+path,data=data,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','Accept':'application/json'})
    try:
        with opener.open(req,timeout=12) as resp:
            try: j=json.loads(resp.read(262144)); return resp.status,j
            except ValueError:return resp.status,{}
    except urllib.error.HTTPError as e:return e.code,{}
    except Exception:return 0,{}

def get_item(item):
    p=subprocess.run([OP,'item','get',item,'--vault','MGS Conteúdo','--format=json'],capture_output=True,timeout=20)
    if p.returncode:raise RuntimeError('1Password item unavailable')
    obj=json.loads(p.stdout)
    return obj,{x.get('label'):x.get('value') for x in obj['fields']}

def atomic(path,obj):
    stage=path.with_suffix('.tmp')
    with stage.open('w') as f:json.dump(obj,f); f.flush(); os.fsync(f.fileno())
    os.replace(stage,path)

def compose(template, link=LINK):
    if not isinstance(template,str) or len(template)>160 or template.count('{link}')!=1 or not template.startswith('Eggbev: ') or not re.search(r'\bReply STOP\b',template,re.I|re.ASCII) or re.search(r'https?://|www\.|[^\x20-\x7e]|`',template,re.I):
        raise ValueError('SMS template')
    text=template.replace('{link}',link)
    if len(text)+sum(c in '[]{}^~|\\' for c in text)>160:raise ValueError('SMS length')
    return text

DIRECT_ARTICLE = re.compile(r'https://eggbev\.com/rec-[a-z0-9]+(?:-[a-z0-9]+)*/?(?:\?utm_[a-z0-9_]+=[A-Za-z0-9._~%+\-]*(?:&utm_[a-z0-9_]+=[A-Za-z0-9._~%+\-]*)*)?(?:#[A-Za-z0-9_-]+)?', re.ASCII)

def deliver(box, cipher, token, opener, template, track_id=None, direct_url=None):
    try:
        if track_id is not None and not re.fullmatch('[0-9a-f]{32}',track_id):raise ValueError('tracking identifier')
        if direct_url is not None:
            if track_id is not None or not isinstance(direct_url,str) or len(direct_url)>1000 or not (direct_url=='https://card.eggbev.com/Check' or DIRECT_ARTICLE.fullmatch(direct_url)):
                raise ValueError('direct link')
        text=compose(template,direct_url if direct_url is not None else (TRACK_PREFIX+track_id if track_id else LINK))
        phone=box.decrypt(base64.b64decode(cipher,validate=True)).decode('ascii')
        if not re.fullmatch('[2-9][0-9]{2}[2-9][0-9]{6}',phone):raise ValueError('phone')
    except Exception:return 'not_sent',0,None
    # NANPA fiction-only range is always consumed locally; never presented to the provider.
    if re.fullmatch(r'[0-9]{3}55501[0-9]{2}',phone):return 'fixture',0,None
    code, body=api(opener,token,'/api/contacts/'+phone)
    if code==200:
        if not isinstance(body,dict) or body.get('subscriptionStatus')!='OPT_IN':return 'blocked',code,None
    elif code in (0,401,403,429) or 500<=code<=599:return 'retry_pre_send',code,None
    elif code!=404:return 'not_sent',code,None
    code, body=api(opener,token,'/api/messages',{'accountPhone':SENDER,'contactPhone':phone,'mode':'SINGLE_SMS_STRICTLY','text':text})
    pid=body.get('id') if isinstance(body,dict) else None
    if code==201 and isinstance(pid,str) and re.fullmatch('[a-zA-Z0-9_-]{1,80}',pid):return 'accepted',code,pid
    if code in {400,401,402,403,404,409,422,429}:return 'rejected',code,None
    return 'unknown',code,None

def open_bridge(get_item):
    _,f=get_item('vgor2cjdz5lvrkfulf26qmkoya')
    if f.get('username','zeus')!='zeus' or not f.get('password'):raise RuntimeError('SSH binding')
    rd,wr=os.pipe(); os.write(wr,(f['password']+'\n').encode()); os.close(wr)
    args=['sshpass','-d',str(rd),'ssh','-T','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile=/root/.ssh/known_hosts_mgs','-o','PreferredAuthentications=password','-o','PubkeyAuthentication=no','-o','ConnectTimeout=12','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=2','zeus@162.55.28.178','sudo -n -u runcloud /usr/bin/python3 -I '+BRIDGE]
    try:return subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,pass_fds=(rd,),bufsize=0)
    finally:os.close(rd)

def rpc(p,x):
    p.stdin.write((json.dumps(x)+'\n').encode())
    if not select.select([p.stdout],[],[],8)[0]:raise RuntimeError('queue timeout')
    data=json.loads(p.stdout.readline(4096))
    if not isinstance(data,dict) or data.get('error'):raise RuntimeError('queue error')
    return data

def main(probe=False):
    os.umask(0o077)
    opener=urllib.request.build_opener(NoRedirect())
    box=SealedBox((STATE/'queue.private').read_bytes())
    with (STATE/'worker.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        p=None; token=None; expires=0
        try:
            p=open_bridge(get_item)
            while True:
                now=int(time.time())
                if now>=expires:
                    obj,f=get_item('kpzrvvqci5ltpu33qmrs47dgeu'); token=f.get('credential')
                    assert obj['title'].casefold()=='api simpletexting' and token
                    code,result=api(opener,token,'/api/phones?page=0&size=50')
                    rows=result.get('content') if isinstance(result,dict) else None
                    def bound(row):
                        n=re.sub(r'\D','',str(row.get('number','')))
                        return n in (SENDER,'1'+SENDER)
                    assert code==200 and isinstance(rows,list) and result['totalElements']==len(rows) and result['totalPages']<=1 and sum(bound(r) for r in rows if isinstance(r,dict))==1, 'provider sender preflight'
                    expires=now+1800
                h=rpc(p,{'op':'tick'}); assert type(h.get('live')) is bool and type(h.get('pending')) is int and re.fullmatch('[a-f0-9]{64}',h['template_sha256']) and h.get('recovery_protocol')=='capture-v1'
                health={'observed_at':now,**h,'sender_verified':True,'worker_link_protocol':'direct-v1'}
                atomic(STATE/'health.json',health)
                if probe:print(json.dumps(health)); return 0
                if h['live'] and h['pending']:
                    t=rpc(p,{'op':'claim'})
                    if t.get('status')=='claimed':
                        template=t['template']; status,http,pid=deliver(box,t['cipher'],token,opener,template,t['id'] if t.get('tracked',False) else None,t.get('direct_url'))
                        if status=='retry_pre_send':
                            r=rpc(p,{'op':status,'id':t['id'],'http':http,'cipher':t['cipher']})
                            status=r['status'];assert status in ('queued','not_sent')
                        else:
                            r=rpc(p,{'op':'finish','id':t['id'],'status':status,'http':http,'provider_id':pid})
                            assert r['status']==status
                        atomic(STATE/'last-result.json',{'status':status,'http':http,'observed_at':int(time.time()),'template_sha256':hashlib.sha256(template.encode('ascii')).hexdigest()})
                        if http in (401,403,429):expires=0
                        continue
                time.sleep(3)
        finally:
            if p is not None:
                p.terminate()
                try:p.wait(3)
                except subprocess.TimeoutExpired:p.kill();p.wait()
if __name__=='__main__':
    try:raise SystemExit(main(sys.argv[1:]==['--probe']))
    except Exception as exc:
        print('Eggbev SMS worker unavailable: '+type(exc).__name__,file=sys.stderr);raise SystemExit(1)
