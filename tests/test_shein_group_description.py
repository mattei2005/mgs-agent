"""OFFLINE description overrides: no network or live campaign IDs."""
import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_shein_general_runtime import case
from test_shein_cross_account_reference import fixture
from ares_campaign_v3 import shein_general as general
from ares_campaign_v3.shein_grouped_media import validate_groups

class DescriptionTests(unittest.TestCase):
    def grouped(self):
        r,s,a,assets=case(5,mode='clone_prestaged')
        s['ads'][0]['creative']['object_story_spec']['video_data']['link_description']='✨✨✨✨✨'
        r['campaign_groups']=[{'files':[x['canonical_filename'] for x in assets], 'product_label':'FREE_PRODUCT','primary_text':'EXACT BODY','headline':'EXACT TITLE','description':'⭐⭐⭐⭐⭐'}]
        return r,s,a,assets

    def test_literal_video_description_source_and_cta_preserved(self):
        r,s,a,_=self.grouped();before=copy.deepcopy(s)
        ads=general.build(r,s,114,a)['campaigns'][0]['ads']
        self.assertTrue(ads)
        for ad in ads:
            v=ad['creative_payload']['object_story_spec']['video_data']
            self.assertEqual(v['link_description'],'⭐⭐⭐⭐⭐')
            self.assertEqual(v['title'],'EXACT TITLE')
            self.assertEqual(v['message'],'EXACT BODY')
            self.assertEqual(v['call_to_action']['type'],s['ads'][0]['creative']['object_story_spec']['video_data']['call_to_action']['type'])
        self.assertEqual(s,before)

    def test_omission_inherits_live_description(self):
        r,s,a,_=self.grouped();r['campaign_groups'][0].pop('description')
        ads=general.build(r,s,114,a)['campaigns'][0]['ads']
        self.assertTrue(all(x['creative_payload']['object_story_spec']['video_data']['link_description']=='✨✨✨✨✨' for x in ads))

    def test_explicit_learn_more_and_blank_description_only_change_requested_copy(self):
        for media_type in ('video', 'image'):
            with self.subTest(media_type=media_type):
                r,s,a,assets=self.grouped()
                if media_type == 'image':
                    for x in assets:
                        x.update(media_type='image',image_hash='offline-'+x['asset_id'],upload_edge='ad_account_adimages',canonical_filename=x['canonical_filename'].replace('_VID_','_IMG_').replace('.mp4','.png'))
                        x.pop('vertical_video_id')
                group=r['campaign_groups'][0]
                group['files']=[x['canonical_filename'] for x in assets]
                group.pop('description')
                before=copy.deepcopy(s)
                inherited=general.build(r,s,114,a)['campaigns'][0]
                group.update(cta='LEARN_MORE',description='')
                explicit=general.build(r,s,114,a)['campaigns'][0]
                self.assertEqual(s,before)
                self.assertEqual(len(explicit['ads']),len(assets))
                key,description=('video_data','link_description') if media_type=='video' else ('link_data','description')
                for slot in inherited['ads']:
                    creative=slot['creative_payload']
                    story=creative['object_story_spec'][key]
                    self.assertIn(description,story)
                    story.pop(description)
                    if media_type == 'image':
                        self.assertTrue(creative['media_sourcing_spec'].pop('descriptions'))
                    story['call_to_action']['type']='LEARN_MORE'
                self.assertEqual(inherited,explicit)

    def test_blank_description_preserves_cta_and_qa_rejects_inherited_copy(self):
        from ares_campaign_v3.shein_single_clone import verify_media_ads, RouteBlocked
        r,s,a,_=self.grouped(); r['campaign_groups'][0]['description']=''
        wanted=general.build(r,s,114,a)['campaigns'][0]
        source_cta=s['ads'][0]['creative']['object_story_spec']['video_data']['call_to_action']['type']
        ads=[]
        for slot in wanted['ads']:
            cp=copy.deepcopy(slot['creative_payload']); cp['effective_object_story_id']='new-post'
            self.assertEqual(cp['object_story_spec']['video_data']['call_to_action']['type'],source_cta)
            ads.append({'name':slot['name'],'status':wanted['status'],'adset_id':'new-set','source_ad_id':slot['source_ad_id'],'creative':cp})
        live={'ads':{'data':ads},'adsets':{'data':[{'id':'new-set'}]}}
        self.assertEqual(verify_media_ads(wanted,s,live,[]),[])
        video=ads[-1]['creative']['object_story_spec']['video_data']
        video['link_description']='INHERITED'
        with self.assertRaisesRegex(RouteBlocked,'copy mismatch'): verify_media_ads(wanted,s,live,[])
        video.pop('link_description'); video['call_to_action']['type']='UNREQUESTED'
        with self.assertRaisesRegex(RouteBlocked,'CTA/destination mismatch'): verify_media_ads(wanted,s,live,[])

    def test_explicit_cta_preserves_inherited_description(self):
        r,s,a,_=self.grouped()
        g=r['campaign_groups'][0];g.pop('description');g['cta']='LEARN_MORE'
        for slot in general.build(r,s,114,a)['campaigns'][0]['ads']:
            v=slot['creative_payload']['object_story_spec']['video_data']
            self.assertEqual(v['link_description'],'✨✨✨✨✨')
            self.assertEqual(v['call_to_action']['type'],'LEARN_MORE')

    def test_unknown_or_unscoped_deltas_rejected(self):
        for cta in ('', 'Learn More', 'UNKNOWN', ['LEARN_MORE'], None):
            r,_,_,_=self.grouped();r['campaign_groups'][0]['cta']=cta
            with self.assertRaisesRegex(ValueError,'CTA'): validate_groups(r)
        for fields in ({'cta':'LEARN_MORE'},{'description':''}):
            r,_,_,assets,_=fixture(5,2)
            r['campaign_groups']=[{'files':[x['canonical_filename'] for x in assets], 'product_label':'FREE_PRODUCT','primary_text':'BODY',**fields}]
            with self.assertRaisesRegex(ValueError,'same-account'): validate_groups(r)

    def test_invalid_description_rejected(self):
        for value in (' ',None,0,{},[]):
            with self.subTest(value=value):
                r,_,_,_=self.grouped();r['campaign_groups'][0]['description']=value
                with self.assertRaisesRegex(ValueError,'description'): validate_groups(r)

    def test_literal_spaces_preserved(self):
        r,s,a,_=self.grouped();r['campaign_groups'][0]['description']='  ⭐⭐⭐⭐⭐  '
        ads=general.build(r,s,114,a)['campaigns'][0]['ads']
        self.assertTrue(all(x['creative_payload']['object_story_spec']['video_data']['link_description']=='  ⭐⭐⭐⭐⭐  ' for x in ads))

    def test_image_description_uses_link_data(self):
        r,s,a,assets=self.grouped()
        for x in assets:
            x.update(media_type='image',image_hash='offline-hash-'+x['asset_id'],upload_edge='ad_account_adimages',canonical_filename=x['canonical_filename'].replace('_VID_','_IMG_').replace('.mp4','.png'))
            x.pop('vertical_video_id',None)
        r['campaign_groups'][0]['files']=[x['canonical_filename'] for x in assets]
        ads=general.build(r,s,114,a)['campaigns'][0]['ads']
        for ad in ads:
            story=ad['creative_payload']['object_story_spec']
            self.assertNotIn('video_data',story)
            self.assertEqual(story['link_data']['description'],'⭐⭐⭐⭐⭐')

    def test_cross_account_literal_and_source_immutable(self):
        r,s,a,assets,_=fixture(5,2);before=copy.deepcopy(s)
        r['campaign_groups']=[{'files':[x['canonical_filename'] for x in assets],'product_label':'FREE_PRODUCT','primary_text':r['primary_text'],'description':'⭐⭐⭐⭐⭐'}]
        shell=general.build(r,s,1,a)['campaigns'][0]
        self.assertEqual(s,before)
        self.assertEqual(len(shell['ads']),2)
        for ad in shell['ads']:
            cr=ad['creative_payload'];v=cr['object_story_spec']['video_data']
            self.assertEqual(v['link_description'],'⭐⭐⭐⭐⭐')
            self.assertEqual(v['call_to_action']['value']['link'],r['website_url'])
            self.assertEqual(cr['url_tags'],'')

if __name__=='__main__': unittest.main()
