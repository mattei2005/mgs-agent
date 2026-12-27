import http.client, json, os, socket, sqlite3, subprocess, tempfile, time, unittest
from unittest.mock import patch
from test_eggbev_sms_direct_link import APP, DIRECT, TEMPLATE, DummyBox, bridge, worker

class RecoveryTests(unittest.TestCase):
    def test_pre_send_only_retry_proven(self):
        with patch.object(worker,'api',return_value=(503,{})) as api:
            self.assertEqual(worker.deliver(DummyBox('2015550200'),'YQ==',None,None,TEMPLATE,direct_url=DIRECT),('retry_pre_send',503,None))
            self.assertEqual(api.call_count,1)
            self.assertTrue(api.call_args.args[2].startswith('/api/contacts/'))
        with patch.object(worker,'api',side_effect=[(404,{}),(503,{})]) as api:
            self.assertEqual(worker.deliver(DummyBox('2015550200'),'YQ==',None,None,TEMPLATE,direct_url=DIRECT),('unknown',503,None))
            self.assertEqual(api.call_count,2)
    def test_wait_bound_optout_recovery_and_report(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory(prefix='egrec-',dir=os.environ.get('TMPDIR')) as temp:
            root=Path(temp); spool=root/'spool';spool.mkdir();web=root/'web';web.mkdir()
            (root/'live').touch()  # deliberately no heartbeat / delivery worker offline
            (spool/'settings.json').write_text(json.dumps({'message':TEMPLATE,'delay':0,'url':DIRECT}))
            for name,target in [('settings.php',root/'settings.php'),('submit.php',web/'receive-article.php')]:
                target.write_text((APP/name).read_text().replace('/var/lib/php/session/mgs-eggbev-quiz-sms',temp))
            (root/'intake.keys').write_bytes(subprocess.check_output(['php','-r','$pair=sodium_crypto_box_keypair();echo sodium_crypto_box_publickey($pair),random_bytes(32);']))
            with sqlite3.connect(spool/'queue.sqlite') as db:
                db.executescript(bridge.SCHEMA)
                with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
                with (root/'php.log').open('w') as out:
                    php=subprocess.Popen(['php','-S',f'127.0.0.1:{port}','-t',str(web)],stderr=out,stdout=out)
                    try:
                        for _ in range(40):
                            try:
                                with socket.create_connection(('127.0.0.1',port),timeout=.1):break
                            except OSError:time.sleep(.05)
                        h={'Host':'eggbev.com','Origin':'https://eggbev.com','Content-Type':'application/json'}
                        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
                        body={'consent':True,'phone':'2015550100','request_id':'ab3ae430-5fee-4f03-8f41-c56f86aa5402'}
                        def send(path,payload):
                            conn.request('POST',path,json.dumps(payload),h);r=conn.getresponse();r.read();return r.status
                        self.assertEqual(send('/submit-sms.php',body),404)
                        self.assertEqual(send('/receive-article.php',{**body,'consent':False}),400)
                        self.assertEqual(send('/receive-article.php',body),202)
                        self.assertEqual(send('/receive-article.php',body),202)
                        self.assertEqual(db.execute('SELECT COUNT(*) FROM queue').fetchone()[0],1)
                        now=int(time.time());late=now+1800
                        self.assertEqual(bridge.rpc({'op':'tick'},db,late,root)['pending'],1)
                        item=bridge.rpc({'op':'claim'},db,late,root)
                        self.assertEqual(db.execute('SELECT cipher FROM queue').fetchone()[0],None)
                        out=bridge.rpc({'op':'retry_pre_send','id':item['id'],'http':503,'cipher':item['cipher']},db,late,root)
                        self.assertEqual(out['status'],'queued')
                        self.assertEqual(bridge.rpc({'op':'claim'},db,late+19,root)['status'],'idle')
                        got=bridge.rpc({'op':'claim'},db,late+20,root)
                        self.assertEqual(got['id'],item['id']); self.assertEqual(got['cipher'],item['cipher'])
                        with patch.object(worker,'api',return_value=(200,{'subscriptionStatus':'OPT_OUT'})) as api:
                            self.assertEqual(worker.deliver(DummyBox('2015550200'),got['cipher'],None,None,TEMPLATE,direct_url=DIRECT),('blocked',200,None)); api.assert_called_once()
                        # The independent provider double models one known unsent recovery and one confirmed accept.
                        bridge.rpc({'op':'finish','id':got['id'],'status':'accepted','http':201,'provider_id':'test-readback'},db,late+22,root)
                        self.assertEqual(db.execute('SELECT retry_count,cipher FROM queue').fetchone(),(1,None))
                        report=APP.parent/'mgs-eggbev-sms-lab/ui-2.2.0/report.php'
                        php_code="namespace MGS\\EggbevSmsSettings {const STATE='unused';} namespace {require $argv[1];$day=new \\DateTimeImmutable('today',new \\DateTimeZone('UTC'));$p=\\MGS\\EggbevSmsLab\\sms_report_period(['period'=>'7'],$day);echo json_encode(\\MGS\\EggbevSmsLab\\sms_report_data($p,$argv[2])['totals']);}"
                        data=json.loads(subprocess.check_output(['php','-r',php_code,str(report),str(spool/'queue.sqlite')]))
                        self.assertEqual((data['accepted'],data['requests'],data['backup_capture'],data['recovered'],data['timed_accepts']),(1,1,1,1,1))
                        self.assertGreater(data['accept_seconds'],1800)
                        conn.close()
                    finally:php.terminate();php.wait(timeout=5)
if __name__=='__main__': unittest.main(verbosity=2)
