from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path

import pytest
from ares_campaign_v3 import cli, eggbev_direct_publication as d, operation_binding as b
from ares_campaign_v3.coordination import AccountWriterLeaseStore, WriterLeaseConflict
from ares_campaign_v3.schema import ManifestError
from ares_campaign_v3.transport import BatchResult


class Meta:
    def __init__(self):
        self.nodes, self.calls = {}, []
        self.seq = 9400000000000000
        self.last_outer_headers = {}
        self.drop = False
    def next(self):
        self.seq += 1
        return str(self.seq)
    def get(self, path, fields, **opts):
        if path=='1571803049346148':
            assert fields == 'id,name,access_token'
            return {'id':d.PAGE,'access_token':'synthetic-role-proof'}
        if path==d.PAGE+'/assigned_users':
            return {'data':[{'id':d.SYSTEM_USER,'tasks':['ADVERTISE']}]}
        if path=='act_'+d.ACCOUNT+'/adspixels':
            return {'data':[{'id':d.PIXEL}]}
        if path == 'act_'+d.ACCOUNT+'/campaigns':
            return {'data':[deepcopy(r) for r in self.nodes.values() if r.get('account_id')==d.ACCOUNT]}
        mid, _, suffix = path.partition('/')
        if not suffix:
            return deepcopy(self.nodes[mid])
        key = 'campaign_id'
        found = [deepcopy(r) for r in self.nodes.values() if r.get(key)==mid and ('adset_id' in r)==(suffix=='ads')]
        return {'data':found}
    def execute(self, ops, stage):
        self.calls.append((stage, tuple(o.relative_url for o in ops)))
        out=[]
        for op in ops:
            uri, _, fields = op.relative_url.partition('?')
            if op.method=='GET':
                result=self.get(uri, fields)
            elif op.kind in {'campaign_copy','adset_copy','existing_post_ad_copy'}:
                src=uri.split('/')[0]; copy=deepcopy(self.nodes[src]); mid=self.next()
                copy.update(id=mid,status='PAUSED',configured_status='PAUSED')
                if op.kind=='campaign_copy':
                    copy['start_time']=op.body['start_time']; key='copied_campaign_id'
                elif op.kind=='adset_copy':
                    copy.update(campaign_id=op.body['campaign_id'],start_time=op.body['start_time']); key='copied_adset_id'
                else:
                    copy.update(adset_id=op.body['adset_id'],campaign_id=self.nodes[op.body['adset_id']]['campaign_id'],source_ad_id=src)
                    key='copied_ad_id'
                self.nodes[mid]=copy; result={key:mid}
            elif op.kind=='creative_create':
                mid=self.next(); self.nodes[mid]=dict(op.body,id=mid); result={'id':mid}
            else:
                copy=self.nodes[uri]; changes=deepcopy(op.body)
                if 'creative' in changes:
                    changes['creative']=deepcopy(self.nodes[changes['creative']['creative_id']])
                if 'status' in changes:
                    changes['configured_status']=changes['status']
                copy.update(changes); result={'success':True}
                if self.drop and stage=='direct_activation_children':
                    self.drop=False
                    raise OSError('synthetic lost response after write')
            out.append(BatchResult(op.name,200,result))
        return out


