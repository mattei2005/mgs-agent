import importlib.util
import pathlib
import tempfile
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

    def test_optional_copy_must_be_explicit_and_visible(self):
        header = f'{A}\ncria outra versão\n{B}'
        copy = '\nTítulo: Product trials & samples\nPergunta: Would you like to try new products?'
        self.assertNotIn('copy',pub.exact_pair(header,{H})[0])
        self.assertEqual(pub.exact_pair(header+copy,{H},copy_allowed=True)[0]['copy'],
                         {'title':'Product trials & samples','question':'Would you like to try new products?'})
        for suffix in ('\nTítulo: Only one field', copy+'\nCTA: different', copy.replace('trials','tr\u200bials'),
                       copy.replace('trials','<em>trials</em>'), copy.replace('trials','&#8203;'),
                       copy.replace('trials','https://elsewhere.invalid'), '\ntroca o texto por qualquer outro'):
            with self.subTest(suffix=suffix), self.assertRaises(pub.Denied):
                pub.exact_pair(header+suffix,{H},copy_allowed=True)
        with self.assertRaises(pub.Denied): pub.exact_pair(header+copy,{H})
        with self.assertRaises(pub.Denied): pub.exact_pair(header.replace(B,B.replace('sh2-1','sh2'))+copy,{H},copy_allowed=True)

    def test_public_validation_accepts_only_exact_fields_and_preserves_links(self):
        a = b'<title>Old</title><meta name="description" content="Old Q"><h1 id="mgs-dq-title">Old</h1><p class="mgs-dq-question">Old Q</p><a href="https://site.invalid/?x=1">CTA</a>'
        b = a.replace(b'Old Q',b'Try now?').replace(b'Old',b'Try &amp; enjoy')
        copy = {'title':'Try & enjoy','question':'Try now?'}
        proof = pub.copy_proof
        self.assertEqual(proof(a, '2')[1],proof(b,'2',copy)[1])
        self.assertNotEqual(proof(a,'2')[1],proof(b.replace(b'?x=1',b'?x=2'),'2',copy)[1])
        for altered in (b.replace(b'Try now?',b'Wrong'),b.replace(b'Try &amp;',b'T&#8203;ry &amp;'),b+b'<title>Duplicate</title>'):
            with self.assertRaises(pub.Denied): proof(altered,'2',copy)

    def test_batch_parses_natural_range_and_preserves_each_manager(self):
        text = f'<@1508864261504630925>\n\n{B}\n\nfaca essa pra todos os gestores, g002 ate o g006'
        request = pub.batch_request(text, {H})
        self.assertEqual(request['managers'], ['g002','g003','g004','g005','g006'])
        self.assertEqual(request['items'][0], (f'https://{H}/quiz/us/sh2-g002/',f'https://{H}/quiz/us/sh2-1-g002/'))
        self.assertEqual(request['items'][-1][1],f'https://{H}/quiz/us/sh2-1-g006/')
        for bad in (text+' e edita as anteriores', text.replace('g002 ate o g006','g001 ate g006'),
                    text.replace('g006','g007'), text.replace('g002 ate o g006','g006 ate g002'),
                    text.replace(B,B+'?x=1'), text.replace(B,B.replace(H,'elsewhere.invalid'))):
            with self.subTest(bad=bad), self.assertRaises(pub.Denied): pub.batch_request(bad,{H})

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

    def test_terminal_foreground_scope_must_belong_to_ares_ancestor(self):
        with tempfile.TemporaryDirectory() as temp:
            root=pathlib.Path(temp)
            def process(pid, parent, comm, suffix):
                p=root/str(pid); p.mkdir(exist_ok=True)
                (p/'status').write_text(f'PPid:\t{parent}\n'); (p/'comm').write_text(comm+'\n')
                (p/'cgroup').write_text('0::'+suffix+'\n')
            scope='/user.slice/user-0.slice/user@0.service/app.slice/hermes-fg-41-abcd0123.scope'
            process(88,77,'python3',scope); process(77,41,'bash',scope)
            process(41,1,'hermes','/system.slice/ares-gateway.service')
            self.assertTrue(pub.ares_runtime_owns(root,88))
            process(41,1,'hermes','/system.slice/zeus-gateway.service')
            self.assertFalse(pub.ares_runtime_owns(root,88))
            process(41,1,'hermes','/system.slice/ares-gateway.service'); process(77,1,'bash',scope)
            self.assertFalse(pub.ares_runtime_owns(root,88))

    def test_comparison_ignores_only_expected_copy_formatting(self):
        variant=pub.normalize_public_variant
        self.assertEqual(variant(b'<!doctype html>\r\n<title>Text</title>'),variant(b'<!doctype html>\n<title>Text</title>'))
        self.assertEqual(variant(b'<title>Te&#8203;xt</title>'),variant(b'<title>Text</title>'))
        self.assertNotEqual(variant(b'<a href="https://site.invalid/?x=&#8203;a">Go</a>'),variant(b'<a href="https://site.invalid/?x=a">Go</a>'))
        self.assertNotEqual(variant(b'<p class="mgs-dq-question">One</p>'),variant(b'<p class="mgs-dq-question">Two</p>'))

if __name__=='__main__': unittest.main()
