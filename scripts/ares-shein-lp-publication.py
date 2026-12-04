#!/usr/bin/env python3
"""Ares-only publish via an exact, authenticated Discord request. No arbitrary commands.

Check mode is read-only. The internal SSH credential is never returned or copied.
The process identity gate is an application control, not host root isolation.
"""
import argparse
import datetime
import fcntl
import hashlib
import html
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import unicodedata
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT/'data/ares/shein-lp-publication.json'
SNOWFLAKE = re.compile(r'[0-9]{17,20}\Z')
ROUTE = re.compile(r'/quiz/([a-z]{2})/(sh([123])(?:-[1-9][0-9]{0,2})?-(g[0-9]{3,6}))/\Z')
URL = re.compile(r'https?://[^\s<>]+', re.I)
VARIANT_SLUG = re.compile(r'sh[123]-[1-9][0-9]{0,2}-g[0-9]{3,6}\Z')
COPY_SUFFIX = re.compile(r'\n(?:Título|Titulo|Title): ([^\n]+)\n(?:Pergunta|Question): ([^\n]+)\Z',re.I)
EDIT_INTENT = re.compile(r'\b(?:titulo|title|pergunta|question|copy|texto[s]?|frase[s]?|troc\w*|alter\w*|mud\w*|substitu\w*|edit\w*|cta|disclaimer|rodape)\b')
COPY_FIELDS = (
    ('title', rb'(<title>)([^<]*)(</title>)'),
    ('question', rb'(<meta name="description" content=")([^"]*)(">)'),
    ('title', rb'(<h1 id="mgs-dq-title">)([^<]*)(</h1>)'),
    ('question', rb'(<p class="mgs-dq-question">)([^<]*)(</p>)'),
)

class Denied(Exception):
    pass

def need(ok, reason):
    if not ok:
        raise Denied(reason)

def validate_copy(title, question):
    for text in (title,question):
        need(0 < len(text) <= 150 and text.strip()==text and '  ' not in text and
             not re.search(r'[<>]|&(?:#\w+|[a-z][a-z0-9]+);|https?://|%[0-9a-f]{2}',text,re.I) and
             all(not unicodedata.category(c).startswith('C') and (c==' ' or not c.isspace()) for c in text),
             'invalid_copy_text')
    return {'title':title,'question':question}

def exact_pair(content, allowed, *, copy_allowed=False):
    suffix=COPY_SUFFIX.search(content)
    copy=None
    if suffix:
        need(copy_allowed,'copy_scope_not_active')
        copy=validate_copy(*suffix.groups())
        content=content[:suffix.start()]
    instruction = unicodedata.normalize('NFKD', URL.sub('',content).lower()).encode('ascii','ignore').decode()
    need(re.search(r'\b(cria(?:r)?|duplic\w*|copi\w*|public\w*)\b', instruction), 'explicit_duplicate_request_required')
    need(not re.search(r'\b(nao|not|sem\s+executar|exemplo|depois|amanha)\b', instruction), 'conditional_or_negative_request')
    need(not EDIT_INTENT.search(instruction), 'ambiguous_or_extra_edits')
    urls=URL.findall(content)
    need(len(urls)==2, 'exactly_two_urls_required')
    parsed=[]
    for url in urls:
        u=urlsplit(url); m=ROUTE.fullmatch(u.path)
        if m is None or u.scheme!='https' or u.netloc not in allowed or url!='https://'+u.netloc+u.path:
            raise Denied('url_not_exact_authorized_quiz')
        parsed.append((u.netloc,*m.groups()))
    (h,c,a,model,g),(h2,c2,b,m2,g2)=parsed
    need((h,c,model,g)==(h2,c2,m2,g2) and a!=b, 'source_destination_scope_mismatch')
    spec={'host':h,'country':c,'source':a,'destination':b,'model':model,'manager':g}
    if copy is not None:
        need(VARIANT_SLUG.fullmatch(b),'copy_requires_new_numbered_variant')
        spec['copy']=copy
    return spec, urls

