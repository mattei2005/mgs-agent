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

def batch_request(content, allowed):
    clean=re.sub(r'^\s*<@!?1508864261504630925>\s*','',content).strip()
    urls=URL.findall(clean)
    if len(urls)!=1 or not re.search(r'\bg00[1-6]\b',URL.sub('',clean),re.I):
        return None
    exemplar=urls[0]; u=urlsplit(exemplar); route=ROUTE.fullmatch(u.path)
    if route is None or u.netloc not in allowed or exemplar!='https://'+u.netloc+u.path:
        raise Denied('invalid_batch_reference')
    country,slug,model,manager=route.groups()
    need(VARIANT_SLUG.fullmatch(slug) and re.fullmatch(r'g00[1-6]',manager),'batch_requires_numbered_reference')
    words=unicodedata.normalize('NFKD',URL.sub('',clean).lower()).encode('ascii','ignore').decode()
    words=' '.join(words.split())
    phrase=r'(?:faz|faca|cria|crie|criar|replica|replique|duplica|duplique|publica|publique)(?: (?:essa|esta|a mesma|uma variante|uma versao|a variante|as variantes|em lote))* (?:para|pra) (?:todos os gestores[, :]*|os gestores[, :]*|gestores[, :]*|o intervalo[, :]*)?\s*'
    interval=re.fullmatch(phrase+r'(g00[1-6])\s*(?:ate\s+(?:o\s+)?|a\s+|-\s*)(g00[1-6])[.!]?',words)
    group=re.fullmatch(phrase+r'(g00[1-6](?:(?:,\s*|\s+e\s+)g00[1-6])+)[.!]?',words)
    if interval:
        lo,hi=(int(x[1:]) for x in interval.groups())
        managers=[f'g{i:03d}' for i in range(lo,hi+1)]
    elif group:
        managers=re.findall(r'g00[1-6]',group[1])
    else:
        raise Denied('invalid_batch_manager_instruction')
    need(2<=len(managers)<=5 and len(set(managers))==len(managers) and manager not in managers,'invalid_batch_manager_set')
    base=f'https://{u.netloc}/quiz/{country}/'
    items=[(f'{base}sh{model}-{g}/',f'{base}{slug.rsplit("-",1)[0]}-{g}/') for g in managers]
    return {'reference':exemplar,'model':model,'managers':managers,'items':items}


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
    batch=cfg.get('variant_batch')
    if batch is not None:
        policy=(ROOT/'context/security-policies.md').read_text()
        need(grant and batch=={'authority_thread_id':'1576793090860126259','authority_message_id':'1578483847627276319','mode':'copy_reference_title_question'} and 'discord:'+batch['authority_thread_id']+'#'+batch['authority_message_id'] in policy,'batch_scope_authority_not_verified')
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

def authority(cfg, thread, message, get, *, publish=False):
    need(SNOWFLAKE.fullmatch(thread) and SNOWFLAKE.fullmatch(message), 'invalid_discord_ids')
    channel=get('/channels/'+thread)
    need(channel.get('guild_id')==cfg['guild_id'] and channel.get('id')==thread and channel.get('parent_id') in cfg['allowed_parent_channels'] and channel.get('type') in (11,12), 'unapproved_thread')
    m=get('/channels/'+thread+'/messages/'+message)
    author=m.get('author',{})
    # No transfer of Meta/Campaign Ops manager authority to WordPress publishing.
    need(m.get('id')==message and m.get('channel_id')==thread and author.get('id')==cfg['owner_discord_id'] and not author.get('bot') and not m.get('webhook_id'), 'requester_not_authorized_for_wordpress')
    content=m.get('content',''); grant=cfg.get('variant_copy')
    batch=batch_request(content,cfg['site_profiles']) if cfg.get('variant_batch') else None
    if batch is not None:
        gate=cfg['variant_batch']
        batch['historical_read_only']=int(message)<=int(gate['authority_message_id'])
        need(not publish or not batch['historical_read_only'],'batch_requires_new_human_request')
        anchor='|'.join((cfg['guild_id'],thread,message,batch['reference'],*batch['managers']))
        batch['request_id']=hashlib.sha256(anchor.encode()).hexdigest()[:24]
        return batch,None,profile_for(cfg,urlsplit(batch['reference']).netloc)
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
    profile=profile_for(cfg,spec['host'])
    spec.update(version=profile['version'],baseline_class_sha256=profile['sha256'])
    return spec,urls,profile


def profile_for(cfg,host):
    profile=cfg['profiles'][cfg['site_profiles'][host]]
    need((profile['node'],profile['address']) in {('01','162.55.28.178'),('03','46.4.95.117')} and re.fullmatch(r'[0-9a-f]{64}',profile['sha256']), 'unrecognized_ssh_route')
    return profile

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


def public_response(url):
    p=subprocess.run(['curl','--silent','--show-error','--max-time','15','--compressed','--user-agent','Mozilla/5.0','--write-out','\n%{http_code}',url],capture_output=True,timeout=18)
    need(p.returncode==0 and len(p.stdout)<1_000_000,'public_probe_failed')
    body,status=p.stdout.rsplit(b'\n',1)
    return status, body, b'MGS Direct Quiz static' in body[:600]