@pytest.fixture
def setup(tmp_path, monkeypatch):
    cfg=cli.load_json(cli.DEFAULT_CONFIG)
    state=tmp_path/'state'; audit=tmp_path/'audit'; cfg.update(state_root=str(state),audit_root=str(audit),hard_score=9000,soft_score=8500)
    acct=cfg['accounts'][d.ACCOUNT]; acct['marketing_api_access_tier']='standard_access'
    cfg['operation_accounts'][d.OPERATION]['accounts'][d.ACCOUNT]['direct_publication_request']=d.REQUEST
    store=AccountWriterLeaseStore(state); lease=store.path(d.ACCOUNT)
    lease.write_text(json.dumps(dict(account_id=d.ACCOUNT,request_id=d.PREDECESSOR,status='RECOVERY_PENDING',blocks_readers=True)))
    rd=state/'operator-suspensions'/f'{d.PREDECESSOR}-{d.ACCOUNT}.json';rd.parent.mkdir(); rd.write_text(json.dumps(dict(status='CANCELLED_BY_OPERATOR_REPLAY_FENCED',superseded_by_request_id=d.REQUEST,automatic_recovery_required=False,source_record_hashes={str(lease):d.sha(lease)})))
    monkeypatch.setattr(d,'RECEIPT_SHA',d.sha(rd))
    monkeypatch.setattr(b,'read_discord',lambda uri: ({'id':d.THREAD,'guild_id':'1185714635991679006','parent_id':'1580936712937283639','type':12} if '/messages/' not in uri else {'id':uri.split('/')[-1],'channel_id':d.THREAD,'author':{'id':d.OWNER},'type':19,'content':' '.join(d.SOURCES)+' Instagram da própria página'}))
    meta=Meta(); monkeypatch.setattr(d,'get_factory',lambda c:(meta.get,lambda account:meta))
    draft=dict(schema_version=3,request_id=d.REQUEST,operation=d.OPERATION,graph_version=cfg['graph_version'],created_at=datetime.now(timezone.utc).isoformat(),discord_origin={'thread_id':d.THREAD,'message_id':d.ORDER},prevalidated=False,campaigns=[])
    def link(token):
        return f'https://eggbev.com/quiz/us/cc-v2/?utm_source=facebook&utm_medium=g006-s&utm_campaign={token}&utm_adgroup={token}g01&placement={{{{placement}}}}'
    counter=500
    for cid,n in d.SOURCES.items():
        old='b01fb03c'+('306' if n==1 else '440')
        aset=meta.next(); meta.nodes[cid]=dict(id=cid,account_id=d.ACCOUNT,name=old,objective='OUTCOME_SALES',bid_strategy='LOWEST_COST_WITHOUT_CAP')
        meta.nodes[aset]=dict(id=aset,campaign_id=cid,destination_type='UNDEFINED',promoted_object={'pixel_id':'935354115143283','custom_event_type':'ADD_TO_WISHLIST'},optimization_goal='VALUE' if n==1 else 'OFFSITE_CONVERSIONS')
        originals=[]
        for j in range(4):
            ad=meta.next(); cp={'name':f'creative {j}','url_tags':'','object_story_spec':{'page_id':'1571803049346148','video_data':{'video_id':meta.next(),'call_to_action':{'type':'LEARN_MORE','value':{'link':link(old)}}}}}
            cp['object_story_spec']['instagram_user_id']='1000000000000007'
            meta.nodes[ad]=dict(id=ad,campaign_id=cid,adset_id=aset,name=f'AD {j+1:02d}',creative={**cp,'id':meta.next()}); originals.append(ad)
        for _ in range(n):
            counter+=1;t=f'b01fb03c{counter}'
            c=dict(idempotency_key=f'{d.REQUEST}-{counter}',account_id=d.ACCOUNT,app_key='mgs-meta-app-1299247318762949',mode='pure_clone',status='PAUSED',name=f'Test ({t})',adset_name=f'Test ({t}g01)',start_time=draft['created_at'],campaign_updates={'daily_budget':'5000'},creative_materialization_route='source_definition_two_phase',source_campaign_id=cid,source_adset_id=aset,ads=[])
            for ad in originals:
                src=meta.nodes[ad]; cp=deepcopy(src['creative']); cp.pop('id'); cp['object_story_spec']['video_data']['call_to_action']['value']['link']=link(t)
                c['ads'].append(dict(name=src['name'],source_ad_id=ad,creative_payload=cp))
            draft['campaigns'].append(c)
    fp=tmp_path/'draft.json'; fp.write_text(json.dumps(draft))
    return cfg, fp, meta, lease, rd, draft


def test_publishes_once_and_never_replaces_historical_claim(setup):
    cfg, fp, meta, lease, rd, _=setup; pins=(d.sha(lease),d.sha(rd))
    preview=d.publish(cfg,fp,read_only=True); assert preview['meta_writes']==0 and meta.calls==[]
    result=d.publish(cfg,fp,confirm_execute=True)
    assert result['stage']=='COMPLETE_ACTIVE_READBACK'
    assert len(result['campaign_ids'])==6 and all(len(t)==6 for t in result['topology'])
    assert sum(len(paths) for stage,paths in meta.calls if stage=='campaign_copy')==6
    assert sum(len(paths) for stage,paths in meta.calls if stage.startswith('direct_activation_'))==36
    before=list(meta.calls); rerun=d.publish(cfg,fp,confirm_execute=True); assert meta.calls==before and rerun==result
    assert (d.sha(lease),d.sha(rd))==pins


def test_transport_timeout_recovers_only_missing_status(setup):
    cfg, fp, meta, lease, rd, _=setup; meta.drop=True
    with pytest.raises(OSError,match='synthetic'):
        d.publish(cfg,fp,confirm_execute=True)
    assert not any(stage=='direct_activation_parents' for stage,_ in meta.calls)
    resumed=d.publish(cfg,fp,confirm_execute=True)
    assert resumed['stage']=='COMPLETE_ACTIVE_READBACK'
    assert sum(len(paths) for stage,paths in meta.calls if stage=='campaign_copy')==6
    assert len(meta.calls[-1][1])==1