def load_registry():
    cfg=json.loads(CONFIG.read_text())
    doc=(ROOT/'context/acquisition.md').read_text().split('### Propriedade e escopo das LPs SHEIN\n',1)[1].split('\n### ',1)[0]
    exact=set(re.findall(r'`([a-z0-9.-]+\.com)`',doc))
    need(cfg['schema_version']==1 and cfg['authority_message_id']=='1578425305310175315' and set(cfg['site_profiles'])==exact, 'ownership_snapshot_mismatch')
    need(cfg['owner_discord_id']=='344196393512075265' and cfg['guild_id']=='1185714635991679006', 'invalid_owner_or_guild')
    need(set(cfg['allowed_parent_channels'])=={'1496267442899521627','1508853425952133180'}, 'invalid_origin_channels')
    grant=cfg.get('variant_copy')
    if grant is not None:
        policy=(ROOT/'context/security-policies.md').read_text()
        need(grant['fields']==['title','question'] and 'discord:'+grant['authority_thread_id']+'#'+grant['authority_message_id'] in policy,
             'copy_scope_authority_not_verified')
    return cfg

def discord_reader():
    sp=importlib.util.spec_from_file_location('poster',ROOT/'scripts/discord-bot-post.py')
    if sp is None or sp.loader is None:
        raise Denied('authorization_reader_unavailable')
    mod=importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
    mod.load_env(mod.DEFAULT_ENV)
    token=os.environ.get('DISCORD_BOT_TOKEN')
    if not token:
        raise Denied('authorization_reader_unavailable')
    def get(path):
        req=urllib.request.Request('https://discord.com/api/v10'+path,headers={'Authorization':'Bot '+token,'User-Agent':'MGS-Zeus/1.0'})
        with urllib.request.urlopen(req,timeout=12) as response:
            return json.load(response)
    return get

def authority(cfg, thread, message, get):
    need(SNOWFLAKE.fullmatch(thread) and SNOWFLAKE.fullmatch(message), 'invalid_discord_ids')
    channel=get('/channels/'+thread)
    need(channel.get('guild_id')==cfg['guild_id'] and channel.get('id')==thread and channel.get('parent_id') in cfg['allowed_parent_channels'] and channel.get('type') in (11,12), 'unapproved_thread')
    m=get('/channels/'+thread+'/messages/'+message)
    author=m.get('author',{})
    # No transfer of Meta/Campaign Ops manager authority to WordPress publishing.
    need(m.get('id')==message and m.get('channel_id')==thread and author.get('id')==cfg['owner_discord_id'] and not author.get('bot') and not m.get('webhook_id'), 'requester_not_authorized_for_wordpress')
    content=m.get('content',''); grant=cfg.get('variant_copy')
    pinned=(grant or {}).get('recovery',{}).get(message)
    if pinned:
        need(thread==grant['authority_thread_id'] and hashlib.sha256(content.encode()).hexdigest()==pinned['original_content_sha256'], 'pinned_copy_request_changed')
        need(URL.findall(content)==[pinned['destination']] and all(pinned[f] in content.splitlines() for f in ('title','question')),'pinned_copy_literals_mismatch')
        authorized=get('/channels/'+thread+'/messages/'+grant['authority_message_id'])
        need(authorized.get('channel_id')==thread and authorized.get('id')==grant['authority_message_id'] and
             authorized.get('author',{}).get('id')==cfg['owner_discord_id'] and not authorized['author'].get('bot') and not authorized.get('webhook_id'), 'pinned_copy_confirmation_invalid')
        content=f"Cria nova variante\n{pinned['source']}\n{pinned['destination']}\nTítulo: {pinned['title']}\nPergunta: {pinned['question']}"
    spec,urls=exact_pair(content,cfg['site_profiles'],copy_allowed=bool(grant))
    original = message
    replay = cfg.get('request_replays', {}).get(message)
    if replay:
        need('copy' not in spec, 'copy_cannot_use_legacy_clone_replay')
        original = replay['original_message_id']
        need(replay['thread_id']==thread and original!=message and SNOWFLAKE.fullmatch(original), 'request_replay_scope_mismatch')
        saved=get('/channels/'+thread+'/messages/'+original)
        signer=saved.get('author', {})
        need(saved.get('id')==original and saved.get('channel_id')==thread and signer.get('id')==cfg['owner_discord_id'] and not signer.get('bot') and not saved.get('webhook_id'), 'original_request_no_longer_valid')
        need(exact_pair(saved.get('content',''),cfg['site_profiles'])==(spec,urls), 'request_replay_destination_mismatch')
    anchor='|'.join((cfg['guild_id'],thread,original,*urls))
    if 'copy' in spec:
        anchor+='|'+json.dumps(spec['copy'],sort_keys=True,ensure_ascii=False,separators=(',',':'))
    spec['request_id']=hashlib.sha256(anchor.encode()).hexdigest()[:24]
    profile=cfg['profiles'][cfg['site_profiles'][spec['host']]]
    need((profile['node'],profile['address']) in {('01','162.55.28.178'),('03','46.4.95.117')} and re.fullmatch(r'[0-9a-f]{64}',profile['sha256']), 'unrecognized_ssh_route')
    spec.update(version=profile['version'],baseline_class_sha256=profile['sha256'])
    return spec,urls,profile