def reference_copy(url,model):
    status,body,marker=public_response(url)
    need(status==b'200' and marker,'batch_reference_not_active_quiz')
    observed={}
    for key, pattern in COPY_FIELDS[:3 if model=='3' else 4]:
        values=re.findall(pattern,body)
        need(len(values)==1,'batch_reference_fields_missing_or_ambiguous')
        value=html.unescape(values[0][1].decode('utf-8'))
        need(observed.setdefault(key,value)==value,'batch_reference_fields_disagree')
    return validate_copy(observed['title'],observed['question']),hashlib.sha256(normalize_public_variant(body)).hexdigest()


def public(url, model=None, expected=None):
    status,body,marker=public_response(url)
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

def inspect_batch(batch,profile):
    fields,fingerprint=reference_copy(batch['reference'],batch['model'])
    rows=[]
    for manager,(source,target) in zip(batch['managers'],batch['items'],strict=True):
        spec,_=exact_pair(f"Cria nova variante\n{source}\n{target}\nTítulo: {fields['title']}\nPergunta: {fields['question']}",{urlsplit(source).netloc},copy_allowed=True)
        anchor='|'.join((batch['request_id'],manager,source,target,json.dumps(fields,sort_keys=True,ensure_ascii=False)))
        spec.update(request_id=hashlib.sha256(anchor.encode()).hexdigest()[:24],version=profile['version'],baseline_class_sha256=profile['sha256'])
        before=public(source,batch['model']); status=public(target)[0]
        need(before[:2]==(200,True),'batch_source_not_active_quiz:'+manager)
        origin=remote('check',spec,profile)
        if origin['state']=='ready':
            need(status==404 and origin.get('copy_preview_verified'),'batch_preview_not_ready:'+manager)
        else:
            need(origin['state']=='already_published' and status==200 and public(target,batch['model'],fields)[3:]==before[3:],'batch_existing_variant_differs:'+manager)
        rows.append({'manager':manager,'source':source,'destination':target,'wordpress':origin,'public_status':[200,status],'before':before,'spec':spec})
    return fields,fingerprint,rows


def run_batch(batch,profile,args):
    need(args.mode=='check' or not batch['historical_read_only'],'batch_requires_new_human_request')
    fields,fingerprint,rows=inspect_batch(batch,profile)
    results=[{k:v for k,v in row.items() if k not in ('before','spec')} for row in rows]
    out={'agent':'ares','allowed':True,'batch':True,'mode':args.mode,'request':batch['request_id'],'reference':batch['reference'],'thread_id':args.thread,'request_message_id':args.message,'historical_read_only':batch['historical_read_only'],'count':len(results),'items':results,'write_performed':False}
    if args.mode=='check':
        return out | {'state':'ready' if any(r['wordpress']['state']=='ready' for r in results) else 'already_published'},0
    for row,result in zip(rows,results,strict=True):
        try:
            need(reference_copy(batch['reference'],batch['model'])==(fields,fingerprint),'batch_reference_changed')
            base=row['wordpress']; spec=row['spec']
            if base['state']=='ready':
                fresh=remote('check',spec,profile)
                need(fresh['state']=='ready' and fresh.get('copy_preview_verified') and fresh['source_sha256']==base['source_sha256'] and fresh['source_config_sha256']==base['source_config_sha256'] and public(row['destination'])[0]==404,'batch_item_changed_since_preview')
                result['write_attempted']=True
                done=remote('publish',spec,profile)
                out['write_performed']|=bool(done.get('write_performed'))
            else:
                done=base
            state=remote('check',spec,profile)
            after=public(row['source'],batch['model']); target=public(row['destination'],batch['model'],fields)
            need(state['state']=='already_published' and done['id']==state['id'] and base['source_sha256']==state['source_sha256'] and after==row['before'] and target[:2]==(200,True) and target[3:]==after[3:],'batch_item_readback_failed')
            result.update(state='published_verified' if done.get('write_performed') else 'already_published_verified',wordpress=state,public_status=[200,200])
            audit({'state':result['state'],'request':spec['request_id'],'batch_request':batch['request_id'],'thread_id':args.thread,'request_message_id':args.message,'destination':row['destination'],'origin':done})
        except (Denied,ValueError,KeyError,IndexError,OSError,subprocess.SubprocessError) as e:
            result.update(state='needs_reconciliation' if result.get('write_attempted') else 'blocked',code=str(e) if isinstance(e,Denied) else type(e).__name__)
            for pending in results:
                pending.setdefault('state','not_attempted')
            out['state']='batch_incomplete_reconcile_before_retry'
            out['write_outcome_uncertain']=any(r['state']=='needs_reconciliation' for r in results)
            audit(out); return out,4
    out['state']='batch_verified'; audit(out); return out,0


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('mode',choices=('check','publish')); ap.add_argument('--thread',required=True); ap.add_argument('--message',required=True); args=ap.parse_args()
    spec=None
    try:
        cfg=load_registry()
        need(cfg['state']=='active','publication_gate_not_active')
        if args.mode=='publish':
            need(ares_runtime_owns(),'exclusive_ares_runtime_required')
        spec,urls,profile=authority(cfg,args.thread,args.message,discord_reader(),publish=args.mode=='publish')
        if urls is None:
            result,code=run_batch(spec,profile,args)
            print(json.dumps(result)); raise SystemExit(code)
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
