from copy import deepcopy
from types import SimpleNamespace
import pytest
from ares_campaign_v3 import eggbev_direct_publication as direct
from ares_campaign_v3.transport import BatchOperation
from ares_campaign_v3.schema import ManifestError

STAGES=('existing_post_copy_and_creative','existing_post_recovery_materialize')
BODY={'name':'clone','object_story_spec':{'page_id':direct.PAGE,'video_data':{'image_url':'https://example.invalid/thumb','image_hash':'hash1','video_id':'1000','call_to_action':{'type':'LEARN_MORE','value':{'link':'https://example.invalid/quiz'}}}},'asset_feed_spec':{'videos':[{'video_id':'1000'}]}}

def make(body, path=None):
    return BatchOperation('target','POST',path or f'act_{direct.ACCOUNT}/adcreatives',body,kind='creative_create')

def test_before_journal_request_scoped_projection():
    for stage in STAGES:
        p=make(deepcopy(BODY)); other=BatchOperation('read','GET','100',kind='readback')
        out=direct.thumbnail_wire_ops(direct.ACCOUNT,[p,other],stage)
        assert p.body==BODY and out[1] is other and out[0].name==p.name
        wire=out[0].body['object_story_spec']['video_data']
        assert 'image_url' not in wire and wire['image_hash']=='hash1' and wire['video_id']=='1000'
        restored=deepcopy(out[0].body); restored['object_story_spec']['video_data']['image_url']='https://example.invalid/thumb'
        assert restored==BODY

@pytest.mark.parametrize('change',['single','image','not_create','other_stage'])
def test_no_change_outside_conflict(change):
    b=deepcopy(BODY); stage=STAGES[0]
    if change=='single': b['object_story_spec']['video_data'].pop('image_hash')
    if change=='image': b['object_story_spec']['link_data']=b['object_story_spec'].pop('video_data')
    if change=='other_stage': stage='not_materializing'
    p=make(b) if change!='not_create' else BatchOperation('other','POST','100',b,kind='existing_post_ad_attach')
    assert direct.thumbnail_wire_ops(direct.ACCOUNT,[p],stage)[0] is p

@pytest.mark.parametrize('case',['account','endpoint','page','missing_video','missing_hash'])
def test_conflicting_thumb_fails_closed(case):
    a=direct.ACCOUNT; b=deepcopy(BODY); path=None
    if case=='account': a='100'
    if case=='endpoint': path='act_100/adcreatives'
    if case=='page': b['object_story_spec']['page_id']='100'
    if case=='missing_video': b['object_story_spec']['video_data']['video_id']=''
    if case=='missing_hash': b['object_story_spec']['video_data']['image_hash']=''
    with pytest.raises(ManifestError): direct.thumbnail_wire_ops(a,[make(b,path)],STAGES[1])