def remote(mode,spec,profile):
    ip,node=profile['address'],profile['node']
    op=subprocess.run([str(ROOT/'scripts/mgs-op-with-service-account.sh'),'item','get',f'Runcloud Server {node} - {ip}- zeus Acesso','--vault','MGS Conteúdo','--format','json'],capture_output=True,text=True,timeout=25)
    need(op.returncode==0,'internal_transport_credential_unavailable')
    value=next(f['value'] for f in json.loads(op.stdout)['fields'] if f.get('label')=='password' and f.get('value'))
    need('\n' not in value and len(value)<1024,'internal_credential_format')
    rfd,wfd=os.pipe()
    with os.fdopen(wfd,'wb') as secret: secret.write(value.encode()+b'\n')
    try:
        script=(ROOT/'scripts/shein-lp-scoped-worker.py').read_text()
        p=subprocess.run(['sshpass','-d',str(rfd),'ssh','-F','/dev/null','-o','PreferredAuthentications=password','-o','PubkeyAuthentication=no','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile=/root/.ssh/known_hosts_mgs','-o','ConnectTimeout=12','zeus@'+ip,'sudo -n /usr/bin/python3 -c '+shlex.quote(script)],input=json.dumps({'mode':mode,'request':spec,'php':(ROOT/'scripts/shein-lp-scoped-wordpress.php').read_text()}),pass_fds=(rfd,),capture_output=True,text=True,timeout=110)
    finally:
        os.close(rfd)
    try: response=json.loads(p.stdout)
    except ValueError: raise Denied('ssh_transport_failed_reconcile_before_retry') from None
    need(p.returncode==0,response.get('code','worker_no_readback'))
    return response

def normalize_public_variant(body):
    body=body.replace(b'\r\n',b'\n')
    match=re.search(rb'<!-- MGS Direct Quiz static;[^>]+ -->',body[:600])
    if match:
        body=body.replace(match.group(0),b'',1)
    body=re.sub(rb'<script\b[^>]*\bsrc=[\x22\x27]https://static\.cloudflareinsights\.com/beacon[^\x22\x27]*[\x22\x27][^>]*>\s*</script>\s*',b'',body,flags=re.I)
    # A legacy static renderer added U+200B to display copy. Normalize only
    # those four fields; URL, tracking, tags and script bytes remain strict.
    formatting=rb'&#8203;|&#x200b;|&ZeroWidthSpace;|\xe2\x80\x8b'
    fields=rb'<title>[^<]*</title>|<meta name="description" content="[^"]*">|<h1 id="mgs-dq-title">[^<]*</h1>|<p class="mgs-dq-question">[^<]*</p>'
    return re.sub(fields,lambda field:re.sub(formatting,b'',field.group(0),flags=re.I),body).strip()


def copy_proof(body, model, expected=None):
    raw=body
    for key, pattern in COPY_FIELDS[:3 if model=='3' else 4]:
        matches=list(re.finditer(pattern,raw))
        need(len(matches)==1,'public_copy_fields_missing_or_ambiguous')
        if expected is not None:
            actual=html.unescape(matches[0][2].decode('utf-8'))
            need(actual==expected[key],'public_copy_fields_differ')
        raw=re.sub(pattern,rb'\1\3',raw)
    return hashlib.sha256(normalize_public_variant(body)).hexdigest(), hashlib.sha256(normalize_public_variant(raw)).hexdigest()


def public(url, model=None, expected=None):
    p=subprocess.run(['curl','--silent','--show-error','--max-time','15','--compressed','--user-agent','Mozilla/5.0','--write-out','\n%{http_code}',url],capture_output=True,timeout=18)
    need(p.returncode==0 and len(p.stdout)<1_000_000,'public_probe_failed')
    body,status=p.stdout.rsplit(b'\n',1)
    marker=b'MGS Direct Quiz static' in body[:600]
    if marker and status==b'200' and model is not None:
        full, shape=copy_proof(body,model,expected)
        return int(status),marker,full,shape
    return int(status),marker,hashlib.sha256(normalize_public_variant(body)).hexdigest()

