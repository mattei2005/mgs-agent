import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT/'scripts'/file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

pub = load('shein_pub', 'ares-shein-lp-publication.py')
worker = load('shein_worker', 'shein-lp-scoped-worker.py')
H = 'site.invalid'
A = f'https://{H}/quiz/us/sh2-g001/'
B = f'https://{H}/quiz/us/sh2-1-g001/'
THREAD = '123456789012345678'
MESSAGE = '123456789012345679'

class ScopedRelease(unittest.TestCase):
    def test_valid_exact_pair(self):
        spec, pair = pub.exact_pair(f'{A}\ncria a versão dela\n{B}', {H})
        self.assertEqual(pair, [A,B]); self.assertEqual(spec['destination'],'sh2-1-g001')

    def test_denials(self):
        for source,target,action in [
            (A,B,'não publica'), (A,B,'exemplo de copia'), (A,B+'?x=1','cria'),
            (A,B.replace(H,'other.invalid'),'cria'), (A,B.replace(H,'www.'+H),'cria'),
            (A,B.replace(H,'user@'+H),'cria'), (A,B.replace(H,H+':443'),'cria'),
            (A,B.replace('us/','br/'),'cria'), (A,A,'cria'),
            (A,B.replace('g001','g002'),'cria'), (A,B.replace('sh2','sh3'),'cria'),
            (A,B.replace('sh2-1','sh2-0'),'cria'), (A,B+' '+A,'cria'),
            (A,B,'edita'), (A,B.rstrip('/'),'cria'),
        ]:
            with self.subTest(target=target,action=action), self.assertRaises(pub.Denied):
                pub.exact_pair(f'{source}\n{action}\n{target}',{H})

    def test_bot_or_other_author_never_authorizes(self):
        cfg={'guild_id':'guild','owner_discord_id':'owner','allowed_parent_channels':['parent'],'site_profiles':{}}
        for author in ({'id':'other'}, {'id':'owner','bot':True}):
            def fake(path):
                if '/messages/' not in path:
                    return {'guild_id':'guild','id':THREAD,'parent_id':'parent','type':11}
                return {'id':MESSAGE,'channel_id':THREAD,'author':author,'content':f'{A}\ncria\n{B}'}
            with self.assertRaisesRegex(pub.Denied,'requester_not_authorized'):
                pub.authority(cfg,THREAD,MESSAGE,fake)

    def test_unapproved_thread_stops_before_message_read(self):
        calls=[]
        def fake(path):
            calls.append(path)
            return {'guild_id':'guild','id':THREAD,'parent_id':'other','type':11}
        with self.assertRaisesRegex(pub.Denied,'unapproved_thread'):
            pub.authority({'guild_id':'guild','allowed_parent_channels':['parent']},THREAD,MESSAGE,fake)
        self.assertEqual(calls,['/channels/'+THREAD])

    def test_deployment_shim_matches_canonical_variant_guard(self):
        cls=(ROOT/'plugins/mgs-direct-quiz/includes/class-mgs-direct-quiz.php').read_bytes()
        self.assertEqual(cls.count(worker.NEW),1)
        self.assertEqual(worker.sha(cls.replace(worker.NEW,worker.OLD,1)),'c45c83bab8055696dd8adc661b1f13693a6ef14d4a76ce29648556b8ad76d811')

    def test_ownership_scope(self):
        cfg=pub.load_registry()
        self.assertEqual(len(cfg['site_profiles']),8)
        self.assertNotIn('site.invalid',cfg['site_profiles'])

if __name__=='__main__': unittest.main()