def test_generic_cli_remains_gated_and_draft_is_exact(setup):
    cfg,fp,meta,lease,rd,draft=setup
    with pytest.raises(ManifestError,match='plan-only'):
        b.require_live_writer(d.Manifest.from_dict(draft),cfg)
    draft['campaigns'][0]['campaign_updates']['daily_budget']='5001'; fp.write_text(json.dumps(draft))
    with pytest.raises(ManifestError,match='budget'):
        d.publish(cfg,fp,confirm_execute=True)
    assert meta.calls==[]


def test_account_mutex_and_untrusted_history_deny_before_writes(setup):
    cfg,fp,meta,lease,rd,_=setup
    with d.coordinate(Path(cfg['state_root'])):
        with pytest.raises(BlockingIOError):
            d.publish(cfg,fp,confirm_execute=True)
    with pytest.raises(WriterLeaseConflict):
        AccountWriterLeaseStore(cfg['state_root']).claim(d.ACCOUNT,'other-standalone-writer')
    lease.write_text(lease.read_text()+' ')
    with pytest.raises(ManifestError,match='Pinned historical evidence'):
        d.publish(cfg,fp,confirm_execute=True)
    assert meta.calls==[]


def test_source_edit_denied_before_post(setup):
    cfg,fp,meta,lease,rd,draft=setup
    draft['campaigns'][0]['ads'][0]['creative_payload']['object_story_spec']['video_data']['message']='altered copy';fp.write_text(json.dumps(draft))
    with pytest.raises(ManifestError,match='draft changed source'):
        d.publish(cfg,fp,confirm_execute=True)
    assert meta.calls==[]


def test_page_permission_fails_before_seal_or_first_copy(setup, monkeypatch):
    cfg,fp,meta,lease,rd,draft=setup
    get=meta.get
    def denied(path, fields, **options):
        if path=='1571803049346148':
            raise ManifestError('Direct Meta GET HTTP 400 (10/None)')
        return get(path,fields,**options)
    monkeypatch.setattr(d,'get_factory',lambda c:(denied,lambda account:meta))
    with pytest.raises(ManifestError,match='source Page and pixel'):
        d.publish(cfg,fp,confirm_execute=True)
    assert meta.calls==[] and not (Path(cfg['state_root'])/'direct-publication').exists()


@pytest.mark.parametrize('bad',['page_role','advertise','pixel','pagination','source_actor','draft_actor'])
def test_same_page_does_not_weaken_admission(setup,monkeypatch,bad):
    cfg, fp, meta, _, _, draft=setup
    get=meta.get
    def altered(path,fields,**options):
        if bad=='page_role' and path==d.PAGE: return {'id':d.PAGE}
        if bad=='advertise' and path==d.PAGE+'/assigned_users': return {'data':[{'id':d.SYSTEM_USER,'tasks':['ANALYZE']}]}
        if bad=='pixel' and path.endswith('/adspixels'): return {'data':[]}
        if bad=='pagination' and path==d.PAGE+'/assigned_users': return {**get(path,fields,**options),'paging':{'next':'synthetic'}}
        return get(path,fields,**options)
    slot=draft['campaigns'][0]['ads'][0]
    if bad=='source_actor': meta.nodes[slot['source_ad_id']]['creative']['instagram_user_id']='999'
    if bad=='draft_actor':
        slot['creative_payload']['object_story_spec'].pop('instagram_user_id')
        fp.write_text(json.dumps(draft))
    monkeypatch.setattr(d,'get_factory',lambda c:(altered,lambda account:meta))
    with pytest.raises(ManifestError): d.publish(cfg,fp,confirm_execute=True)
    assert meta.calls==[] and not (Path(cfg['state_root'])/'direct-publication').exists()


def test_recovery_after_only_explicit_failures_respects_target_scope(setup,monkeypatch):
    from ares_campaign_v3.transport import BatchTransportError
    cfg,fp,meta,lease,rd,_=setup
    original=meta.execute
    def controller(ops,stage):
        if stage=='existing_post_copy_and_creative' and not any(s=='explicitly_rejected_once' for s,_ in meta.calls):
            failed=[{'name':o.name,'code':400,'error':{'code':10,'error_subcode':1341012,'is_transient':False}} for o in ops]
            meta.calls.append(('explicitly_rejected_once', ()))
            raise BatchTransportError(stage, {'children':failed,'successful_children':[]})
        if stage=='existing_post_recovery_inventory':
            assert len(ops)==2 and all('/ads?' in x.relative_url for x in ops)
        return original(ops,stage)
    monkeypatch.setattr(meta,'execute',controller)
    with pytest.raises(BatchTransportError): d.publish(cfg,fp,confirm_execute=True)
    result=d.publish(cfg,fp,confirm_execute=True)
    assert result['stage']=='COMPLETE_ACTIVE_READBACK'
    assert sum(len(paths) for stage,paths in meta.calls if stage=='campaign_copy')==6
    assert not any(s=='existing_post_recovery_inventory_page' for s,_ in meta.calls)