def audit(payload):
    payload=dict(payload,event='ares_shein_lp_publication',agent='ares',ts=datetime.datetime.now(datetime.timezone.utc).isoformat())
    with (ROOT/'logs/events-audit.jsonl').open('a+',encoding='utf-8') as f:
        fcntl.flock(f,fcntl.LOCK_EX); f.seek(0,os.SEEK_END); pos=f.tell(); f.write(json.dumps(payload,ensure_ascii=False)+'\n'); f.flush(); os.fsync(f.fileno()); f.seek(pos)
        need(json.loads(f.readline())==payload,'audit_readback_mismatch')

def ares_runtime_owns(proc=Path('/proc'), pid=None):
    """Verify the real gateway owner for terminal foreground scopes, not env labels."""
    pid=os.getpid() if pid is None else pid
    try:
        groups=(proc/str(pid)/'cgroup').read_text().splitlines()
        if any(re.search(r':/system\.slice/ares-gateway\.service(?:/|$)',g) for g in groups):
            return True
        # Hermes moves foreground terminal children to a transient user scope.
        # Its basename carries the launching gateway PID, which MUST be a live ancestor.
        pattern=r':/user\.slice/user-0\.slice/user@0\.service/app\.slice/hermes-fg-([1-9][0-9]*)-[0-9a-f]{8}\.scope$'
        matches=[m for g in groups if (m:=re.search(pattern,g))]
        if len(matches)!=1:
            return False
        expected=int(matches[0].group(1))
        for _ in range(12):
            current=proc/str(pid)
            if pid==expected:
                return ((current/'comm').read_text().strip()=='hermes' and
                        any(re.search(r':/system\.slice/ares-gateway\.service$',g) for g in (current/'cgroup').read_text().splitlines()))
            status=(current/'status').read_text().splitlines()
            pid=int(next(row.split()[1] for row in status if row.startswith('PPid:')))
            if pid<2:
                return False
    except (OSError, ValueError, StopIteration, IndexError):
        return False
    return False

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('mode',choices=('check','publish')); ap.add_argument('--thread',required=True); ap.add_argument('--message',required=True); args=ap.parse_args()
    spec=None
    try:
        cfg=load_registry()
        need(cfg['state']=='active','publication_gate_not_active')
        if args.mode=='publish':
            need(ares_runtime_owns(),'exclusive_ares_runtime_required')
        spec,urls,profile=authority(cfg,args.thread,args.message,discord_reader())
        overrides=spec.get('copy'); model=spec['model'] if overrides else None
        before=public(urls[0],model); target=public(urls[1]); need(before[:2]==(200,True),'public_source_not_active_quiz')
        base=remote('check',spec,profile)
        if base['state']=='ready': need(target[0]==404,'public_destination_not_free')
        else: need(base['state']=='already_published','unknown_remote_state')
        if args.mode=='check':
            print(json.dumps({'agent':'ares','allowed':True,'mode':'check','request':spec['request_id'],'source':urls[0],'destination':urls[1],'public_status':[before[0],target[0]],'wordpress':base,'write_performed':False})); return
        done=remote('publish',spec,profile) if base['state']=='ready' else base
        state=remote('check',spec,profile)
        need(state['state']=='already_published' and done['id']==state['id'] and base['source_sha256']==state['source_sha256'],'origin_readback_failed_no_replay')
        after=public(urls[0],model); copy=public(urls[1],model,overrides); parity=copy[3:]==before[3:] if overrides else copy[2]==before[2]
        valid=after==before and copy[:2]==(200,True) and parity
        out={'state':'published_verified' if valid else 'origin_committed_public_verification_pending','request':spec['request_id'],'thread_id':args.thread,'request_message_id':args.message,'source':urls[0],'destination':urls[1],'public_status':[after[0],copy[0]],'public_content_equal':copy[2]==before[2],'origin':done}
        if overrides: out.update(public_structure_equal_outside_copy=parity,public_copy_verified=valid)
        audit(out); print(json.dumps(out)); raise SystemExit(0 if valid else 4)
    except (Denied, ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
        code=str(e) if isinstance(e,Denied) else type(e).__name__
        if spec and args.mode=='publish': audit({'state':'blocked_reconcile','request':spec['request_id'],'thread_id':args.thread,'request_message_id':args.message,'code':code})
        print(json.dumps({'agent':'ares','allowed':False,'state':'blocked','code':code})); raise SystemExit(2)
if __name__=='__main__': main()
