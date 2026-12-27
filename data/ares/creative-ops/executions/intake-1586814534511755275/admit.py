"""Admit only the frozen and verified 18 native videos; registration is not delivery."""
import hashlib,json,re,sys,fcntl
from pathlib import Path
import intake_task as t

def project(prep):
    out=[]
    for item in prep:
        x=item['native']; v=item['review']; probe=item['probe']; vid=next(s for s in probe['streams'] if s['codec_type']=='video')
        n=item['index']; assert n in range(1,19) and x['name']==f'{n}.mp4' and Path(item['clean_path']).parent==t.P
        clean=Path(item['clean_path']).read_bytes(); assert item['metadata_clean'] is True and hashlib.sha256(clean).hexdigest()==item['clean_sha256'] and len(clean)==item['clean_size']
        r={**x,**{k:item[k] for k in ('index','raw_path','clean_path','clean_sha256','clean_size','metadata_clean','av_streamhash')},'raw_sha256':x['sha256Checksum'],'clean_md5':hashlib.md5(clean).hexdigest(),'width':vid['width'],'height':vid['height'],'duration':float(probe['format']['duration'])}
        q={'qa':v['qa'],'angle':v['angle'],'person':v['p_orient'],'language':v['language'],'claim':v['product'],'secondary_text':v['body'],'secondary_language':'EN','cta_text':v['cta'],'person_evidence_seconds':v['presence_at_seconds'],'person_evidence':'Mão ou ciclista confirmado em frame RAW','provenance_reviewed':True,'platform_watermark_observed':False,'content_notes':'CTA cortado nas bordas a 0,25 s; mídia mantida sem reedição.' if v['cta_side_clipping_verified_at_seconds'] is not None else '', 'provenance_scope':'native metadata, RAW checksum and seven timeline samples per source; no independent rights or offer verification'}
        out.append((x,r,q))
    assert len(out)==t.COUNT and len({a[0]['id'] for a in out})==t.COUNT and [a[0]['name'] for a in out]==[f'{j}.mp4' for j in range(1,19)]
    return out

def immutable(p,data):
    if p.exists(): assert t.load(p)==data,p.name
    else:t.save(p,data)

def run():
    p=t.P; o=t.O
    with (o/'admission.lock').open('a+') as lk:
        fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        src=project(t.load(p/'prepared.json'))
        native=[x[0] for x in src]; ids=[x['id'] for x in native]; proof=t.load(p/'human.json')
        qa={x['id']:q for x,_,q in src}; cfg=t.load(t.ai.CONFIG)
        assert cfg['enabled'] is cfg['archive_pipeline_enabled'] is True and proof['channel_id']==t.CH and proof['message_id']==t.THREAD and proof['author_id']==t.HUMAN
        immutable(o/'frozen-discovery.json',{'sources':native,'destination_id':'1bYwFC_jIK4-JMSmkWfUKFWkoHRL_udwX','response_thread':t.THREAD})
        immutable(o/'human.json',proof); immutable(o/'prepared.json',{'items':[x[1] for x in src]}); immutable(o/'reviews.json',qa)
        args=(t.OP,'Nicolas','exclusive',ids,t.HUMAN,t.CH,t.THREAD)
        t.lane(); dry=t.load(o/'registration-dry-run.json',None)
        if not dry:
            dry=t.flat.register(*args); assert dry['status']=='verified_plan' and dry['sources']==t.COUNT and dry['remote_writes']==0
            immutable(o/'registration-dry-run.json',dry)
        rid=dry['request_id']; assert re.fullmatch(r'[a-f0-9]{32}',rid)
        t.lane(); reg=t.load(t.flat.REQUESTS)['requests'].get(rid)
        if not reg:
            result=t.flat.register(*args,apply=True); assert result['request_id']==rid and result['sources']==t.COUNT and result['status']=='registered'
        immutable(o/'request.json',{'request_id':rid})
        assert {k['id'] for k in t.binding()['sources']}==set(ids)
        if not (o/'plan.json').exists(): t.plan()
        print('REGISTERED_PLAN_VERIFIED',rid,len(src),flush=True)

if __name__=='__main__':run()
